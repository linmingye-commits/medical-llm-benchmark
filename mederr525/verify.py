"""No model access. Synthetic regression tests in temporary storage."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from score import *
import subprocess
def verify():
    if not __debug__:raise RuntimeError('Do not disable assertions')
    index,parts=catalog()
    check={}
    for k,items in index.items():
        for rid,(q,t) in items.items():
            assert {parts[rid][1]} <= {'test','train','validation'}
            n=len(q['sentence_ids'])
            rows=q['user'].splitlines()[-n:]
            assert [x.split(' ',1)[0] for x in rows]==[str(i+int(k=='b1')) for i in range(n)]
            seq=[x.split(' ',1)[1] for x in rows]
            z=check.setdefault(q['case_id'],{})
            assert z.setdefault(q['version'],(seq,t))==(seq,t)
    assert len(check)==525
    for v in check.values():
        e,t=v['error'];c,j=v['corrected']
        assert len(e)==len(c) and j==t and [i for i in range(len(e)) if e[i]!=c[i]]==[t]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        for mode in ['perfect','reverse','zero','tie']:
            for k,items in index.items():
                with (p/k).open('w') as stream:
                    for rid,(q,t) in items.items():
                        error=q['version']=='error'
                        raw=str(t) if error else 'NONE'
                        if k=='b1':
                            hit=(mode=='perfect' and error) or (mode=='reverse' and not error)
                            raw=json.dumps({str(i+1):50 if mode=='tie' else int(hit and i==t)*100 for i in q['sentence_ids']})
                        print(json.dumps(dict(model='test',request_id=rid,raw_output=raw,protocol='constrained',finish_reason='stop')),file=stream)
            subprocess.run([sys.executable,'-B','score.py','--a',p/'a','--b1',p/'b1','--output',p/mode,'--bootstrap','10'],check=True,stdout=subprocess.DEVNULL)
            with (p/mode/'summary.csv').open() as f:rows=list(csv.DictReader(f))
            assert [int(r['pairs']) for r in rows]==[97,48,335,480,45,525]
            for r in rows:
                assert float(r['BCR'])==1 and float(r['PSR'])==(mode=='perfect') and float(r['reverse_PSR'])==(mode=='reverse')
                assert float(r['PWR'])==dict(perfect=1,reverse=0,zero=.5,tie=.5)[mode]
                assert r['D']==dict(perfect='1.0',reverse='0.0',zero='',tie='')[mode]
                assert float(r['normalized_coverage'])==(mode=='tie')
            print('PASS',mode)
if __name__=='__main__':verify()
