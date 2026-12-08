"""Read-only historical A analysis. All writes go to a fresh output directory."""
from pathlib import Path
import argparse
import collections
import json
import re
from common import (PARSER_VERSION, index_unique, load_json, parse_a_firstline, parse_a_strict,
                    read_jsonl, save_json, sha, text_sha, validate_pairs, write_jsonl)
from stats import bootstrap, target_behavior


def flags_for(root, tasks, gold):
    maps = index_unique(read_jsonl(root/'number_mapping.jsonl'), 'case_id')
    unresolved = read_jsonl(root/'unresolved_fragments.jsonl')
    bycase = collections.defaultdict(list)
    for r in unresolved:
        bycase[r['case_id']].append(r)
    out = {}
    for q, row in tasks.items():
        if row['version'] != 'error':
            continue
        cid = row['case_id']; m = maps[cid]; g = gold[q]
        t = g['new_error_sentence_id']
        # Candidate encoding flags, not automatic diagnoses or data repair.
        c = tasks[cid+'__corrected']
        blob = row['user']+'\n'+c['user']
        markers = {s: blob.count(s) for s in ['\ufffd', 'â€', 'Ã', 'Â', 'âˆ'] if s in blob}
        controls = sum(0x80 <= ord(s) <= 0x9f for s in blob)
        target_blob = g['original_error_sentence']+'\n'+g['original_corrected_sentence']
        out[cid] = dict(
            residual_fragment=bool(bycase[cid]),
            residual_fragment_records=len(bycase[cid]),
            residual_fragment_in_target=any(t == x.get('new_id') for x in bycase[cid]),
            mojibake_candidate=bool(markers or controls),
            mojibake_markers=markers, c1_control_count=controls,
            target_mojibake_candidate=any(s in target_blob for s in ['\ufffd','â€','Ã','Â','âˆ']) or
                                      any(0x80 <= ord(s) <= 0x9f for s in target_blob),
            any_merge=m['new_sentence_count'] < m['original_sentence_count'],
            target_merged=len(m['groups'][t]['old_ids']) > 1,
            target_old_ids=m['groups'][t]['old_ids'],
            sentence_count=m['new_sentence_count'])
    return out


def score_counts(rows, ids):
    picked = [r for r in rows if r['case_id'] in ids]
    pairs = {}
    for r in picked:
        pairs.setdefault(r['case_id'], {})[r['version']] = r
    errors = [p['error'] for p in pairs.values()]
    corrected = [p['corrected'] for p in pairs.values()]
    n = len(pairs)
    cells = collections.Counter()
    for p in pairs.values():
        e,c = p['error']['correct'],p['corrected']['correct']
        cells['both_correct' if e and c else 'error_only' if e else 'corrected_only' if c else 'both_wrong'] += 1
    return dict(n_pairs=n, n_requests=2*n,
                error_localization_count=sum(r['correct'] for r in errors),
                corrected_release_count=sum(r['correct'] for r in corrected),
                paired_pass_count=cells['both_correct'],
                item_correct_count=sum(r['correct'] for r in picked),
                invalid_count=sum(not r['valid'] for r in picked),
                error_invalid_count=sum(not r['valid'] for r in errors),
                corrected_invalid_count=sum(not r['valid'] for r in corrected),
                paired_four_cells={k:cells[k] for k in ['both_correct','error_only','corrected_only','both_wrong']})


def run_model(root, out, model, draws):
    audit = load_json(root/'data_audit.json')
    protocol = load_json(root/'results/protocol.json')
    for name,h in protocol['data']['sha256'].items():
        if audit['sha256'][name] != h or sha(root/name) != h:
            raise ValueError('runtime_input_or_answer_mismatch:'+name)
    tasks,gold,pairs = validate_pairs(read_jsonl(root/'tasks.jsonl'),read_jsonl(root/'gold.jsonl'))
    outputs = index_unique(read_jsonl(root/'results/outputs.jsonl'))
    if set(outputs) != set(tasks):
        raise ValueError('historical_output_set_mismatch')
    flags = flags_for(root,tasks,gold)
    save_json(out/f'{model}_data_quality_flags.json',flags)
    stops=protocol['generation']['eos_token_id']
    stops=stops if isinstance(stops,list) else [stops]
    modes={'strict_ascii_v2':[], 'firstline_lf_crlf_v2':[]}
    for q,r in outputs.items():
        t=tasks[q]; g=gold[q]
        if r['input_sha256'] != text_sha(t['user']) or r['run_fingerprint'] != protocol['run_fingerprint']:
            raise ValueError('historical_record_mismatch:'+q)
        eos=any(x in stops for x in r['generated_token_ids'])
        if eos != r['eos'] or r['truncated'] != (not eos):
            raise ValueError('historical_eos_mismatch:'+q)
        for mode,parsed in [
            ('strict_ascii_v2',parse_a_strict(r['raw_output'],t['sentence_ids'],eos,r['truncated'])),
            ('firstline_lf_crlf_v2',parse_a_firstline(r['raw_output'],t['sentence_ids'],eos))]:
            value,reason=parsed
            modes[mode].append(dict(request_id=q,case_id=t['case_id'],version=t['version'],
                                    answer=g['answer'],target=str(g['new_error_sentence_id']),
                                    raw_output=r['raw_output'],parsed=value,valid=value is not None,
                                    invalid_reason=reason,correct=value is not None and value==g['answer']))
    summaries={}
    for mode,rows in modes.items():
        write_jsonl(out/f'{model}_{mode}_scored.jsonl',rows)
        index=index_unique(rows)
        observations=[]; validity_grid=collections.Counter()
        for cid,p in pairs.items():
            e,c=index[p['error']],index[p['corrected']]
            state=lambda r: 'invalid' if not r['valid'] else 'target' if r['parsed']==r['target'] else 'other'
            validity_grid[state(e)+'__'+state(c)]+=1
            observations.append((e['parsed']==e['target'],c['parsed']==c['target']) if e['valid'] and c['valid'] else None)
        behavior=target_behavior(observations)
        behavior['ci95']=bootstrap(observations,target_behavior,
            ['error_target_selection_rate','corrected_target_selection_rate',
             'target_selection_lr_positive','target_content_response_difference'],draws=draws)
        behavior['selection_validity_3x3']={a+'__'+b:validity_grid[a+'__'+b]
                                         for a in ['target','other','invalid']
                                         for b in ['target','other','invalid']}
        strata={}
        for f in ['residual_fragment','mojibake_candidate','target_mojibake_candidate','any_merge','target_merged']:
            for value in [False,True]:
                subset={cid for cid in pairs if flags[cid][f]==value}
                strata[f+'='+str(value)]=score_counts(rows,subset)
        summaries[mode]=dict(accuracy_counts=score_counts(rows,set(pairs)),
                              target_selection_behavior_complete_valid_pairs=behavior,
                              sensitivity_subgroups=strata,
                              invalid_reasons=dict(collections.Counter(r['invalid_reason'] for r in rows if not r['valid'])))
    strict=summaries['strict_ascii_v2']['accuracy_counts']; saved=load_json(root/'results/summary.json')
    strict_changes={k:dict(historical=saved[k],ascii_v2=strict[k]) for k in strict if k in saved and strict[k]!=saved[k]}
    return dict(model=model, source_root=str(root), source_outputs_sha256=sha(root/'results/outputs.jsonl'),
                source_protocol_sha256=sha(root/'results/protocol.json'),
                strict_count_changes_from_history=strict_changes,
                data_quality=dict(n_pairs=len(pairs),
                                  flagged_case_counts={k:sum(bool(v[k]) for v in flags.values())
                                    for k in ['residual_fragment','mojibake_candidate','target_mojibake_candidate','any_merge','target_merged']},
                                  residual_fragment_records=sum(v['residual_fragment_records'] for v in flags.values()),
                                  flags_are_heuristics=True),modes=summaries)


