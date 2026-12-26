"""Score one complete MedErrBench525 run and generate separate source-split reports."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import sys,json,tempfile,argparse,csv
from pathlib import Path
from evaluation import benchmark as b
from evaluation.submission import frozen,read_run

from supplement import catalog

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('a','b1','output'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--bootstrap',type=int,default=2000)
    a=p.parse_args()
    index,parts=catalog()
    rows={k:read_run(getattr(a,k),index[k],k) for k in index}
    if rows['a'][0][0]!=rows['b1'][0][0] or a.bootstrap<0:raise ValueError('Model mismatch or invalid bootstrap')
    a.output.mkdir(parents=True,exist_ok=False)
    b.SPLITS={'CN_test':97,'CN_validation':48,'CN_train':335,'CN_pooled':480,'EN_pooled':45,'all525':525}
    summary=[]
    with tempfile.TemporaryDirectory() as d:
        for split in b.SPLITS:
            sub={k:{i:x for i,x in v.items() if split=='all525' or split in ('_'.join(parts[i]),parts[i][0]+'_pooled')} for k,v in index.items()}
            if any(len(x)!=2*b.SPLITS[split] for x in sub.values()):raise ValueError(split)
            b.split_catalog=lambda s,source:sub
            out=a.output/split
            sys.argv=['score.py','score','--split',split,'--output',str(out),'--bootstrap',str(a.bootstrap)]
            for k in index:
                fp=Path(d)/k
                fp.write_text(''.join(json.dumps(rows[k][1][i])+'\n' for i in sub[k]),encoding='utf8')
                sys.argv.extend(['--'+k,str(fp)])
            b.main()
            report=out/'summary.json'
            doc=json.loads(report.read_text())
            doc['version']='mederr-525-v1'
            report.write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
            with (out/'summary.csv').open(encoding='utf8') as f:r=next(csv.DictReader(f))
            funnel=json.loads((out/'summary.json').read_text())['runs'][0]['b1']['funnel']
            f,h=funnel['psr_pass'],funnel['reverse_pass']
            r.update(forward_n=f,reverse_n=h,C=(f+h)/len(sub['a'])*2,D=f/(f+h) if f+h else '')
            summary.append(r)
    with (a.output/'summary.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
if __name__=='__main__':main()
