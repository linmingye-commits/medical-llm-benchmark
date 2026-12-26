"""Frozen 525-pair supplement. Only inputs() is used to prepare generations."""
from pathlib import Path
import hashlib,json,re
def read(name):
    b=(Path('local')/name).read_bytes()
    if hashlib.sha256(b).hexdigest()!=json.loads(Path('manifest.json').read_text())[name]:
        raise ValueError('Digest mismatch: '+name)
    return b.decode('utf8')

def inputs(split,track):
    if split!='new525':raise ValueError(split)
    tasks={};groups={True:[],False:[]}
    for line in read('jobs/'+track+'.jsonl').splitlines():
        q=json.loads(line);key=q['request_id'];user=q['user']
        ids=[int(x) for x in re.findall(r'^([0-9]+) ',user.split('\n\n')[-1],re.M)]
        n=len(ids);off=int(track=='b1')
        if ids!=list(range(off,n+off)) or n<2 or key in tasks or set(q)!={'request_id','user'}:raise ValueError(key)
        tasks[key]=dict(user=user,sentence_ids=list(range(n)),display_ids=list(range(1,n+1)))
        groups[bool(re.search('[一-鿿]',user))].append(key)
    if [len(groups[x]) for x in [True,False]]!=[960,90]:raise ValueError('Expected 960 CN and 90 EN')
    smoke={}
    for g in groups.values():
        for key in (max(g,key=lambda i:len(tasks[i]['user'])),max(g,key=lambda i:(len(tasks[i]['sentence_ids']),i))):
            smoke['smoke_'+key]=tasks[key]
        if sum('smoke_'+i in smoke for i in g)<2:
            key=next(i for i in g if 'smoke_'+i not in smoke)
            smoke['smoke_'+key]=tasks[key]
    return None,smoke,tasks

def catalog():
    tasks={k:inputs('new525',k)[2] for k in ['a','b1']}
    idx={'a':{},'b1':{}};parts={};cases={}
    for lang,s,k,rid,cid,v,t,n in json.loads(read('private/keys.json')):
        q=tasks[k].pop(rid)
        if rid in parts or len(q['sentence_ids'])!=n or not 0<=t<n:raise ValueError(cid)
        parts[rid]=(lang,s)
        q.update(case_id=cid,version=v,output_format='object')
        idx[k][rid]=(q,t)
        a=cases.setdefault(cid,{})
        seq=[x.split(' ',1)[1] for x in q['user'].splitlines()[-n:]]
        if a.setdefault(v,(seq,t,lang,s))!=(seq,t,lang,s):raise ValueError(cid)
    if any(tasks.values()) or len(cases)!=525:raise ValueError('Incomplete keys')
    for cid,pair in cases.items():
        e,t,l,s=pair['error'];c,u,m,z=pair['corrected']
        if (t,l,s,len(e))!=(u,m,z,len(c)) or [i for i in range(len(e)) if e[i]!=c[i]]!=[t]:raise ValueError(cid)
    return idx,parts