def main():
    p=argparse.ArgumentParser();p.add_argument('--a7',type=Path,required=True)
    p.add_argument('--a32',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--bootstrap',type=int,default=2000);a=p.parse_args()
    for root in [a.a7,a.a32]:
        if a.out.resolve().is_relative_to(root.resolve()):
            raise ValueError('Output must be outside every historical directory')
    a.out.mkdir(parents=True,exist_ok=False)
    for name in ['tasks.jsonl','gold.jsonl','number_mapping.jsonl']:
        if sha(a.a7/name)!=sha(a.a32/name):raise ValueError('model_input_mismatch:'+name)
    result={m:run_model(r,a.out,m,a.bootstrap) for m,r in [('7B',a.a7),('32B',a.a32)]}
    code_root=Path(__file__).resolve().parent
    result['analysis_protocol']=dict(parser_version=PARSER_VERSION,bootstrap_draws=a.bootstrap,
        bootstrap_seed=20261206,
        code_sha256={n:sha(code_root/n) for n in ['common.py','stats.py','stage_a.py']})
    result['definitions']=dict(
        main_accuracy_denominator='256 pairs / 512 outputs; invalids remain errors',
        behavior_denominator='complete valid output pairs, explicitly reported; 3x3 preserves invalid states',
        lr_positive='P(select original target | error version) / P(select original target | reference-corrected version), on complete valid pairs',
        content_response_difference='P(target|error)-P(target|corrected)=(error_only_target-corrected_only_target)/valid_pairs',
        mcnemar='exact two-sided Binomial(b+c,0.5), conditional on discordant pairs',
        caveats='Target-selection LR is not a general medical-detection LR. Post-hoc strata and multiple tests are exploratory. No frozen data edits.')
    save_json(a.out/'summary.json',result)
    lines=['# 实验A：解析修复与统计补充（独立新目录）','',
           '原实验与原首行分析均保留。本报告使用新版本ASCII严格解析器和LF/CRLF首行解析器。','',
           '| 模型/口径 | 定位/256 | 放行/256 | 双通过/256 | 无效/512 | 行为分析有效配对 | 目标选择LR+ | 内容响应差 | 精确McNemar p |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for m in ['7B','32B']:
        for mode,s in result[m]['modes'].items():
            c=s['accuracy_counts'];b=s['target_selection_behavior_complete_valid_pairs']
            lines.append(f"| {m}/{mode} | {c['error_localization_count']} | {c['corrected_release_count']} | {c['paired_pass_count']} | {c['invalid_count']} | {b['valid_pairs']} | {b['target_selection_lr_positive']} | {b['target_content_response_difference']} | {b['mcnemar_exact_two_sided']} |")
    lines+=['','LR+、响应差和McNemar仅按两版输出均有效的病例计算；无效状态保留于JSON的3×3表。主准确率仍按全256对计算。',
            '内容响应差为目标句被选中比例的配对差，不是概率置信度变化。似然比不代表整个医学检测任务的诊断价值。',
            '置信区间按病例成对自助重采样；完整参数、四格表、各分母及敏感性分组计数见summary.json。','',
            '## 数据质量启发式标记（不删除病例）','']
    for m in ['7B','32B']:
        lines.append(m+': '+json.dumps(result[m]['data_quality'],ensure_ascii=False))
    (a.out/'report.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({m:result[m]['data_quality'] for m in ['7B','32B']},ensure_ascii=False))


if __name__=='__main__':main()
