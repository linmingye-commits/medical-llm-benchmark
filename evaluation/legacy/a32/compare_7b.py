"""Read the historical 7B results; align cases without rerunning either model."""
from pathlib import Path
import json,collections
from common import read_jsonl,sha,user_sha,save,parse_output,validate_protocol_inputs
R=Path(__file__).resolve().parent
def load(root):
    protocol=json.loads((root/'results/protocol.json').read_text());validate_protocol_inputs(root,protocol)
    tasks=read_jsonl(root/'tasks.jsonl');gold={x['request_id']:x for x in read_jsonl(root/'gold.jsonl')};outputs=read_jsonl(root/'results/outputs.jsonl');t={x['request_id']:x for x in tasks};o={x['request_id']:x for x in outputs}
    if len(o)!=len(outputs)or set(o)!=set(t)or set(o)!=set(gold):raise ValueError('Comparison IDs are missing/duplicated')
    pairs={}
    for q,x in o.items():
        if x['input_sha256']!=user_sha(t[q]['user']):raise ValueError(('comparison_input_hash',q))
        if x['run_fingerprint']!=protocol['run_fingerprint']:raise ValueError(('comparison_output_run',q))
        parsed=parse_output(x['raw_output'],t[q]['sentence_ids'],x['eos'],x['truncated'])
        if any(x[k]!=v for k,v in parsed.items()):raise ValueError(('comparison_reparse',q))
        if t[q]['version']in pairs.setdefault(t[q]['case_id'],{}):raise ValueError('Duplicate comparison version')
        pairs[t[q]['case_id']][t[q]['version']]=q
    if any(set(v)!= {'error','corrected'}for v in pairs.values()):raise ValueError('Incomplete comparison pair')
    rows={};cells=collections.Counter();e_correct=c_correct=invalid=truncated=missed=wrong=alarm=target_corrected=target_both=0
    for cid,p in pairs.items():
        e,c=o[p['error']],o[p['corrected']];target=gold[p['error']]['answer'];a=e['valid']and e['parsed']==target;b=c['valid']and c['parsed']=='NONE'
        e_correct+=a;c_correct+=b;cells['both_correct'if a and b else 'error_only'if a else 'corrected_only'if b else 'both_wrong']+=1
        missed+=e['valid']and e['parsed']=='NONE';wrong+=e['valid']and e['parsed']!='NONE'and not a;alarm+=c['valid']and c['parsed']!='NONE'
        invalid+=sum(not x['valid']for x in [e,c]);truncated+=sum(x['truncated']for x in [e,c])
        target_corrected+=c['valid']and c['parsed']==target;target_both+=a and c['valid']and c['parsed']==target
        rows[cid]=dict(error_correct=a,corrected_correct=b,paired_pass=a and b,error_output=e,corrected_output=c,error_task=t[p['error']],corrected_task=t[p['corrected']],target=target,error_type=gold[p['error']]['error_type'])
    n=len(rows);metrics=dict(n_pairs=n,n_requests=2*n,error_localization_count=e_correct,error_localization_accuracy=e_correct/n,corrected_release_count=c_correct,corrected_release_rate=c_correct/n,paired_pass_count=cells['both_correct'],paired_pass_rate=cells['both_correct']/n,item_correct_count=e_correct+c_correct,item_accuracy=(e_correct+c_correct)/(2*n),paired_four_cells={k:cells[k]for k in ['both_correct','error_only','corrected_only','both_wrong']},error_missed_count=missed,wrong_localization_count=wrong,corrected_false_alarm_count=alarm,invalid_count=invalid,truncated_count=truncated,corrected_selects_original_target_count=target_corrected,corrected_selects_original_target_denominator=n,both_versions_select_target_count=target_both,both_versions_select_target_denominator=n)
    saved=json.loads((root/'results/summary.json').read_text())
    for k,v in metrics.items():
        if k in saved and saved[k]!=v:raise ValueError(('saved_metric_mismatch',k,saved[k],v))
    metrics['by_error_type']=saved['by_error_type']
    for typ,m in metrics['by_error_type'].items():
        sub=[x for x in rows.values()if x['error_type']==typ]
        m['corrected_selects_original_target_count']=sum(x['corrected_output']['valid']and x['corrected_output']['parsed']==x['target']for x in sub)
        m['corrected_selects_original_target_denominator']=len(sub)
        m['both_versions_select_target_count']=sum(x['error_correct']and x['corrected_output']['valid']and x['corrected_output']['parsed']==x['target']for x in sub)
        m['both_versions_select_target_denominator']=len(sub)
    return protocol,rows,metrics
