from pathlib import Path
import json,collections
from core import read,save
R=Path(__file__).resolve().parent;O=R/'analysis';out=[]
for m in ['7b','32b']:
 x=read(R/'results'/m/'formal_scored.jsonl')
 for version in ['all','error','corrected']:
  rows=[q for q in x if version=='all' or q['version']==version];valid=[q for q in rows if q['valid']];freq=collections.Counter(v for q in valid for v in q['scores']);n=sum(freq.values());out.append(dict(model=m,version=version,requests=len(rows),valid_requests=len(valid),scored_segments=n,frequency={str(k):v for k,v in sorted(freq.items())},distinct_score_values=len(freq),fraction_0_50_100=sum(freq[k]for k in [0,50,100])/n if n else None,fraction_multiples_5=sum(v for k,v in freq.items()if k%5==0)/n if n else None,all_zero_vectors=sum(sum(q['scores'])==0 for q in valid),note='Segment-frequency description only, not independent replicates for inference.'))
save(O/'score_distribution.json',out);print([(q['model'],q['version'],q['distinct_score_values'],q['fraction_0_50_100'])for q in out])
