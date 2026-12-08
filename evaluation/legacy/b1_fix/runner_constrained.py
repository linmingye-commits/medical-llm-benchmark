from pathlib import Path
import os,sys,json,time,fcntl,platform,subprocess,argparse
from core import *
from recovery import recover_records
from json_constraint import FixedScoreObject
R=Path(__file__).resolve().parent;p=argparse.ArgumentParser();p.add_argument('--model',choices=['7b','32b'],required=True);p.add_argument('--stage',choices=['pilot','formal'],required=True);a=p.parse_args();O=R/('results_constrained_pilot'if a.stage=='pilot'else 'results')/a.model;O.mkdir(parents=True,exist_ok=True);lock=(O/'runner.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert json.loads((R/'constraint_checks.json').read_text())['constraint_sha256']==sha(R/'json_constraint.py')
if a.stage=='pilot':
 assert json.loads((R/'pilot_analysis/selection.json').read_text())['status']=='CONSTRAINED_PILOT_REQUIRED'
 for m in ['7b','32b']:assert json.loads((R/'results'/m/'pilot_complete.json').read_text())['requests']==256
c=json.loads((R/f'config_{a.model}_constrained.json').read_text());manifest=validate(R);check_parser()
if a.stage=='formal':
 freeze=json.loads((R/'protocol_frozen.json').read_text());assert freeze['status']=='PASS' and freeze['tasks_sha256']==sha(R/'tasks.jsonl')
import torch,transformers
from transformers import AutoTokenizer,AutoModelForCausalLM,GenerationConfig
assert torch.__version__==c['torch'] and transformers.__version__==c['transformers'];assert os.environ.get('SLURM_JOB_ID') and torch.cuda.is_available();assert c['batch_size']==1 and c['truncation'] is False
torch.set_num_threads(c['cpu_threads']);torch.manual_seed(c['seed']);torch.cuda.manual_seed_all(c['seed']);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
tok=AutoTokenizer.from_pretrained(c['model_path'],local_files_only=True);model=AutoModelForCausalLM.from_pretrained(c['model_path'],local_files_only=True,torch_dtype=getattr(torch,c['dtype']),attn_implementation=c['attention']).to('cuda').eval().requires_grad_(False)
assert str(next(model.parameters()).dtype)=='torch.'+c['dtype'] and model.config._attn_implementation==c['attention']
grammars={}
stop=model.generation_config.eos_token_id;stops=stop if isinstance(stop,list)else [stop]
scripts={n:sha(R/n)for n in ['runner_constrained.py','core.py','evaluate_constrained.py','recovery.py','analysis_plan.json','json_constraint.py']}
def budget(t):return c['token_budget']['intercept']+c['token_budget']['per_segment']*len(t['sentence_ids'])
def render(t):return tok.apply_chat_template([{'role':'user','content':t['user']}],tokenize=False,add_generation_prompt=True)
def run(stage):
 name={'smoke':'constrained_smoke_tasks.jsonl','pilot':'constrained_pilot_tasks.jsonl','formal':'tasks.jsonl'}[stage];items=read(R/name)
 extra={}
 if stage=='formal':extra=json.loads((R/'protocol_frozen.json').read_text())
 fingerprint=hs(json.dumps(dict(config=c,inputs=manifest,tasks_sha256=sha(R/name),scripts=scripts,template=hs(tok.chat_template),frozen=extra),sort_keys=True));proto=dict(config=c,input_hashes=manifest,tasks_sha256=sha(R/name),script_hashes=scripts,chat_template_sha256=hs(tok.chat_template),run_fingerprint=fingerprint,job_id=os.environ['SLURM_JOB_ID'],gpu=torch.cuda.get_device_name(),hostname=platform.node(),python=sys.version,torch=torch.__version__,transformers=transformers.__version__,stage=stage,started_unix=time.time(),EOS_ids=stops,frozen=extra)
 for t in items:
  if len(tok(render(t),add_special_tokens=False)['input_ids'])+budget(t)>model.config.max_position_embeddings:raise ValueError('Input truncation forbidden')
 protocol_path=O/f'protocol_{stage}.json'
 if protocol_path.exists():assert json.loads(protocol_path.read_text())['run_fingerprint']==fingerprint
 else:save(protocol_path,proto)
 save(O/f"attempt_{stage}_{os.environ['SLURM_JOB_ID']}.json",proto);(O/'chat_template.jinja').write_text(tok.chat_template)
 path=O/f'{stage}_outputs.jsonl';prior=recover_records(path);seen={x['request_id']for x in prior};idx={t['request_id']:t for t in items};assert len(seen)==len(prior)
 for x in prior:assert x['request_id']in idx and x['input_sha256']==hs(idx[x['request_id']]['user']) and x['run_fingerprint']==fingerprint
 with path.open('a')as f,torch.inference_mode():
  for t in items:
   if t['request_id']in seen:continue
   text=render(t);inp=tok(text,return_tensors='pt',add_special_tokens=False,truncation=False).to('cuda');n=inp['input_ids'].shape[1];assert tok.decode(inp['input_ids'][0],skip_special_tokens=False,clean_up_tokenization_spaces=False)==text
   gc=GenerationConfig(do_sample=c['do_sample'],num_beams=c['num_beams'],max_new_tokens=budget(t),repetition_penalty=c['repetition_penalty'],eos_token_id=stop,pad_token_id=tok.pad_token_id,use_cache=True)
   key=tuple(t['display_ids'])
   if key not in grammars:grammars[key]=FixedScoreObject(tok,t['display_ids'],stops)
   callback=grammars[key].callback(n)
   tick=time.monotonic();ids=model.generate(**inp,generation_config=gc,prefix_allowed_tokens_fn=callback)[0,n:].tolist();torch.cuda.synchronize();eos=bool(ids and ids[-1]in stops);raw=tok.decode(ids,skip_special_tokens=True,clean_up_tokenization_spaces=False)
   x=dict(request_id=t['request_id'],base_request_id=t['base_request_id'],case_id=t['case_id'],version=t['version'],protocol=t['protocol'],raw_output=raw,generated_token_ids=ids,input_sha256=hs(t['user']),rendered_input_sha256=hs(text),body_sha256=t['body_sha256'],medical_segments_sha256=t['medical_segments_sha256'],input_tokens=n,max_new_tokens=budget(t),eos=eos,token_cap_reached=len(ids)>=budget(t),truncated=not eos and len(ids)>=budget(t),seconds=time.monotonic()-tick,job_id=os.environ['SLURM_JOB_ID'],run_fingerprint=fingerprint,**parse(raw,t,eos));f.write(json.dumps(x,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno());seen.add(t['request_id']);print(a.model,stage,len(seen),'/',len(items),t['protocol'],'valid',x['valid'],'tokens',len(ids),'sec',round(x['seconds'],2),flush=True)
 assert seen==set(idx);subprocess.run([sys.executable,str(R/'evaluate_constrained.py'),'--model',a.model,'--stage',stage],check=True);v=json.loads((O/f'{stage}_validation.json').read_text());assert v['status']=='PASS';save(O/f'{stage}_complete.json',dict(status='PASS',requests=len(items),job_id=os.environ['SLURM_JOB_ID'],gpu=proto['gpu'],peak_allocated_GiB=torch.cuda.max_memory_allocated()/2**30,finished_unix=time.time(),evaluation_readback=True))
if a.stage=='pilot':run('smoke')
run(a.stage)
