from pathlib import Path
import argparse,json
from core import *
R=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--model',required=True);p.add_argument('--stage',choices=['smoke','pilot','formal'],required=True);a=p.parse_args();O=R/('results_constrained_pilot'if a.stage in ['smoke','pilot']else 'results')/a.model
manifest=validate(R);proto=json.loads((O/f'protocol_{a.stage}.json').read_text());assert proto['input_hashes']==manifest
name={'smoke':'constrained_smoke_tasks.jsonl','pilot':'constrained_pilot_tasks.jsonl','formal':'tasks.jsonl'}[a.stage];assert sha(R/name)==proto['tasks_sha256'];tasks=read(R/name);out=read(O/f'{a.stage}_outputs.jsonl');idx={t['request_id']:t for t in tasks};assert len(idx)==len(tasks)==len(out)==len({x['request_id']for x in out});assert set(idx)=={x['request_id']for x in out}
gold={x['request_id']:x for x in read(R/('smoke_gold.jsonl'if a.stage=='smoke'else 'gold.jsonl'))};scored=[]
for x in out:
 t=idx[x['request_id']];assert x['input_sha256']==hs(t['user']) and x['run_fingerprint']==proto['run_fingerprint'];q=parse(x['raw_output'],t,x['eos']);assert q['valid']==x['valid'] and q['scores']==x['scores'];g=gold[t['base_request_id']]
 z=dict(x);z.update(target_index=t['sentence_ids'].index(g['new_error_sentence_id']),error_type=g['error_type'],sentence_ids=t['sentence_ids'],display_ids=t['display_ids'],display_to_original=t['display_to_original']);scored.append(z)
(O/f'{a.stage}_scored.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in scored))
if a.stage=='smoke' and any(x['token_cap_reached']for x in scored):raise ValueError('Smoke output budget exhausted')
check_parser();save(O/f'{a.stage}_validation.json',dict(status='PASS',requests=len(scored),valid=sum(x['valid']for x in scored),invalid=sum(not x['valid']for x in scored),parser_boundaries_pass=True,input_gold_protocol_bound=True,no_answer_offset_or_imputation=True,accuracy_not_gate=True))
print(a.model,a.stage,'scored',len(scored),'valid',sum(x['valid']for x in scored))
