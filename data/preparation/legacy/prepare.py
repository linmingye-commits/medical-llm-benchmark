"""Rebuild all original eligible pairs; conservatively join explicit BP unit fragments."""
from pathlib import Path
import csv,re,json,random,collections,difflib
from common import sha,user_sha
R=Path(__file__).resolve().parent
PROMPT='Review the numbered clinical case below. It contains either one medical error\nor no medical error. If there is an error, return only the number of the\nsentence containing it. If there is no error, return only NONE.\n\n'
REV='e9173f861b39706946b6a127394992c00535b1e3'
def norm(s):return ' '.join(s.split())
def immutable(name,data):
    p=R/name;content=data.encode('utf-8')
    if p.exists()and p.read_bytes()!=content:raise RuntimeError(f'Refusing to change frozen preparation artifact: {p}')
    if not p.exists():p.write_bytes(content)
def jlines(name,rows):immutable(name,''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in rows))
def original(row):
    target=int(row['Error Sentence ID']);ids=[];a=[];b=[]
    for line in row['Sentences'].strip().splitlines():
        m=re.fullmatch(r'\s*(\d+)\s+(.+)',line);assert m,('malformed_line',line)
        i,s=int(m[1]),m[2];ids.append(i);a.append(s)
        if i==target:
            assert norm(s)==norm(row['Error Sentence']),('error_annotation',i)
            s=row['Corrected Sentence']
        b.append(s)
    assert len(set(ids))==len(ids)and target in ids,('numbering',ids,target)
    assert norm(' '.join(a))==norm(row['Text']),'original_rejoin'
    assert norm(' '.join(b))==norm(row['Corrected Text']),'corrected_rejoin'
    return ids,a,b,target
def join_rule(previous,current,next_sentence):
    p,c,n=previous.strip(),current.strip(),next_sentence.strip()
    if re.search(r'\bmm$',p)and re.match(r'^Hg(?:\b|[.,])',c):return 'join_mm_with_Hg_fragment'
    if re.search(r'\d+(?:/\d+)?$',p)and re.fullmatch(r'mm',c)and re.match(r'^Hg(?:\b|[.,])',n):return 'join_numeric_value_with_standalone_mm'
    if re.search(r'\d+(?:/\d+)?$',p)and re.match(r'^mmHg(?:\b|[.,])',c):return 'join_numeric_value_with_mmHg_fragment'
    if re.search(r'\bblood pressure is$',p,re.I)and re.fullmatch(r'\d+/\d+\s+mm',c)and re.match(r'^Hg(?:\b|[.,])',n):return 'join_BP_label_with_value_and_split_unit'
    return None
def normalize_pair(row):
    ids,a,b,target=original(row);groups=[];events=[];uncertain=[]
    for k,i in enumerate(ids):
        prev=groups[-1]if groups else None
        ra=join_rule(prev['error'],a[k],a[k+1]if k+1<len(a)else '')if prev else None
        rb=join_rule(prev['corrected'],b[k],b[k+1]if k+1<len(b)else '')if prev else None
        if ra and ra==rb:
            events.append(dict(case_id=row['Text ID'],rule=ra,left_old_ids=list(prev['old_ids']),right_old_id=i,error_left=prev['error'],error_right=a[k],corrected_left=prev['corrected'],corrected_right=b[k]))
            prev['old_ids'].append(i);prev['error']+=' '+a[k];prev['corrected']+=' '+b[k];prev['rules'].append(ra)
        else:
            if ra or rb:uncertain.append(dict(case_id=row['Text ID'],old_id=i,reason='asymmetric_join_candidate_kept',error_rule=ra,corrected_rule=rb))
            groups.append(dict(old_ids=[i],error=a[k],corrected=b[k],rules=[]))
    mapping={str(old):new for new,g in enumerate(groups)for old in g['old_ids']};new_target=mapping[str(target)]
    assert norm(' '.join(g['error']for g in groups))==norm(row['Text'])
    assert norm(' '.join(g['corrected']for g in groups))==norm(row['Corrected Text'])
    changed=[j for j,g in enumerate(groups)if g['error']!=g['corrected']];assert changed==[new_target]
    assert target in groups[new_target]['old_ids']
    for j,g in enumerate(groups):
        text=g['error'].strip()
        if len(text)<=40 and not re.search(r'[.!?]["\']?$',text):
            uncertain.append(dict(case_id=row['Text ID'],old_ids=g['old_ids'],new_id=j,text=text,reason='short_nonterminal_fragment_kept_no_safe_unit_rule'))
    meta=dict(case_id=row['Text ID'],original_error_sentence_id=target,new_error_sentence_id=new_target,old_to_new=mapping,groups=[dict(new_id=j,old_ids=g['old_ids'],rules=g['rules'])for j,g in enumerate(groups)],original_sentence_count=len(ids),new_sentence_count=len(groups),only_target_group_changed=True,original_and_corrected_rejoin_match=True,display_whitespace_cleanups=[dict(version=v,new_id=j,raw_text=g[v],display_text=norm(g[v]))for j,g in enumerate(groups)for v in ['error','corrected']if g[v]!=norm(g[v])])
    tasks=[];gold=[]
    for version,answer in [('error',str(new_target)),('corrected','NONE')]:
        q=row['Text ID']+'__'+version;text=PROMPT+'\n'.join(f'{j} {norm(g[version])}'for j,g in enumerate(groups))
        tasks.append(dict(request_id=q,case_id=row['Text ID'],version=version,user=text,sentence_ids=list(range(len(groups)))))
        gold.append(dict(request_id=q,case_id=row['Text ID'],version=version,answer=answer,error_type=row['Error Type'],original_error_sentence_id=target,new_error_sentence_id=new_target,original_error_sentence=row['Error Sentence'],original_corrected_sentence=row['Corrected Sentence']))
    return tasks,gold,meta,events,uncertain
