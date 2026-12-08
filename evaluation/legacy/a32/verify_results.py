"""Independent raw-output recount; no model inference and no use of score.stats()."""
from pathlib import Path
import json,collections,hashlib
from common import read_jsonl,save,sha
R=Path(__file__).resolve().parent
def main():
    tasks=read_jsonl(R/'tasks.jsonl');gold=read_jsonl(R/'gold.jsonl');outputs=read_jsonl(R/'results/outputs.jsonl');T={x['request_id']:x for x in tasks};G={x['request_id']:x for x in gold};O={x['request_id']:x for x in outputs}
    assert len(T)==len(tasks)==len(G)==len(gold)==len(O)==len(outputs)
    assert set(T)==set(G)==set(O)
    protocol=json.loads((R/'results/protocol.json').read_text());summary=json.loads((R/'results/summary.json').read_text());pairs=collections.defaultdict(dict);invalid=truncated=correct=missed=wrong=alarm=0
    current_manifest=json.loads((R/'data_audit.json').read_text())['sha256'];run_manifest=protocol['data']['sha256']
    if set(current_manifest)!=set(run_manifest):raise ValueError('Independent audit: runtime manifest keys differ')
    for n,recorded_hash in run_manifest.items():
        if current_manifest[n]!=recorded_hash or sha(R/n)!=recorded_hash:raise ValueError(('independent_runtime_input_or_answer_mismatch',n))
    for q,x in O.items():
        t=T[q];assert x['input_sha256']==hashlib.sha256(t['user'].encode()).hexdigest();assert x['run_fingerprint']==protocol['run_fingerprint']
        s=x['raw_output'].strip();valid=bool(x['eos']and not x['truncated']and(s=='NONE'or s in [str(i)for i in t['sentence_ids']]))
        assert valid==x['valid'];ok=valid and s==G[q]['answer'];pairs[t['case_id']][t['version']]=ok;invalid+=not valid;truncated+=x['truncated'];correct+=ok
        if t['version']=='error':missed+=valid and s=='NONE';wrong+=valid and s!='NONE'and not ok
        else:alarm+=valid and s!='NONE'
    cells=collections.Counter()
    for cid,p in pairs.items():
        assert set(p)=={'error','corrected'};a,b=p['error'],p['corrected'];cells['both_correct'if a and b else 'error_only'if a else 'corrected_only'if b else 'both_wrong']+=1
    assert dict(cells)=={k:v for k,v in summary['paired_four_cells'].items()if v}
    for k,v in dict(invalid_count=invalid,truncated_count=truncated,item_correct_count=correct,error_missed_count=missed,wrong_localization_count=wrong,corrected_false_alarm_count=alarm,n_requests=len(tasks),n_pairs=len(pairs)).items():assert summary[k]==v,(k,summary[k],v)
    for n,h in protocol['script_sha256'].items():assert sha(R/n)==h,('script_changed_after_run',n)
    target_corrected=sum(O[cid+'__corrected']['valid']and O[cid+'__corrected']['parsed']==G[cid+'__error']['answer']for cid in pairs)
    target_both=sum(O[cid+'__error']['valid']and O[cid+'__corrected']['valid']and O[cid+'__error']['parsed']==G[cid+'__error']['answer']and O[cid+'__corrected']['parsed']==G[cid+'__error']['answer']for cid in pairs)
    assert summary['corrected_selects_original_target_count']==target_corrected and summary['both_versions_select_target_count']==target_both
    report=dict(status='PASS',requests=len(tasks),pairs=len(pairs),independent_four_cells=dict(cells),invalid_count=invalid,truncated_count=truncated,all_input_hashes_match=True,runtime_input_and_answer_hashes_match=True,all_execution_script_hashes_match=True,outputs_job_ids=sorted({x['job_id']for x in outputs}),all_counts_recomputed=True,corrected_selects_original_target_count=target_corrected,both_versions_select_target_count=target_both)
    save(R/'results/independent_recount.json',report);print(json.dumps(report,indent=2))
if __name__=='__main__':main()
