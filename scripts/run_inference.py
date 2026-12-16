"""Materialize archived run logic into a new ignored run directory.

No model is loaded unless --execute is explicit. Full GPU execution of these
path/phase adapters has not been tested in the publication-preparation task.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys
R=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')

def main():
 p=argparse.ArgumentParser();p.add_argument('--experiment',choices=['a','b1_fix'],required=True)
 p.add_argument('--model',choices=['7b','32b'],required=True);p.add_argument('--data-dir',type=Path,required=True)
 p.add_argument('--model-path',type=Path,required=True);p.add_argument('--run-dir',type=Path,required=True)
 p.add_argument('--execute',action='store_true');a=p.parse_args()
 if a.run_dir.exists():raise FileExistsError('Use a fresh directory; historical results are never overwritten')
 if a.execute and not os.environ.get('SLURM_JOB_ID'):raise RuntimeError('Run GPU inference through Slurm')
 if a.execute and not a.model_path.is_dir():raise FileNotFoundError(a.model_path)
 # Verify against versioned references before trusting a local manifest.
 expected=json.loads((R/'data/frozen_checksums.json').read_text())['sha256']
 if a.experiment=='a':
  original=json.loads((a.data_dir/'data_audit.json').read_text())['sha256']
  if original!=expected:raise ValueError('A input manifest differs from frozen reference')
 else:
  for name in ['gold.jsonl','smoke_gold.jsonl','case_ids.txt','number_mapping.jsonl']:
   if sha(a.data_dir/name)!=expected[name]:raise ValueError('Frozen checksum mismatch: '+name)
  ref=json.loads((R/'data/b1_frozen_reference.json').read_text())
  if sha(a.data_dir/'tasks.jsonl')!=ref['tasks_sha256']:raise ValueError('Frozen B1 tasks differ')
  if sha(R/'evaluation/legacy/b1_fix/json_constraint.py')!=ref['grammar_sha256']:
   raise ValueError('B1 grammar differs from frozen reference')
 a.run_dir.mkdir(parents=True)
 changes=[]
 if a.experiment=='a':
  source=R/'evaluation/legacy'/('a7' if a.model=='7b' else 'a32')
  for f in source.glob('*.py'):shutil.copyfile(f,a.run_dir/f.name)
  manifest=json.loads((a.data_dir/'data_audit.json').read_text())
  for n,h in manifest['sha256'].items():
   if sha(a.data_dir/n)!=h:raise ValueError('Input hash mismatch:'+n)
   shutil.copyfile(a.data_dir/n,a.run_dir/n)
  shutil.copyfile(a.data_dir/'data_audit.json',a.run_dir/'data_audit.json')
  cfg=json.loads((R/f'configs/a_{a.model}.json').read_text());cfg['model_path']=str(a.model_path.resolve())
  save(a.run_dir/'run_config.json',cfg)
  runner=a.run_dir/'runner.py';s=runner.read_text();s=s.replace(", 'job.sbatch'",'').replace(",'job.sbatch'",'')
  runner.write_text(s);changes.append('Removed absent Slurm-entry filename from script fingerprint only')
  if a.model=='32b':
   # The archived runner uses only this field for template compatibility.
   b=a.run_dir/'baseline_7b/results';b.mkdir(parents=True)
   save(b/'protocol.json',dict(chat_template_sha256='cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f',kind='template_reference_only_not_a_model_result'))
   changes.append('Baseline path contains the historical official-template hash only, no fabricated baseline predictions')
  commands=[[sys.executable,'runner.py'],[sys.executable,'score.py'],[sys.executable,'verify_results.py']]
 else:
  source=R/'evaluation/legacy/b1_fix'
  for f in source.glob('*.py'):shutil.copyfile(f,a.run_dir/f.name)
  names=['tasks.jsonl','gold.jsonl','smoke_gold.jsonl','number_mapping.jsonl','case_ids.txt','constrained_smoke_tasks.jsonl']
  for n in names:shutil.copyfile(a.data_dir/n,a.run_dir/n)
  ref=json.loads((R/'data/b1_frozen_reference.json').read_text())
  if sha(a.run_dir/'tasks.jsonl')!=ref['tasks_sha256']:raise ValueError('B1 tasks differ from frozen formal protocol')
  save(a.run_dir/'protocol_frozen.json',ref)
  save(a.run_dir/'constraint_checks.json',dict(constraint_sha256=sha(a.run_dir/'json_constraint.py'),scope='Historical grammar identity; new tokenizer smoke is still required'))
  shutil.copyfile(R/'configs/historical_b1_analysis_plan.json',a.run_dir/'analysis_plan.json')
  save(a.run_dir/'input_manifest.json',{n:sha(a.run_dir/n) for n in names})
  cfg=json.loads((R/f'configs/b1_fix_{a.model}.json').read_text());cfg['model_path']=str(a.model_path.resolve())
  save(a.run_dir/f'config_{a.model}_constrained.json',cfg)
  runner=a.run_dir/'runner_constrained.py';s=runner.read_text()
  begin=s.index("if a.stage=='pilot':\n");end=s.index("c=json.loads",begin)
  s=s[:begin]+s[end:]
  s=s.replace("choices=['pilot','formal']","choices=['smoke','formal']")
  s=s.replace("O=R/('results_constrained_pilot'if a.stage=='pilot'else 'results')/a.model","O=R/'results'/a.model")
  s=s.replace("if a.stage=='pilot':run('smoke')\n",'')
  runner.write_text(s)
  evaluator=a.run_dir/'evaluate_constrained.py';s=evaluator.read_text().replace("O=R/('results_constrained_pilot'if a.stage in ['smoke','pilot']else 'results')/a.model","O=R/'results'/a.model");evaluator.write_text(s)
  changes+=['Expose training smoke stage directly; remove obsolete free-pilot prerequisites',
            'Use results/model consistently in fresh run; preserve parser, grammar, scores and medical prompts',
            'Construct manifest from reconstructed formal inputs, not unavailable failed-pilot files']
  commands=[[sys.executable,'runner_constrained.py','--model',a.model,'--stage',stage] for stage in ['smoke','formal']]
 save(a.run_dir/'release_adaptations.json',dict(experiment=a.experiment,changes=changes,commands=commands,GPU_execution_requested=a.execute))
 if not a.execute:
  print('Materialized only; no GPU/model call. Add --execute in a fresh Slurm run to infer.');return
 for command in commands:
  subprocess.run(command,cwd=a.run_dir,check=True)
  if a.experiment=='b1_fix' and command[-1]=='smoke':
   check=json.loads((a.run_dir/'results'/a.model/'smoke_validation.json').read_text())
   if check['invalid']:raise RuntimeError('Preserve failed smoke; formal inference not started')
 print('Inference completed in',a.run_dir)
if __name__=='__main__':main()
