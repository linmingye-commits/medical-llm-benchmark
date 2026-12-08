from pathlib import Path
import os,sys,json,time,platform,fcntl
from common import sha,user_sha,save,read_jsonl,parse_output,validate_inputs
R=Path(__file__).resolve().parent
def recover_records(path):
    if not path.exists():return []
    data=path.read_bytes();lines=data.splitlines(keepends=True);records=[];offset=0
    for i,line in enumerate(lines):
        try:records.append(json.loads(line))
        except (json.JSONDecodeError,UnicodeDecodeError):
            if i!=len(lines)-1:raise ValueError(f'Corrupt non-final JSONL record in {path}')
            quarantine=path.with_name(path.name+'.interrupted_tail_'+str(time.time_ns())+'.bin');quarantine.write_bytes(line)
            with path.open('r+b')as f:f.truncate(offset)
            break
        offset+=len(line)
    if records and path.stat().st_size and not path.read_bytes().endswith(b'\n'):
        with path.open('ab')as f:f.write(b'\n');f.flush();os.fsync(f.fileno())
    return records
def main():
    O=R/'results';O.mkdir(exist_ok=True);lock=(O/'runner.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    config=json.loads((R/'run_config.json').read_text());audit,tasks,gold,pairs=validate_inputs(R)
    from transformers import AutoTokenizer,AutoModelForCausalLM,GenerationConfig
    import torch,transformers
    if torch.__version__!=config['torch']or transformers.__version__!=config['transformers']:raise RuntimeError(('unexpected_environment',torch.__version__,transformers.__version__))
    if not torch.cuda.is_available():raise RuntimeError('GPU unavailable; submit through Slurm')
    torch.set_num_threads(4);torch.manual_seed(20261128);torch.cuda.manual_seed_all(20261128);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    model_path=Path(config['model_path']);tok=AutoTokenizer.from_pretrained(model_path,local_files_only=True)
    model=AutoModelForCausalLM.from_pretrained(model_path,local_files_only=True,torch_dtype=torch.bfloat16,attn_implementation='sdpa').to('cuda').eval().requires_grad_(False)
    gc=GenerationConfig(do_sample=False,num_beams=1,max_new_tokens=16,repetition_penalty=1.0,eos_token_id=model.generation_config.eos_token_id,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,use_cache=True)
    stops=gc.eos_token_id if isinstance(gc.eos_token_id,list)else [gc.eos_token_id]
    smoke=read_jsonl(R/'smoke.jsonl')
    def render(t):return tok.apply_chat_template([{'role':'user','content':t['user']}],tokenize=False,add_generation_prompt=True)
    lengths=[len(tok(render(t),add_special_tokens=False)['input_ids'])for t in tasks+smoke]
    if max(lengths)+16>model.config.max_position_embeddings:raise ValueError('Input exceeds context; truncation forbidden')
    fingerprints={n:sha(R/n)for n in ['runner.py','common.py','score.py','prepare.py','run_config.json','job.sbatch']}
    protocol=dict(model=config['model'],revision=config['revision'],model_path=str(model_path),torch=torch.__version__,transformers=transformers.__version__,python=sys.version,hostname=platform.node(),gpu=torch.cuda.get_device_name(),gpu_total_bytes=torch.cuda.get_device_properties(0).total_memory,job_id=os.environ.get('SLURM_JOB_ID'),dtype='bfloat16',attention='sdpa',batch_size=1,seed=20261128,generation=gc.to_dict(),max_input_tokens=max(lengths),truncation=False,context_limit=model.config.max_position_embeddings,chat_template_sha256=user_sha(tok.chat_template),data=audit,script_sha256=fingerprints,start_unix=time.time(),training=False)
    fingerprint=user_sha(json.dumps(dict(model=config['model'],revision=config['revision'],data=audit['sha256'],scripts=fingerprints,generation=gc.to_dict(),template=user_sha(tok.chat_template)),sort_keys=True));protocol['run_fingerprint']=fingerprint
    if(O/'protocol.json').exists():
        prior=json.loads((O/'protocol.json').read_text())
        if prior['run_fingerprint']!=fingerprint:raise ValueError('Resume configuration/code/data mismatch; do not mix runs')
    else:save(O/'protocol.json',protocol)
    save(O/('attempt_'+str(os.environ.get('SLURM_JOB_ID','local'))+'.json'),protocol)
    (O/'chat_template.jinja').write_text(tok.chat_template)
    assert parse_output('0',[0],True,False)['valid']
    assert parse_output('NONE',[0],True,False)['valid']
    assert not parse_output('0 explanation',[0],True,False)['valid']
    def run(items,path):
        prior=recover_records(path);seen={x['request_id']for x in prior};index={x['request_id']:x for x in items}
        if len(seen)!=len(prior):raise ValueError('Duplicate saved request_id')
        for x in prior:
            if x['request_id']not in index or x['input_sha256']!=user_sha(index[x['request_id']]['user'])or x['run_fingerprint']!=fingerprint:raise ValueError('Saved output does not match current request/run')
        with path.open('a',encoding='utf-8')as f,torch.inference_mode():
            for t in items:
                if t['request_id']in seen:continue
                text=render(t);inp=tok(text,return_tensors='pt',add_special_tokens=False,truncation=False).to('cuda');n=inp['input_ids'].shape[1]
                if tok.decode(inp['input_ids'][0],skip_special_tokens=False,clean_up_tokenization_spaces=False)!=text:raise ValueError('Input round trip failed')
                tick=time.monotonic();ids=model.generate(**inp,generation_config=gc)[0,n:].tolist();torch.cuda.synchronize();eos=any(i in stops for i in ids);raw=tok.decode(ids,skip_special_tokens=True,clean_up_tokenization_spaces=False)
                result=dict(request_id=t['request_id'],case_id=t['case_id'],version=t['version'],model=config['model'],revision=config['revision'],raw_output=raw,generated_token_ids=ids,input_tokens=n,input_sha256=user_sha(t['user']),rendered_input_sha256=user_sha(text),eos=eos,truncated=not eos,seconds=time.monotonic()-tick,job_id=os.environ.get('SLURM_JOB_ID'),hostname=platform.node(),gpu=protocol['gpu'],run_fingerprint=fingerprint,**parse_output(raw,t['sentence_ids'],eos,not eos))
                f.write(json.dumps(result,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno());seen.add(t['request_id'])
                print(path.name,len(seen),'/',len(items),flush=True)
        if seen!=set(index):raise ValueError('Missing/extra requests after inference')
    run(smoke,O/'smoke_outputs.jsonl');save(O/'smoke_complete.json',dict(status='PASS',requests=len(smoke),zero_parser_valid=True,NONE_means_no_error=True,accuracy_is_not_gate=True,only_generated_suffix_parsed=True))
    run(tasks,O/'outputs.jsonl');save(O/'completion.json',dict(status='PASS',requests=len(tasks),pairs=len(pairs),finished_unix=time.time(),peak_allocated_GiB=torch.cuda.max_memory_allocated()/2**30,peak_reserved_GiB=torch.cuda.max_memory_reserved()/2**30,run_fingerprint=fingerprint));print('COMPLETE',len(tasks),flush=True)
if __name__=='__main__':main()
