"""Run from any working directory; paths are resolved relative to this file."""
from pathlib import Path
import argparse,subprocess,sys
root=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--verify-only',action='store_true');args=ap.parse_args()
def run(*parts):subprocess.run([sys.executable,*parts],cwd=root,check=True)
if args.verify_only:
    run('package_manifest.py','--check')
else:
    run('model_round5.py','--data-dir','data/input','--out-dir','results')
run('verify_results.py','--data-dir','data/input')
if not args.verify_only:
    run('food_lodging_sensitivity.py','--data-dir','data/input','--claude-dir','reference/claude')
run('verify_food_sensitivity.py','--data-dir','data/input')
run('rescore_claude.py')
print('All requested checks passed.')
