"""Reproduce frozen opportunity priorities from saved OOF counts; no fitting.

Run from any directory:
  python src/build_tiers_v1.py
  python src/build_tiers_v1.py --verify

Only Python's standard library is required. --verify performs no writes.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import io
import json
import math

ROOT = Path(__file__).resolve().parent.parent
VERSION = '1.0.0'
PRIORITIES = ('P1', 'P2', 'P3', 'below_screen_cutoff')
FIELDS = [
    'zcta', 'state', 'fold', 'pop', 'stores_resident',
    'lead_pred', 'lead_gap', 'confirmation_pred', 'confirmation_gap',
    'lead_no_food_pred', 'lead_no_food_gap', 'claude_no_food_pred',
    'claude_no_food_gap', 'claude_expanded_pred', 'claude_expanded_gap',
    'sensitivity_gap_floor', 'priority', 'rank_within_priority',
    'nbr_stores_0_3mi', 'nearby_supply_review', 'installation_review',
    'pop_moe', 'population_moe_ratio', 'population_quality_review',
    'stale_jobs_review', 'density', 'sh_commute_car',
    'format_high_density', 'format_low_car_commute', 'format_review',
    'format_inputs_missing', 'max_within_model_sensitivity_shift',
    'sensitivity_shift_review', 'review_flags', 'inventory_check',
    'readiness', 'next_action',
]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')


def number(value):
    if value is None or str(value).strip() == '':
        return None
    n = float(value)
    return n if math.isfinite(n) else None


def boolean(value):
    if value not in ('True', 'False'):
        raise ValueError(f'Expected an explicit boolean, received {value!r}')
    return value == 'True'


def classify_priority(lead_gap, confirmation_gap, sensitivity_gap_floor, config):
    p1, p2, p3 = (config['priority_rules'][p] for p in ('P1', 'P2', 'P3'))
    if (lead_gap >= p1['lead_gap_min'] and
            confirmation_gap >= p1['confirmation_gap_min'] and
            sensitivity_gap_floor >= p1['sensitivity_gap_floor_min']):
        return 'P1'
    if (lead_gap >= p2['lead_gap_min'] and
            confirmation_gap >= p2['confirmation_gap_min'] and
            sensitivity_gap_floor >= p2['sensitivity_gap_floor_min']):
        return 'P2'
    return 'P3' if lead_gap >= p3['lead_gap_min'] else 'below_screen_cutoff'


def derive_flags(row, config):
    rules = config['review_rules']
    pop = row['pop']
    moe = row['pop_moe']
    ratio = None if moe is None else moe / pop
    density = row['density']
    car = row['sh_commute_car']
    high_density = density is not None and density >= rules['format_density_min']
    low_car = car is not None and car < rules['format_car_commute_share_below']
    shift = max(abs(row['lead_no_food_pred'] - row['lead_pred']),
                abs(row['claude_no_food_pred'] - row['confirmation_pred']),
                abs(row['claude_expanded_pred'] - row['confirmation_pred']))
    result = {
        'nearby_supply_review': row['nbr_stores_0_3mi'] > 0,
        'installation_review': row['contains_installation'],
        'population_moe_ratio': ratio,
        'population_quality_review': ratio is None or ratio > rules['population_moe_ratio_above'],
        'stale_jobs_review': row['jobs_stale_vintage'],
        'format_high_density': high_density,
        'format_low_car_commute': low_car,
        'format_review': high_density or low_car,
        'format_inputs_missing': density is None or car is None,
        'max_within_model_sensitivity_shift': shift,
        'sensitivity_shift_review': shift >= rules['sensitivity_shift_min'],
    }
    result['review_flags'] = '; '.join(name for name in [
        'nearby_supply_review', 'installation_review', 'population_quality_review',
        'stale_jobs_review', 'format_review', 'format_inputs_missing',
        'sensitivity_shift_review'] if result[name]) or 'none'
    return result


def read_table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def keyed(rows):
    index = {}
    for row in rows:
        z = row['zcta']
        if len(z) != 5 or not z.isdigit() or z in index:
            raise ValueError(f'Invalid or duplicate ZCTA: {z!r}')
        index[z] = row
    return index


def make_rows(root, config):
    if config['version'] != VERSION or config['status'] != 'frozen':
        raise ValueError('Expected the approved frozen version 1.0.0 configuration')
    inputs = config['inputs']
    tables = {}
    for name, spec in inputs.items():
        path = root / spec['path']
        if sha256(path.read_bytes()) != spec['sha256']:
            raise ValueError(f'Frozen input changed: {spec["path"]}; use a new versioned snapshot')
        tables[name] = read_table(path)
    raw = keyed(tables['model_table'])
    if len(raw) != 33640:
        raise ValueError('Unexpected model-table population')
    eligible = {z: r for z, r in raw.items() if boolean(r['eligible'])}
    if len(eligible) != 29901:
        raise ValueError('Unexpected eligible-ZCTA population')
    folds = {r['state']: int(r['fold']) for r in tables['state_folds']}
    if len(folds) != len(tables['state_folds']) or set(folds.values()) != set(range(5)):
        raise ValueError('Invalid frozen state folds')
    model_tables = {name: keyed(tables[spec['input']]) for name, spec in config['models'].items()}
    for name, table in model_tables.items():
        if set(table) != set(eligible):
            raise ValueError(f'Prediction keys do not match eligible data: {name}')
    rows = []
    for z, source in eligible.items():
        pop = int(source['pop'])
        actual = int(source['stores_resident'])
        if pop < 200 or actual < 0:
            raise ValueError(f'Invalid population/target: {z}')
        row = {
            'zcta': z, 'state': source['state'], 'fold': folds[source['state']],
            'pop': pop, 'stores_resident': actual,
            'nbr_stores_0_3mi': int(source['nbr_stores_0_3mi']),
            'contains_installation': boolean(source['contains_installation']),
            'jobs_stale_vintage': boolean(source['jobs_stale_vintage']),
            'pop_moe': number(source['pop_moe']), 'density': number(source['density']),
            'sh_commute_car': number(source['sh_commute_car']),
        }
        for name, spec in config['models'].items():
            prediction = model_tables[name][z]
            if int(prediction['fold']) != row['fold'] or int(prediction['stores_resident']) != actual:
                raise ValueError(f'Fold/target mismatch: {name}, {z}')
            if 'state' in prediction and prediction['state'] != row['state']:
                raise ValueError(f'State mismatch: {name}, {z}')
            value = number(prediction[spec['column']])
            if value is None or value <= 0:
                raise ValueError(f'Invalid prediction: {name}, {z}')
            row[name + '_pred'] = value
            row[name + '_gap'] = value - actual
        row['sensitivity_gap_floor'] = min(row[name + '_gap'] for name in [
            'lead_no_food', 'claude_no_food', 'claude_expanded'])
        # Classification is completed before flags, which never enter this function.
        row['priority'] = classify_priority(row['lead_gap'], row['confirmation_gap'],
                                            row['sensitivity_gap_floor'], config)
        row.update(derive_flags(row, config))
        row['inventory_check'] = 'not_checked'
        row['readiness'] = 'not_assessed'
        row['next_action'] = {
            'P1': 'Prioritize inventory validation and customer-overlap assessment',
            'P2': 'Investigate as capacity permits; verify inventory first',
            'P3': 'Review model disagreement or sensitivity before property work',
            'below_screen_cutoff': 'Retain for audit; no current shortlist priority',
        }[row['priority']]
        rows.append(row)
    order = {name: i for i, name in enumerate(PRIORITIES)}
    rows.sort(key=lambda r: (order[r['priority']], -r['lead_gap'],
                              -r['sensitivity_gap_floor'], r['zcta']))
    counts = {name: 0 for name in PRIORITIES}
    for row in rows:
        counts[row['priority']] += 1
        row['rank_within_priority'] = counts[row['priority']]
    if counts != config['approved_snapshot_counts']:
        raise ValueError(f'Priority counts differ from the approved preview: {counts}')
    return rows


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, FIELDS, lineterminator='\n', extrasaction='ignore')
    writer.writeheader()
    for row in rows:
        values = {k: '' if row[k] is None else format(row[k], '.17g')
                  if isinstance(row[k], float) else row[k] for k in FIELDS}
        writer.writerow(values)
    return stream.getvalue().encode('utf-8')


def report_bytes(summary, groups):
    lines = [
        '# Opportunity priorities — frozen version 1.0.0', '',
        f"Approved and frozen: {summary['frozen_on']}.", '',
        'These are final model-priority lists for this snapshot. Inventory and site readiness '
        'are unassessed; none is a recommendation to open a restaurant.', '',
        '| Priority | Markets | List |', '| --- | ---: | --- |',
    ]
    paths = {'P1': 'priority_1.csv', 'P2': 'priority_2.csv', 'P3': 'priority_3.csv'}
    for name in PRIORITIES[:3]:
        lines.append(f"| {name} | {len(groups[name]):,} | [{paths[name]}](data/processed/tiers_v1/{paths[name]}) |")
    lines.extend([
        f"| Below screening cutoff | {len(groups['below_screen_cutoff']):,} | Included in the all-eligible audit table |", '',
        '[Frozen rule specification](TIER_RULES_V1.md) · '
        '[Machine-readable rules](config/tier_rules_v1.json) · '
        '[All 29,901 eligible areas](data/processed/tiers_v1/all_eligible.csv) · '
        '[First 25 P1 markets](data/processed/tiers_v1/priority_1_first25.csv)', '',
        '## First P1 review batch', '',
        'All inventory checks are `not_checked`; all readiness states are `not_assessed`. '
        'A flag changes the required review, never the priority.', '',
        '| Rank | ZCTA | State | Population | Recorded stores | Lead prediction | Lead gap | Sensitivity floor | Review flags |',
        '| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |',
    ])
    for r in groups['P1'][:25]:
        flags = r['review_flags'].replace('_review', '').replace('_', ' ')
        lines.append(f"| {r['rank_within_priority']} | {r['zcta']} | {r['state']} | {r['pop']:,} | "
                     f"{r['stores_resident']} | {r['lead_pred']:.3f} | {r['lead_gap']:.3f} | "
                     f"{r['sensitivity_gap_floor']:.3f} | {flags} |")
    lines.extend(['', '## P1 review workload', '', '| Review | Markets |', '| --- | ---: |'])
    for flag, count in summary['review_counts']['P1'].items():
        lines.append(f'| {flag} | {count} |')
    lines.extend([
        '', 'Counts overlap because one market can carry multiple flags. A lack of proxy flags '
        'does not establish complete inventory, no nearby stores, or suitable property.', '',
        '## Reproduce and verify', '', '```bash', 'python src/build_tiers_v1.py',
        'python src/build_tiers_v1.py --verify', 'python -m unittest discover -s tests -v', '```', '',
        'The builder uses only the Python standard library and saved out-of-fold predictions. '
        'It checks frozen input fingerprints, keys, folds, targets, and positive predictions; '
        'it does not fit models, alter inputs, or fetch data. `--verify` performs no writes.', '',
        'SHA-256 fingerprints and source paths are recorded in '
        '[the manifest](data/processed/tiers_v1/manifest.json). Preserve ZCTA leading zeros when reading CSVs.', '',
        '## Interpretation', '',
        'Gap thresholds are screening choices, not estimates of profitable additional openings. '
        'Observed count frequencies are context only. No confidence or probability-of-success gate is used. '
        'These rules were reviewed after market names were examined, not preregistered.', '',
        'Store data attribution: [SimpleMaps McDonald\'s locations](https://simplemaps.com/data/business/mcdonalds), '
        'CC BY 4.0; demographic and workplace inputs are supplied Census ACS/LODES features.', '',
    ])
    return '\n'.join(lines).encode('utf-8')


def generate(root=ROOT):
    config_path = root / 'config/tier_rules_v1.json'
    config_raw = config_path.read_bytes()
    config = json.loads(config_raw)
    rows = make_rows(root, config)
    groups = {name: [r for r in rows if r['priority'] == name] for name in PRIORITIES}
    outputs = {'all_eligible.csv': csv_bytes(rows)}
    for name, filename in [('P1', 'priority_1.csv'), ('P2', 'priority_2.csv'), ('P3', 'priority_3.csv')]:
        outputs[filename] = csv_bytes(groups[name])
    outputs['priority_1_first25.csv'] = csv_bytes(groups['P1'][:config['first_review_batch_size']])
    flags = ['nearby_supply_review', 'installation_review', 'population_quality_review',
             'stale_jobs_review', 'format_review', 'format_inputs_missing', 'sensitivity_shift_review']
    summary = {
        'version': VERSION, 'status': 'frozen', 'frozen_on': config['frozen_on'],
        'eligible_zctas': len(rows), 'recorded_stores': sum(r['stores_resident'] for r in rows),
        'priority_counts': {name: len(groups[name]) for name in PRIORITIES},
        'review_counts': {name: {flag: sum(r[flag] for r in groups[name]) for flag in flags} for name in PRIORITIES},
        'inventory_check': 'not_checked for every row', 'readiness': 'not_assessed for every row',
        'probability_gates_used': False, 'flags_change_priority': False,
        'first_review_batch_size': len(groups['P1'][:config['first_review_batch_size']]),
        'first_review_batch_zctas': [r['zcta'] for r in groups['P1'][:config['first_review_batch_size']]],
    }
    report = report_bytes(summary, groups)
    outputs['summary.json'] = json_bytes(summary)
    manifest = {
        'version': VERSION, 'frozen_on': config['frozen_on'],
        'rules_config_sha256': sha256(config_raw),
        'implementation_sha256': sha256((root / 'src/build_tiers_v1.py').read_bytes()),
        'inputs': config['inputs'],
        'outputs': {name: sha256(data) for name, data in outputs.items()},
        'report': {'path': 'TIER_RESULTS_V1.md', 'sha256': sha256(report)},
    }
    outputs['manifest.json'] = json_bytes(manifest)
    return outputs, report, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='Compare with committed release artifacts without writing')
    args = parser.parse_args()
    directory = ROOT / 'data/processed/tiers_v1'
    outputs, report, summary = generate()
    if args.verify:
        mismatches = [name for name, data in outputs.items()
                      if not (directory / name).is_file() or (directory / name).read_bytes() != data]
        if not (ROOT / 'TIER_RESULTS_V1.md').is_file() or (ROOT / 'TIER_RESULTS_V1.md').read_bytes() != report:
            mismatches.append('TIER_RESULTS_V1.md')
        if mismatches:
            raise SystemExit('Frozen output verification failed: ' + ', '.join(mismatches))
        print('PASS: frozen rules, six input hashes, all output bytes, rankings, and counts reproduce.')
    else:
        previous = directory / 'manifest.json'
        if previous.exists() and json.loads(previous.read_bytes())['rules_config_sha256'] != json.loads(outputs['manifest.json'])['rules_config_sha256']:
            raise SystemExit('Frozen v1 rules changed: create a new version instead of overwriting v1.')
        directory.mkdir(parents=True, exist_ok=True)
        for name, data in outputs.items():
            (directory / name).write_bytes(data)
        (ROOT / 'TIER_RESULTS_V1.md').write_bytes(report)
        print('Generated frozen tier lists and report.')
    print(json.dumps(summary['priority_counts'], sort_keys=True))


if __name__ == '__main__':
    main()
