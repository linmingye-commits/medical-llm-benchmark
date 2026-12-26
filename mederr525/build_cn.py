"""Build paired Chinese cases from MedErrBench without editing sentence text."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import csv, json, hashlib, sys
from pathlib import Path
from collections import Counter
from scripts.prepare_b1 import convert
sys.path.insert(0,str(ROOT/'data/preparation/legacy'))
from prepare import PROMPT
from evaluation.submission import export
SIZES={'test':97,'validation':48,'train':335}
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def build(src,dest):
    if not __debug__:raise RuntimeError('Run without -O')
    pins=json.loads(Path('cn.json').read_text())
    old=(ROOT/'prompts/original_b1_array.txt').read_text()
    prefix=old.split('Return only a JSON array',1)[0]
    seen={}; audit=[];keys=[];ids=set();tasks={'a':{},'b1':{}}
    for part in SIZES:
        name=f'{part}/reviewed_data_CN_{part}.csv'
        assert sha((src/name).read_bytes())==pins[name]
        with (src/name).open(encoding='utf-8-sig',newline='') as f:
            rows=list(csv.DictReader(f))
        for r in rows:
            if r['Error Flag']!='1':continue
            cid=r['Text ID'];assert cid not in ids;ids.add(cid)
            log=dict(split=part,case_id=cid,status='alignment',error_type=r['Error Type'])
            audit.append(log)
            lines=r['Sentences'].splitlines()
            t=int(r['Error Sentence ID']);n=len(lines)
            if not 0<=t<n or not all(x.startswith(str(i)+' ') for i,x in enumerate(lines)):continue
            e=[x.split(' ',1)[1] for x in lines]
            c=e.copy();c[t]=r['Corrected Sentence']
            if ''.join(e)!=r['Text'] or ''.join(c)!=r['Corrected Text'] or e[t]!=r['Error Sentence'] or e[t]==c[t]:continue
            if n<2:log['status']='one_segment';continue
            context=''.join(e[:t]+e[t+1:])
            if context in seen:
                log.update(status='repeated_context',kept=seen[context]);continue
            seen[context]=cid
            assert all(s.strip() for s in e+c) and not any('\n' in s or '\r' in s for s in e+c)
            log.update(status='included',target=t,n=n)
            for version,seq in [('error',e),('corrected',c)]:
                a=dict(case_id=cid,version=version,sentence_ids=list(range(n)),request_id=cid+'__'+version,
                       user=PROMPT+'\n'.join(f'{i} {s}' for i,s in enumerate(seq)))
                for k,q in [('a',a),('b1',convert(a,old,prefix,PROMPT))]:
                    rid=sha(('mederr-cn-v1/'+q['request_id']+'/'+q['user']).encode())
                    assert rid not in tasks[k]
                    tasks[k][rid]=(q,t)
                    keys.append([part,k,rid,cid,version,t,n])
    stats=Counter(x['status'] for x in audit)
    assert len(ids)==500 and Counter(x['split'] for x in audit if x['status']=='included')==SIZES
    assert len({x[2] for x in keys})==len(keys)==1920
    dest.mkdir(parents=True,exist_ok=False)
    export(tasks,dest/'jobs')
    save(dest/'keys.json',keys);save(dest/'audit.json',audit)
    save(dest/'manifest.json',dict(split=SIZES,counts=stats,sha256={p.relative_to(dest).as_posix():sha(p.read_bytes()) for p in sorted(dest.rglob('*')) if p.is_file()}))
    print(stats, SIZES,Counter(x['split'] for x in audit if x['status']=='included' and x['target']==x['n']-1))
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