def main():
    base=R/'baseline_7b';p7,r7,m7=load(base);p32,r32,m32=load(R)
    if [m7[k]for k in ['error_localization_count','corrected_release_count','paired_pass_count','item_correct_count']]!=[101,92,17,193]:raise ValueError('Wrong historical 7B baseline')
    if set(r7)!=set(r32)or len(r7)!=256:raise ValueError('Comparison must align the frozen 256 cases')
    for n in ['tasks.jsonl','gold.jsonl','number_mapping.jsonl','data_audit.json','smoke.jsonl']:
        if sha(base/n)!=sha(R/n):raise ValueError(('baseline_frozen_file_differs',n))
    transitions=collections.Counter();case_rows=[]
    for cid,x in r32.items():
        a=r7[cid]['paired_pass'];b=x['paired_pass'];label='newly_passing_32b'if b and not a else 'lost_passing_32b'if a and not b else 'both_passing'if a and b else 'neither_passing';transitions[label]+=1
        case_rows.append(dict(case_id=cid,transition=label,error_type=x['error_type'],seven_b_paired_pass=a,thirty_two_b_paired_pass=b))
    labels=['newly_passing_32b','lost_passing_32b','both_passing','neither_passing'];assert sum(transitions.values())==256
    output=dict(n_pairs=256,seven_b=m7,thirty_two_b=m32,paired_pass_transitions={k:transitions[k]for k in labels},template_7b_sha256=p7['chat_template_sha256'],template_32b_sha256=p32['chat_template_sha256'],chat_templates_identical=p7['chat_template_sha256']==p32['chat_template_sha256'],frozen_inputs_identical=True,target_definition='The mapped original error target in frozen gold.jsonl; target-count denominators are 256 cases separately for each statistic.',baseline_inference_reused=True)
    save(R/'results/comparison_7b_32b.json',output);(R/'results/comparison_cases.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in case_rows))
    selected=[];seen=set();types=set()
    # Prioritize actual gains/losses in double pass, then version-level changes if needed.
    candidates=[x for x in case_rows if x['transition']in labels[:2]]
    candidates+=[{**x,'transition':'version_level_change'}for x in case_rows if x['case_id']not in {z['case_id']for z in candidates}and(r7[x['case_id']]['error_correct'],r7[x['case_id']]['corrected_correct'])!=(r32[x['case_id']]['error_correct'],r32[x['case_id']]['corrected_correct'])]
    while candidates and len(selected)<5:
        i=max(range(len(candidates)),key=lambda i:(candidates[i]['transition']not in seen,candidates[i]['error_type']not in types,-i));item=candidates.pop(i);cid=item['case_id'];seen.add(item['transition']);types.add(item['error_type']);a,b=r7[cid],r32[cid]
        selected.append(dict(**item,error_case=b['error_task']['user'],corrected_case=b['corrected_task']['user'],error_standard_answer=b['target'],corrected_standard_answer='NONE',seven_b_error_raw=a['error_output']['raw_output'],seven_b_corrected_raw=a['corrected_output']['raw_output'],thirty_two_b_error_raw=b['error_output']['raw_output'],thirty_two_b_corrected_raw=b['corrected_output']['raw_output']))
    save(R/'results/comparison_examples.json',selected)
    rows=['# 7B / 32B：实验A冻结256对对照','','| 指标 | 7B | 32B |','|---|---:|---:|']
    for label,k,den in [('定位正确','error_localization_count',256),('修正版放行','corrected_release_count',256),('双通过','paired_pass_count',256),('逐题正确','item_correct_count',512)]:rows.append(f'| {label} | {m7[k]}/{den} ({m7[k]/den:.2%}) | {m32[k]}/{den} ({m32[k]/den:.2%}) |')
    for label,k in [('四格：均对/仅错版对/仅修正版对/均错','paired_four_cells'),('漏检','error_missed_count'),('错定位','wrong_localization_count'),('修正版误报','corrected_false_alarm_count'),('无效','invalid_count'),('截断','truncated_count'),('修正版仍选目标句（分母256）','corrected_selects_original_target_count'),('两版均选目标句（分母256）','both_versions_select_target_count')]:rows.append(f'| {label} | {m7[k]} | {m32[k]} |')
    rows+=['',f'双通过转移：{dict(output["paired_pass_transitions"])}。',f'模板哈希一致：{output["chat_templates_identical"]}。固定max_new_tokens=16；格式错误及截断按原规则计无效，未通过重跑替换。','']
    rows+=['','## 五类错误对照','','| 类别（病例数） | 定位正确 7B / 32B | 放行 7B / 32B | 双通过 7B / 32B | 逐题正确 7B / 32B |','|---|---|---|---|---|']
    for typ,a in m7['by_error_type'].items():
        b=m32['by_error_type'][typ];n=a['n_pairs'];assert n==b['n_pairs']
        rows.append(f"| {typ} ({n}) | {a['error_localization_count']}/{n} / {b['error_localization_count']}/{n} | {a['corrected_release_count']}/{n} / {b['corrected_release_count']}/{n} | {a['paired_pass_count']}/{n} / {b['paired_pass_count']}/{n} | {a['item_correct_count']}/{2*n} / {b['item_correct_count']}/{2*n} |")
    rows+=['']
    for x in selected:
        rows += [f'## {x["case_id"]} / {x["transition"]} / {x["error_type"]}',f'标准答案：错误版={x["error_standard_answer"]}；修正版=NONE',f'7B 原始回答：error={x["seven_b_error_raw"]!r}；corrected={x["seven_b_corrected_raw"]!r}',f'32B 原始回答：error={x["thirty_two_b_error_raw"]!r}；corrected={x["thirty_two_b_corrected_raw"]!r}','','### 错误版题面',x['error_case'],'','### 作者修正版题面',x['corrected_case'],'']
    (R/'results/comparison_7b_32b.md').write_text('\n'.join(rows)+'\n');print(json.dumps(output,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
