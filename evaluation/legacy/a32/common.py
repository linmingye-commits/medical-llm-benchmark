from pathlib import Path
import hashlib,json,re,os,time

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def user_sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def save(path,value):
    path=Path(path);tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,path)

def read_jsonl(path):
    path=Path(path)
    if not path.is_file():raise FileNotFoundError(f'Required file is missing: {path}')
    return [json.loads(line)for line in path.read_text(encoding='utf-8').splitlines()if line.strip()]

def parse_output(raw,ids,eos,truncated):
    text=raw.strip()
    if truncated or not eos:return dict(parsed=None,valid=False,invalid_reason='truncated_or_missing_eos')
    if text=='NONE':return dict(parsed=text,valid=True,invalid_reason=None)
    if re.fullmatch(r'0|[1-9]\d*',text):
        if int(text)in ids:return dict(parsed=text,valid=True,invalid_reason=None)
        return dict(parsed=None,valid=False,invalid_reason='out_of_range')
    return dict(parsed=None,valid=False,invalid_reason='invalid_format')

def validate_inputs(root):
    root=Path(root);audit=json.loads((root/'data_audit.json').read_text())
    for n,h in audit['sha256'].items():
        if sha(root/n)!=h:raise ValueError(f'Frozen input hash mismatch: {n}')
    tasks=read_jsonl(root/'tasks.jsonl');gold=read_jsonl(root/'gold.jsonl')
    t={x['request_id']:x for x in tasks};g={x['request_id']:x for x in gold}
    if len(t)!=len(tasks)or len(g)!=len(gold):raise ValueError('Duplicate input/gold request_id')
    if set(t)!=set(g):raise ValueError('Input/gold request_id mismatch')
    pairs={}
    for q,x in t.items():
        if x['version']not in ['error','corrected']:raise ValueError(('invalid_version',q))
        if not x['sentence_ids']or len(set(x['sentence_ids']))!=len(x['sentence_ids']):raise ValueError(('invalid_sentence_ids',q))
        p=pairs.setdefault(x['case_id'],{})
        if x['version']in p:raise ValueError(('duplicate_case_version',q))
        p[x['version']]=q
        if g[q]['case_id']!=x['case_id']or g[q]['version']!=x['version']:raise ValueError(('gold_metadata',q))
        if x['version']=='corrected'and g[q]['answer']!='NONE':raise ValueError(('corrected_answer',q))
        if x['version']=='error'and g[q]['answer']not in {str(i)for i in x['sentence_ids']}:raise ValueError(('invalid_gold_number',q))
    if any(set(x)!= {'error','corrected'}for x in pairs.values()):raise ValueError('Each case must contain error and corrected exactly once')
    if len(tasks)!=audit['requests']or len(pairs)!=audit['eligible_pairs']:raise ValueError('Declared input counts mismatch')
    return audit,tasks,g,pairs

def validate_protocol_inputs(root,protocol):
    """Bind BOTH current answers and inputs to the original execution record."""
    root=Path(root);current=json.loads((root/'data_audit.json').read_text());recorded=protocol['data']['sha256']
    if set(current['sha256'])!=set(recorded):raise ValueError('Runtime input manifest key set differs from current manifest')
    for n,run_hash in recorded.items():
        if current['sha256'][n]!=run_hash:raise ValueError(('runtime_input_or_answer_version_mismatch',n))
        if sha(root/n)!=run_hash:raise ValueError(('runtime_input_or_answer_hash_mismatch',n))
    return True
