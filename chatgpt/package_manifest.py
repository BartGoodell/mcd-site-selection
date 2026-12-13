"""Fingerprint tracked evidence files; ignore runtime/cache artifacts."""
from pathlib import Path
import argparse,hashlib,json
root=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();mode=ap.add_mutually_exclusive_group(required=True);mode.add_argument('--write',action='store_true');mode.add_argument('--check',action='store_true');args=ap.parse_args()
skip={'packages','.venv','__pycache__','plot-cache','.git'}
files={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file() and not skip.intersection(p.relative_to(root).parts) and p.name!='manifest.sha256.json' and p.suffix not in {'.pyc','.zip','.log'}}
dest=root/'manifest.sha256.json'
if args.write:
    dest.write_text(json.dumps(files,indent=2)+'\n');print('Wrote manifest for',len(files),'files')
else:
    expected=json.loads(dest.read_text());missing=set(expected)-set(files);extra=set(files)-set(expected);changed=[n for n in set(expected)&set(files) if expected[n]!=files[n]]
    assert not missing and not extra and not changed,{'missing':sorted(missing),'extra':sorted(extra),'changed':sorted(changed)}
    print('Manifest PASS:',len(files),'files')
