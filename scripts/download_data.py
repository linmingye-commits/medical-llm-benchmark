"""Fetch pinned public MEDEC-MS sources only. Existing files must match."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'local/upstream/MEDEC')
    parser.add_argument('--split', choices=['validation', 'val', 'test', 'train', 'all'],
                        help='Without this flag, keep the original train + validation download.')
    args = parser.parse_args()
    ref = json.loads((ROOT/'data/MEDEC-MS-Paired/manifest.json').read_text())
    names = {'validation': 'MEDEC-MS-ValidationSet-with-GroundTruth-and-ErrorType.csv',
             'test': 'MEDEC-MS-TestSet-with-GroundTruth-and-ErrorType.csv',
             'train': 'MEDEC-Full-TrainingSet-with-ErrorType.csv'}
    splits = {None: ['train', 'validation'], 'all': list(names),
              'val': ['validation']}.get(args.split, [args.split])
    for split in splits:
        name = names[split]
        out = args.output/'MEDEC-MS'/name
        expected = ref['source_sha256'][name]
        if out.exists():
            if hashlib.sha256(out.read_bytes()).hexdigest() != expected:
                raise ValueError(f'Existing file hash mismatch, refusing overwrite: {out}')
        else:
            url = f"https://raw.githubusercontent.com/abachaa/MEDEC/{ref['revision']}/MEDEC-MS/{name}"
            try:
                with urlopen(url, timeout=60) as response:
                    payload = response.read()
            except URLError as exc:
                if not shutil.which('curl'):
                    raise SystemExit(f'{exc}. Use a verified offline copy in {out.parent}.')
                print('Trying system curl with TLS verification enabled.', flush=True)
                payload = subprocess.check_output([
                    'curl', '-q', '--fail', '--silent', '--show-error', '--max-time', '90',
                    '--proto', '=https', url])
            if hashlib.sha256(payload).hexdigest() != expected:
                raise ValueError(f'Downloaded data hash mismatch: {name}')
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open('xb') as stream:
                stream.write(payload)
        print('Verified', name, flush=True)
    print('Keep the CC BY 4.0 attribution and leave local/ out of Git.')


if __name__ == '__main__':
    main()
