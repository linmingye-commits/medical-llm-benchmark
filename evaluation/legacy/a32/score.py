"""Strict, count-independent re-parsing, score computation and failure examples."""
from pathlib import Path
import json,collections,math,argparse
from common import sha,user_sha,save,read_jsonl,parse_output,validate_inputs,validate_protocol_inputs
R=Path(__file__).resolve().parent
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--smoke',action='store_true');args=parser.parse_args();prefix='smoke_'if args.smoke else ''
    audit,tasks,gold,pairs=validate_inputs(R);O=R/'results'
    protocol=json.loads((O/'protocol.json').read_text());validate_protocol_inputs(R,protocol)
    if args.smoke:
        tasks=read_jsonl(R/'smoke.jsonl');gold={x['request_id']:x for x in read_jsonl(R/'smoke_gold.jsonl')};pairs={}
        for t in tasks:
            p=pairs.setdefault(t['case_id'],{})
            if t['version']in p:raise ValueError('Duplicate smoke case/version')
            p[t['version']]=t['request_id']
        if any(set(p)!= {'error','corrected'}for p in pairs.values()):raise ValueError('Incomplete smoke pair')
    outputs=read_jsonl(O/(prefix+'outputs.jsonl'));completion=json.loads((O/(prefix+'complete.json'if args.smoke else 'completion.json')).read_text())
    byid={x['request_id']:x for x in outputs};tbyid={t['request_id']:t for t in tasks}
    if len(byid)!=len(outputs):raise ValueError('Duplicate output request_id')
    if set(byid)!=set(tbyid):raise ValueError(dict(error='Output/input IDs differ',missing=sorted(set(tbyid)-set(byid)),extra=sorted(set(byid)-set(tbyid))))
    if completion['status']!='PASS'or completion['requests']!=len(tasks):raise ValueError('Missing/inconsistent completion marker')
    stops=protocol['generation']['eos_token_id'];stops=stops if isinstance(stops,list)else [stops]
    scored=[]
    for x in outputs:
        q=x['request_id'];t=tbyid[q];g=gold[q]
        if x['input_sha256']!=user_sha(t['user']):raise ValueError(('output_input_hash_mismatch',q))
        if x['run_fingerprint']!=protocol['run_fingerprint']:raise ValueError(('fingerprint_mismatch',q))
        if x['case_id']!=t['case_id']or x['version']!=t['version']:raise ValueError(('output_metadata',q))
        ids=x['generated_token_ids'];eos=any(i in stops for i in ids)
        if not isinstance(ids,list)or len(ids)>protocol['generation']['max_new_tokens']:raise ValueError(('generated_tokens',q))
        if eos!=x['eos']or x['truncated']!=(not eos):raise ValueError(('eos_inconsistency',q))
        parsed=parse_output(x['raw_output'],t['sentence_ids'],eos,not eos)
        if any(parsed[k]!=x[k]for k in parsed):raise ValueError(('saved_parse_mismatch',q))
        scored.append(dict(**x,answer=g['answer'],error_type=g['error_type'],original_error_sentence_id=g['original_error_sentence_id'],new_error_sentence_id=g['new_error_sentence_id'],correct=parsed['valid']and parsed['parsed']==g['answer']))
    index={x['request_id']:x for x in scored};errors=[x for x in scored if x['version']=='error'];clean=[x for x in scored if x['version']=='corrected'];N=len(pairs)
    def stats(cids):
        ps=[(index[pairs[c]['error']],index[pairs[c]['corrected']])for c in cids];n=len(ps);flat=[x for p in ps for x in p];cells=collections.Counter()
        for a,b in ps:cells['both_correct'if a['correct']and b['correct']else 'error_only'if a['correct']else 'corrected_only'if b['correct']else 'both_wrong']+=1
        result=dict(n_pairs=n,n_requests=2*n,paired_four_cells={k:cells[k]for k in ['both_correct','error_only','corrected_only','both_wrong']},error_localization_count=sum(a['correct']for a,b in ps),corrected_release_count=sum(b['correct']for a,b in ps),paired_pass_count=cells['both_correct'],item_correct_count=sum(x['correct']for x in flat),error_missed_count=sum(a['valid']and a['parsed']=='NONE'for a,b in ps),wrong_localization_count=sum(a['valid']and a['parsed']!='NONE'and not a['correct']for a,b in ps),corrected_false_alarm_count=sum(b['valid']and b['parsed']!='NONE'for a,b in ps),invalid_count=sum(not x['valid']for x in flat),error_invalid_count=sum(not a['valid']for a,b in ps),corrected_invalid_count=sum(not b['valid']for a,b in ps),truncated_count=sum(x['truncated']for x in flat))
        for name,count,den in [('error_localization_accuracy','error_localization_count',n),('corrected_release_rate','corrected_release_count',n),('paired_pass_rate','paired_pass_count',n),('item_accuracy','item_correct_count',2*n)]:result[name]=result[count]/den
        assert sum(result['paired_four_cells'].values())==n
        assert result['error_localization_count']+result['error_missed_count']+result['wrong_localization_count']+result['error_invalid_count']==n
        assert result['corrected_release_count']+result['corrected_false_alarm_count']+result['corrected_invalid_count']==n
        result['corrected_selects_original_target_count']=sum(b['valid']and b['parsed']==a['answer']for a,b in ps)
        result['corrected_selects_original_target_denominator']=n
        result['both_versions_select_target_count']=sum(a['valid']and b['valid']and a['parsed']==a['answer']and b['parsed']==a['answer']for a,b in ps)
        result['both_versions_select_target_denominator']=n
        return result
    summary=dict(model=protocol['model'],revision=protocol['revision'],**stats(list(pairs)));summary['by_error_type']={k:stats([c for c in pairs if gold[pairs[c]['error']]['error_type']==k])for k in sorted({x['error_type']for x in gold.values()})};summary['invalid_reasons']=dict(collections.Counter(x['invalid_reason']for x in scored if not x['valid']));summary['input_manifest_sha256']=sha(R/'data_audit.json');summary['outputs_sha256']=sha(O/(prefix+'outputs.jsonl'));summary['zero_is_valid']=parse_output('0',[0],True,False)['valid']
    summary['outputs_sha256']=sha(O/(prefix+'outputs.jsonl'));summary['runtime_input_and_answer_hashes_match']=True
    (O/(prefix+'scored.jsonl')).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in scored));save(O/(prefix+'summary.json'),summary)
    validation=dict(status='PASS',requests=len(tasks),pairs=N,all_input_hashes_match=True,runtime_input_and_answer_hashes_match=True,no_duplicate_or_missing_ids=True,each_pair_has_two_versions=True,all_outputs_reparsed=True,zero_is_valid=True,score_script_sha256=sha(R/'score.py'))
    if args.smoke:
        save(O/'smoke_scoring_validation.json',validation);print(json.dumps(summary,ensure_ascii=False,indent=2));return
    # Choose patterns and categories deterministically; no prompt/model tuning uses these examples.
    candidates=[]
    for cid,p in pairs.items():
        e,c=index[p['error']],index[p['corrected']]
        if e['correct']and c['correct']:continue
        pattern='error_only'if e['correct']else 'corrected_only'if c['correct']else 'both_wrong'
        candidates.append((cid,pattern,e['error_type']))
    chosen=[];seen_patterns=set();seen_types=set()
    while candidates and len(chosen)<10:
        best=max(range(len(candidates)),key=lambda i:(candidates[i][1]not in seen_patterns,candidates[i][2]not in seen_types,-i));cid,pattern,typ=candidates.pop(best);seen_patterns.add(pattern);seen_types.add(typ);p=pairs[cid];e,c=index[p['error']],index[p['corrected']];g=gold[p['error']]
        chosen.append(dict(case_id=cid,error_type=typ,paired_pattern=pattern,error_version=tbyid[p['error']]['user'],corrected_version=tbyid[p['corrected']]['user'],error_standard_answer=g['answer'],corrected_standard_answer='NONE',old_error_sentence_id=g['original_error_sentence_id'],new_error_sentence_id=g['new_error_sentence_id'],original_error_sentence=g['original_error_sentence'],original_corrected_sentence=g['original_corrected_sentence'],error_raw_output=e['raw_output'],corrected_raw_output=c['raw_output'],error_valid=e['valid'],corrected_valid=c['valid']))
    save(O/'failure_examples.json',chosen);lines=[]
    for x in chosen:
        lines.extend([f"## {x['case_id']} | {x['error_type']} | {x['paired_pattern']}",f"标准答案：error={x['error_standard_answer']}；corrected=NONE",f"模型实际回答：error={x['error_raw_output']!r}；corrected={x['corrected_raw_output']!r}",'','### error 题面',x['error_version'],'','### corrected 题面',x['corrected_version'],''])
    (O/'failure_examples.md').write_text('\n'.join(lines)+'\n');save(O/'scoring_validation.json',validation);print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
