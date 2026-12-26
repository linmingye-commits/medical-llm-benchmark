# MedErrBench supplement · 525 pairs
This optional extension leaves the 1,485 MEDEC-MS pairs unchanged. [Qwen2.5-Instruct results](qwen_summary.csv) cover 7B, 14B, 32B and 72B, with 2,100 new independent requests per model. The cluster used English instructions, constrained A2 and B1-fix decoding, BF16, greedy decoding and batch size one. The results file contains aggregate rates only. Recomputing the Qwen rows requires the team's returned submissions or new inference.

## Team quick start
已拿到 MedErrBench525_API_blind.zip 的组员直接用自己的 API 脚本读取其中 jobs/a.jsonl 和 jobs/b1.jsonl。只做新增请求，不用准备旧病例。按包内 RUN.md 回传原始答案，由负责人统一评分。下文只供独立重建和评分使用。

## Independent reconstruction
From this folder in the full repository, use Python 3.10+ without -O. Supply the pinned [MedErrBench datasets](https://github.com/congboma/MedErrBench/tree/754c2e083b794f2922f002b893bc2e8890feb16d/datasets) and the three CSVs from [MEDEC-MS](https://github.com/abachaa/MEDEC/tree/e9173f861b39706946b6a127394992c00535b1e3/MEDEC-MS). The latter are used solely for overlap screening. No old model calls are required. cn.json and en.json pin input file hashes. Use new output directories.
```bash
python3 rebuild.py /path/to/MedErrBench/datasets /path/to/MEDEC-MS local
python3 verify.py
python3 score.py --a predictions/a.jsonl --b1 predictions/b1.jsonl --output local/report
```
Keep local/ private. Only send user strings from local/jobs to models. Each response JSONL row requires model, request_id, raw_output (string), protocol and finish_reason. See the repository submission parser. verify.py uses synthetic checks only. The scorer reuses the repository evaluation modules and adds split handling and C/D.

## Selection and interpretation
CN retained 480 of 500 flagged records after 11 alignment exclusions, one single segment and eight duplicate contexts. EN retained 45 of 512 after 370 structural exclusions, 32 possible visual references and 65 possible overlaps. The English screen excludes at least five shared distinct six-word sequences with any MEDEC-MS record or previously included English pair. It can overexclude. Both languages use author corrections. No position manipulation or independent clinical certification.
CN_test (97) is the primary Chinese supplement. CN_validation (48) and CN_train (335) also appear in CN_pooled (480). EN_pooled (45, including only one test pair) is exploratory. all525 is descriptive. Do not sum overlapping rows or attribute differences to language alone. Last-segment localization hits 350/480 Chinese cases. Forward and reverse strict separation counts yield C = (forward + reverse)/N and D = forward/(forward + reverse), blank when undefined.

MedErrBench © 2026 congboma, [upstream MIT terms](MEDERR_LICENSE.txt), [paper](https://arxiv.org/abs/2602.05692). See [MEDEC attribution](../DATA_NOTICE.md) and [project code status](../LICENSE_STATUS.md). This release omits case text, keys, credentials and raw model replies.
