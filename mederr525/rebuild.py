"""Run from mederr525. Offline. Writes only to a fresh local folder."""
import hashlib,json,sys,tempfile
from pathlib import Path
import build_cn,build_en
if not __debug__:raise RuntimeError('Run without -O')
def build(src,ms,out):
    with tempfile.TemporaryDirectory() as temp:
        cn=Path(temp)/'cn'
        en=Path(temp)/'en'
        build_cn.build(src,cn)
        build_en.run(src,ms,en)
        keys=[]
        jobs={'a':{},'b1':{}}
        for lang,d in [('CN',cn),('EN',en)]:
            for line in json.loads((d/'keys.json').read_text()):
                keys.append([lang,*line])
            for k in jobs:
                paths=[d/'jobs'/f'{k}.jsonl'] if lang=='CN' else sorted((d/'blind').glob(f'*/{k}.jsonl'))
                for path in paths:
                    for row in path.read_text().splitlines():
                        q=json.loads(row)
                        jobs[k][q['request_id']]=q
        data={'private/keys.json':json.dumps(keys)}
        for k,items in jobs.items():
            data[f'jobs/{k}.jsonl']=''.join(json.dumps(items[i],ensure_ascii=False)+'\n' for i in sorted(items))
        assert {k:hashlib.sha256(v.encode()).hexdigest() for k,v in data.items()}==json.loads(Path('manifest.json').read_text())
        out.mkdir(exist_ok=False,parents=True)
        for path,text in data.items():
            f=out/path
            f.parent.mkdir(exist_ok=True)
            f.write_bytes(text.encode())
        for lang,d in [('cn',cn),('en',en)]:
            (out/(lang+'_audit.json')).write_bytes((d/'audit.json').read_bytes())
        print('PASS: 525 frozen pairs, exact request and key hashes')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
