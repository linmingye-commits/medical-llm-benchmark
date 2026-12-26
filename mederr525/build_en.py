"""Offline supplemental set. Run in this folder with Python 3.10+ without -O."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import csv, re, sys, json, hashlib, collections, shutil
from pathlib import Path
from evaluation.submission import export
from scripts.prepare_b1 import convert
sys.path.insert(0,str(ROOT/'data/preparation/legacy'))
from prepare import normalize_pair, norm, PROMPT
if not __debug__: raise RuntimeError('Do not use -O')
def grams(text):
    w=re.findall('[a-z0-9]+',text.lower())
    return {' '.join(w[i:i+6]) for i in range(len(w)-5)}
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(b):return hashlib.sha256(b).hexdigest()
def restore(s):
    if s.isascii():return s
    v=s.encode('mac_roman').decode('utf8')
    assert v.encode().decode('mac_roman')==s
    return v
def run(src,ms,out):
    pins=json.loads(Path('en.json').read_text())
    for name,h in pins.items():
        assert sha(((ms if name.startswith('MEDEC') else src)/name).read_bytes())==h
    index=collections.defaultdict(set)
    def add(cid,text):
        for g in grams(text):index[g].add(cid)
    for f in pins:
        if not f.startswith('MEDEC'):continue
        for r in read(ms/f):
            if r['Text ID'].startswith('ms-'):
                for k in ['Text','Corrected Text']:add(r['Text ID'],r[k])
    old=(ROOT/'prompts/original_b1_array.txt').read_text()
    prefix=old.split('Return only a JSON array',1)[0]
    reports=[];keys=[];seen=set();counts=collections.Counter()
    out.mkdir(exist_ok=False)
    for split in ['test','validation','train']:
        tasks={'a':{},'b1':{}}
        for row in read(src/split/f'reviewed_data_EN_{split}.csv'):
            if row['Error Flag']!='1':continue
            cid=row['Text ID']
            assert cid not in seen and cid.startswith('en-'+('val' if split=='validation' else split)+'-')
            seen.add(cid)
            log=dict(case_id=cid,split=split,kind=row['Error Type'],status='structure',encoding='unchanged')
            reports.append(log)
            try:
                r={k:restore(v) for k,v in row.items()}
                if r!=row:log['encoding']='reversible_macroman_utf8'
            except UnicodeError:
                log['status']='encoding';continue
            # Retain only contiguous explicit IDs, verified against both entire texts.
            pieces=re.split(r'(?<!\S)([0-9]+)\s+',norm(r['Sentences']))
            lines=[]
            for i,s in zip(pieces[1::2],pieces[2::2]):
                if i==str(len(lines)) and (not lines or lines[-1].rstrip().endswith(('.', '?', '!', ':', '"'))):lines.append(i+' '+s)
                elif lines:lines[-1]+=i+' '+s
            if pieces[0] or len(lines)<2:continue
            words=norm(r['Text']).split()
            aligned=[]
            offset=0
            for i,line in enumerate(lines):
                frag=line.split(' ',1)[1].split()
                source=words[offset:offset+len(frag)]
                if [w.replace("'","") for w in source]!=[w.replace("'","") for w in frag]:break
                aligned.append(str(i)+' '+' '.join(source))
                offset+=len(frag)
            if len(aligned)!=len(lines) or offset!=len(words):continue
            lines=aligned
            r['Sentences']='\n'.join(lines)
            try:a,_,meta,_,_=normalize_pair(r)
            except (ValueError,AssertionError):continue
            t=meta['new_error_sentence_id']
            if len(meta['groups'][t]['old_ids'])!=1:continue
            if not any(r['Text'].count(q)==1 for q in [r['Error Sentence']]):continue
            if any(re.search(r'(?<=[.!?]) [0-9]+ [A-Z]',x) for x in lines):continue
            text=r['Text']+' '+r['Corrected Text']
            if re.search(r'\b(figure|shown|pictured|image[s]?|illustration|depicted|photograph|exhibit|attached|see below|as follows|following table)\b',text,re.I):
                log['status']='possible_visual';continue
            hits=collections.Counter(z for g in sorted(grams(r['Text'])|grams(r['Corrected Text'])) for z in sorted(index.get(g,())))
            if hits:log['nearest'],log['shared_6grams']=hits.most_common(1)[0]
            if max(hits.values(),default=0)>=5:
                log['status']='possible_overlap';continue
            log['status']='included'
            counts[split]+=1
            for v in ['Text','Corrected Text']:add(cid,r[v])
            for q in a:
                for k,b in [('a',q),('b1',convert(q,old,prefix,PROMPT))]:
                    rid=sha(('mederr-en-v1/'+b['request_id']+'/'+b['user']).encode())
                    assert rid not in tasks[k]
                    tasks[k][rid]=(b,t)
                    keys.append([split,k,rid,cid,q['version'],t,len(q['sentence_ids'])])
        export(tasks,out/'blind'/split)
    assert len(seen)==512 and len(keys)==4*sum(counts.values())
    (out/'keys.json').write_text(json.dumps(keys))
    (out/'audit.json').write_text(json.dumps(reports,indent=2))
    print(counts,collections.Counter(i['status'] for i in reports))
    print(collections.Counter(i['encoding'] for i in reports if i['status']=='included'))
    shutil.copy('MEDERR_LICENSE.txt',out/'blind')
    shutil.copy('README.md',out/'blind')
    files={str(f.relative_to(out)):sha(f.read_bytes()) for f in out.rglob('*') if f.is_file()}
    (out/'manifest.json').write_text(json.dumps(dict(counts=counts,sha256=files),indent=2))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
