"""Download only the pinned public MEDEC-MS train/validation files privately."""
from pathlib import Path
import argparse,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=R/'local/upstream/MEDEC');a=p.parse_args()
 ref=json.loads((R/'data/frozen_checksums.json').read_text())
 for name,h in ref['source_sha256'].items():
  out=a.output/'MEDEC-MS'/name;out.parent.mkdir(parents=True,exist_ok=True)
  if out.exists():
   if hashlib.sha256(out.read_bytes()).hexdigest()!=h:raise ValueError('Existing file hash mismatch; refusing overwrite')
   continue
  url='https://raw.githubusercontent.com/abachaa/MEDEC/'+ref['data_revision']+'/MEDEC-MS/'+name
  with urllib.request.urlopen(url,timeout=25) as r:data=r.read()
  if hashlib.sha256(data).hexdigest()!=h:raise ValueError('Downloaded data hash mismatch')
  with out.open('xb') as f:f.write(data)
  print('Verified',name,len(data),flush=True)
 print('Public MEDEC-MS files ready. Retain CC BY 4.0 attribution; do not add local/ to Git.')
if __name__=='__main__':main()
