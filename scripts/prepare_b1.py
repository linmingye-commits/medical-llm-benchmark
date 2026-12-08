"""Reconstruct the frozen formal B1-fix prompt records, without inference."""
from pathlib import Path
import argparse,json,re,hashlib
R=Path(__file__).resolve().parents[1]
hs=lambda s:hashlib.sha256(s.encode()).hexdigest()


def convert(t,old_prefix,common,prefix_a):
    assert t['user'].startswith(prefix_a)
    body=t['user'][len(prefix_a):]
    parts=[re.fullmatch(r'([0-9]+) (.*)',x) for x in body.splitlines()];assert all(parts)
    n=len(parts);newbody='\n'.join(f'{i+1} {x[2]}' for i,x in enumerate(parts))
    spec=f'There are exactly {n} numbered text segments, with IDs from 1 to {n}, inclusive.\n\n'
    fmt=('Return a JSON object mapping every segment ID to its suspicion score. Include every segment ID exactly once, including segments with a score of 0.\n\n'
         'Return only the JSON object. Do not include explanations or omit any segment.\n\n')
    return dict(request_id=t['request_id']+'__B1e_constrained',base_request_id=t['request_id'],case_id=t['case_id'],
        version=t['version'],protocol='B1e_constrained',user=common+spec+fmt+newbody,
        sentence_ids=t['sentence_ids'],display_ids=list(range(1,n+1)),
        display_to_original={str(i+1):i for i in range(n)},output_format='object',
        body_sha256=hs(body),medical_segments_sha256=hs(json.dumps([x[2] for x in parts],ensure_ascii=False)),
        source_B1_input_sha256=hs(old_prefix+body),constraint='fixed_one_based_JSON_object_0_to_100')


def main():
    p=argparse.ArgumentParser();p.add_argument('--a7-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,default=R/'local/data_b1');a=p.parse_args()
    if a.output.exists():raise FileExistsError('Use a new output directory')
    old=(R/'prompts/original_b1_array.txt').read_text()
    common=old.split('Return only a JSON array',1)[0]
    prefix_a=(a.a7_dir/'instruction.txt').read_text()
    records=[convert(json.loads(x),old,common,prefix_a) for x in (a.a7_dir/'tasks.jsonl').read_text().splitlines()]
    payload=''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records)
    expected=json.loads((R/'data/b1_frozen_reference.json').read_text())
    if hs(payload)!=expected['tasks_sha256']:raise ValueError('B1 reconstruction differs from historical frozen tasks')
    a.output.mkdir(parents=True);(a.output/'tasks.jsonl').write_text(payload)
    for name in ['gold.jsonl','smoke_gold.jsonl','number_mapping.jsonl','case_ids.txt']:
        (a.output/name).write_bytes((a.a7_dir/name).read_bytes())
    training=[json.loads(x) for x in (a.a7_dir/'smoke.jsonl').read_text().splitlines()]
    smoke=[]
    for t in training:
        if t['case_id']=='ms-train-0':
            q=convert(t,old,common,prefix_a);q['request_id']=q['base_request_id']+'__B1e_constrained';smoke.append(q)
    (a.output/'constrained_smoke_tasks.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in smoke))
    print('PASS: formal B1-fix tasks match historical bytes; private data written to',a.output)


if __name__=='__main__':main()
