"""Read-only analysis views: base request IDs and scores mapped to frozen original segment order.
The original output files and inference protocol remain untouched."""
from pathlib import Path
import json
from core import sha,hs,save,validate
from core import read as raw_read
def read(p):
 p=Path(p);rows=raw_read(p)
 if p.name in ['tasks.jsonl','formal_scored.jsonl']:
  for x in rows:
   x['inference_request_id']=x['request_id'];x['request_id']=x['base_request_id']
 return rows
