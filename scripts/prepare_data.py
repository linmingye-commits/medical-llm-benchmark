"""Execute the unchanged historical A7 preparer in a new private work directory."""
from pathlib import Path
import argparse,json,shutil,subprocess,sys,hashlib
R=Path(__file__).resolve().parents[1]


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--official-repo',type=Path,required=True)
    p.add_argument('--output',type=Path,default=R/'local/data_a7');a=p.parse_args()
    a.output=a.output.resolve()
    if a.output.exists():raise FileExistsError('Use a new output directory; no overwrite is allowed')
    reference=json.loads((R/'data/frozen_checksums.json').read_text())
    source=a.official_repo/'MEDEC-MS'
    for n,h in reference['source_sha256'].items():
        if digest(source/n)!=h:raise ValueError('Official source version/hash mismatch: '+n)
    a.output.mkdir(parents=True)
    for n in ['prepare.py','common.py']:
        shutil.copyfile(R/'data/preparation/legacy'/n,a.output/n)
    target=a.output/'sources/MEDEC-MS';target.mkdir(parents=True)
    for n in reference['source_sha256']:shutil.copyfile(source/n,target/n)
    subprocess.run([sys.executable,str(a.output/'prepare.py')],cwd=a.output,check=True)
    for n,h in reference['sha256'].items():
        if digest(a.output/n)!=h:raise ValueError('Reconstruction differs: '+n)
    print('PASS: all frozen A7 input/answer artifacts match historical SHA256.')


if __name__=='__main__':main()