def read(name):
    with(R/'sources/MEDEC-MS'/name).open(newline='',encoding='utf-8')as f:return list(csv.DictReader(f))
def main():
    rows=read('MEDEC-MS-ValidationSet-with-GroundTruth-and-ErrorType.csv');eligibility=[];eligible=[]
    for row in rows:
        if not row['Text ID'].strip()or row['Error Flag']!='1':continue
        try:original(row);eligible.append(row);eligibility.append(dict(case_id=row['Text ID'],eligible=True))
        except(AssertionError,ValueError)as e:eligibility.append(dict(case_id=row['Text ID'],eligible=False,first_failure=repr(e)))
    jlines('eligibility_audit.jsonl',eligibility)
    if len(eligible)!=256:raise RuntimeError(f'Eligibility mismatch: expected 256, got {len(eligible)}; inspect eligibility_audit.jsonl. No padding applied.')
    tasks=[];gold=[];maps=[];merges=[];kept=[]
    for row in eligible:
        t,g,m,e,u=normalize_pair(row);tasks+=t;gold+=g;maps.append(m);merges+=e;kept+=u
    assert len(tasks)==512 and len({x['request_id']for x in tasks})==512
    random.Random(20261128).shuffle(tasks)
    smoke=[];smoke_gold=[]
    for row in read('MEDEC-Full-TrainingSet-with-ErrorType.csv'):
        if not row['Text ID'].strip()or row['Error Flag']!='1':continue
        try:t,g,_,_,_=normalize_pair(row)
        except(AssertionError,ValueError):continue
        smoke+=t;smoke_gold+=g
        if len(smoke)==4:break
    assert len(smoke)==4 and not({x['case_id']for x in smoke}&{x['case_id']for x in tasks})
    for n,data in [('tasks.jsonl',tasks),('gold.jsonl',gold),('smoke.jsonl',smoke),('smoke_gold.jsonl',smoke_gold),('number_mapping.jsonl',maps),('unit_merge_events.jsonl',merges),('unresolved_fragments.jsonl',kept)]:jlines(n,data)
    immutable('case_ids.txt',''.join(r['Text ID']+'\n'for r in eligible));immutable('instruction.txt',PROMPT)
    input_names=['tasks.jsonl','gold.jsonl','smoke.jsonl','smoke_gold.jsonl','number_mapping.jsonl','unit_merge_events.jsonl','unresolved_fragments.jsonl','case_ids.txt','instruction.txt','eligibility_audit.jsonl']
    summary=dict(data_revision=REV,validation_records=len(rows),empty_id_records=sum(not x['Text ID'].strip()for x in rows),error_records=len(eligibility),excluded=len(eligibility)-len(eligible),eligible_pairs=len(eligible),requests=len(tasks),shuffle_seed=20261128,error_types=dict(collections.Counter(r['Error Type']for r in eligible)),merged_cases=sum(m['new_sentence_count']<m['original_sentence_count']for m in maps),removed_sentence_boundaries=sum(m['original_sentence_count']-m['new_sentence_count']for m in maps),merge_rules=dict(collections.Counter(e['rule']for e in merges)),retained_fragment_records=len(kept),zero_gold_answers=sum(g['version']=='error'and g['answer']=='0'for g in gold),source_sha256={n:sha(R/'sources/MEDEC-MS'/n)for n in ['MEDEC-MS-ValidationSet-with-GroundTruth-and-ErrorType.csv','MEDEC-Full-TrainingSet-with-ErrorType.csv']},sha256={n:sha(R/n)for n in input_names})
    immutable('data_audit.json',json.dumps(summary,ensure_ascii=False,indent=2)+'\n');print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
