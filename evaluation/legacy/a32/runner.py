from pathlib import Path
import os,sys,json,time,platform,fcntl,subprocess
from common import sha,user_sha,save,read_jsonl,parse_output,validate_inputs
from config_helpers import settings_from_config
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
    config=json.loads((R/'run_config.json').read_text());actual=settings_from_config(config);audit,tasks,gold,pairs=validate_inputs(R)
    from transformers import AutoTokenizer,AutoModelForCausalLM,GenerationConfig
    import torch,transformers
    if torch.__version__!=config['torch']or transformers.__version__!=config['transformers']:raise RuntimeError(('unexpected_environment',torch.__version__,transformers.__version__))
    if not torch.cuda.is_available():raise RuntimeError('GPU unavailable; submit through Slurm')
    torch.set_num_threads(int(config.get('cpu_threads',4)));torch.manual_seed(actual['seed']);torch.cuda.manual_seed_all(actual['seed']);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
    dtype={'bfloat16':torch.bfloat16,'float16':torch.float16,'float32':torch.float32}[actual['dtype']]
    model_path=Path(config['model_path']);tok=AutoTokenizer.from_pretrained(model_path,local_files_only=True)
    receipt=json.loads((model_path/'integrity_receipt.json').read_text())
    if receipt['status']!='PASS'or receipt['revision']!=config['revision']:raise ValueError('Model revision is not the verified local download')
    if torch.cuda.get_device_properties(0).total_memory<70*2**30:raise RuntimeError('This 32B BF16 run requires an 80GB-class GPU')
    model=AutoModelForCausalLM.from_pretrained(model_path,local_files_only=True,torch_dtype=dtype,attn_implementation=actual['attention']).to('cuda').eval().requires_grad_(False)
    if str(next(model.parameters()).dtype).removeprefix('torch.')!=actual['dtype']:raise RuntimeError('Loaded precision differs from config')
    if model.config._attn_implementation!=actual['attention']:raise RuntimeError('Loaded attention differs from config')
    gc=GenerationConfig(do_sample=actual['do_sample'],num_beams=actual['num_beams'],max_new_tokens=actual['max_new_tokens'],repetition_penalty=actual['repetition_penalty'],eos_token_id=model.generation_config.eos_token_id,pad_token_id=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id,use_cache=True)
    stops=gc.eos_token_id if isinstance(gc.eos_token_id,list)else [gc.eos_token_id]
    smoke=read_jsonl(R/'smoke.jsonl')
    def render(t):return tok.apply_chat_template([{'role':'user','content':t['user']}],tokenize=False,add_generation_prompt=True)
    lengths=[len(tok(render(t),add_special_tokens=False)['input_ids'])for t in tasks+smoke]
    if max(lengths)+actual['max_new_tokens']>model.config.max_position_embeddings:raise ValueError('Input exceeds context; truncation forbidden')
    fingerprints={n:sha(R/n)for n in ['runner.py','common.py','config_helpers.py','score.py','verify_results.py','prepare.py','run_config.json','job.sbatch','compare_7b.py']}
    baseline_protocol=json.loads((R/'baseline_7b/results/protocol.json').read_text())
    template_matches=user_sha(tok.chat_template)==baseline_protocol['chat_template_sha256']
    protocol=dict(model=config['model'],revision=config['revision'],model_path=str(model_path),torch=torch.__version__,transformers=transformers.__version__,python=sys.version,hostname=platform.node(),gpu=torch.cuda.get_device_name(),gpu_total_bytes=torch.cuda.get_device_properties(0).total_memory,job_id=os.environ.get('SLURM_JOB_ID'),dtype=actual['dtype'],attention=actual['attention'],batch_size=actual['batch_size'],seed=actual['seed'],actual_settings=actual,config_sha256=sha(R/'run_config.json'),generation=gc.to_dict(),max_input_tokens=max(lengths),truncation=actual['truncation'],context_limit=model.config.max_position_embeddings,chat_template_sha256=user_sha(tok.chat_template),chat_template_matches_7b=template_matches,data=audit,script_sha256=fingerprints,start_unix=time.time(),training=False)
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
                text=render(t);inp=tok(text,return_tensors='pt',add_special_tokens=False,truncation=actual['truncation']).to('cuda');n=inp['input_ids'].shape[1]
                if tok.decode(inp['input_ids'][0],skip_special_tokens=False,clean_up_tokenization_spaces=False)!=text:raise ValueError('Input round trip failed')
                tick=time.monotonic();ids=model.generate(**inp,generation_config=gc)[0,n:].tolist();torch.cuda.synchronize();eos=any(i in stops for i in ids);raw=tok.decode(ids,skip_special_tokens=True,clean_up_tokenization_spaces=False)
                result=dict(request_id=t['request_id'],case_id=t['case_id'],version=t['version'],model=config['model'],revision=config['revision'],raw_output=raw,generated_token_ids=ids,input_tokens=n,input_sha256=user_sha(t['user']),rendered_input_sha256=user_sha(text),eos=eos,truncated=not eos,seconds=time.monotonic()-tick,job_id=os.environ.get('SLURM_JOB_ID'),hostname=platform.node(),gpu=protocol['gpu'],run_fingerprint=fingerprint,**parse_output(raw,t['sentence_ids'],eos,not eos))
                f.write(json.dumps(result,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno());seen.add(t['request_id'])
                print(path.name,len(seen),'/',len(items),flush=True)
        if seen!=set(index):raise ValueError('Missing/extra requests after inference')
    run(smoke,O/'smoke_outputs.jsonl');save(O/'smoke_complete.json',dict(status='PASS',requests=len(smoke),zero_parser_valid=True,NONE_means_no_error=True,accuracy_is_not_gate=True,only_generated_suffix_parsed=True))
    subprocess.run([sys.executable,str(R/'score.py'),'--smoke'],check=True,cwd=R)
    smoke_validation=json.loads((O/'smoke_scoring_validation.json').read_text());smoke_summary=json.loads((O/'smoke_summary.json').read_text())
    if smoke_validation['status']!='PASS'or smoke_summary['n_requests']!=len(smoke):raise RuntimeError('Actual smoke generation/scoring/read-back failed')
    save(O/'smoke_pipeline_acceptance.json',dict(status='PASS',generated_scored_and_read_back=True,requests=len(smoke),accuracy_is_not_gate=True,smoke_item_correct=smoke_summary['item_correct_count']))
    run(tasks,O/'outputs.jsonl');save(O/'completion.json',dict(status='PASS',requests=len(tasks),pairs=len(pairs),finished_unix=time.time(),peak_allocated_GiB=torch.cuda.max_memory_allocated()/2**30,peak_reserved_GiB=torch.cuda.max_memory_reserved()/2**30,run_fingerprint=fingerprint));print('COMPLETE',len(tasks),flush=True)
if __name__=='__main__':main()
