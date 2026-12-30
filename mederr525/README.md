# MedErrBench supplement · 525 pairs
This optional extension leaves the 1,485 MEDEC-MS pairs unchanged. [Qwen2.5-Instruct results](qwen_summary.csv) cover 7B, 14B, 32B and 72B, with 2,100 new independent requests per model. The cluster used English instructions, constrained A2 and B1-fix decoding, BF16, greedy decoding and batch size one. The results file contains aggregate rates only. Recomputing the Qwen rows requires the team's returned submissions or new inference.

## 组员入口 · 仅补跑新增 525 对

使用完整仓库的最新版本，进入 `mederr525/`。Python 3.10+，无需 GPU。已有仓库可先在干净的 main 分支执行 `git pull --ff-only`。首次使用可执行以下命令。

```bash
git clone https://github.com/linmingye-commits/medical-llm-benchmark.git
cd medical-llm-benchmark/mederr525
python3 rebuild.py --prepare
```

准备阶段只下载固定版本的 9 个 CSV 并校验哈希。MEDEC-MS 只用于查重。已存在的 local 只读校验，失败时停止。两个输入文件 `local/jobs/a.jsonl`、`local/jobs/b1.jsonl` 各 1,050 条，与组内盲包相同。已完成盲包的同学无需再跑。请勿把 private、答案、ID 或历史对话发给模型。

### 已有模型脚本的组员优先沿用上一轮设置

复用上一轮 GPT 约束输出设置时，按[统一调用说明](../docs/paired_quickstart_zh.md#gpt-统一调用)从仓库根目录运行，选择 `--split new525`。也可在本目录用下文的 `rebuild.py` 接口，指定 `--adapter ../adapters/gpt_responses.py --a constrained --b1 constrained`。两种入口的输出目录不同，单个批次请固定使用同一入口。

可直接让原脚本读取上述两个文件，每行只发送 user 原文，保留 request_id。也可把原调用封装为本地 Python 文件中的函数 `generate(model, track, user, ids)`，返回二元组 `(raw_output, finish_reason)`。track 为 a 或 b1，ids 为当前题允许的整数编号。每次独立请求。脚本导入时不要启动旧批次。仅加载自己信任的代码。

```bash
# 示例协议按实际情况替换。MODEL 为本机设置的实际模型名
python3 rebuild.py --run team01 --model "$MODEL" --adapter ./local/my_adapter.py --a constrained --b1 json_schema
```

A 从 0 编号，允许 NONE。B1 从 1 编号，输出覆盖所有编号的 JSON 对象，各值为 0–100 整数。A 可填 free 或 constrained，B1 还可填 json_schema。参数记录实际协议，约束由组员脚本实施。

### 可选的通用 Chat Completions 调用

仅适用于上一轮也使用自由输出、单条 user 消息和服务端默认生成参数的模型。先在本机设置 MODEL、CHAT_COMPLETIONS_URL（可信服务商完整 HTTPS 地址，以 /chat/completions 结尾）和 CHAT_API_KEY。使用 Bearer 认证。请勿提交密钥。需要特殊参数或其他协议时使用上面的原脚本。

```bash
python3 rebuild.py --run team02 --model "$MODEL" --chat --a free --b1 free
```

**两种命令默认仅显示待跑数量。** 在选定命令末尾追加 `--execute --limit 3` 实际试跑三条并检查输出，再改成仅追加 `--execute` 补齐余下请求，调用可能产生费用。每个模型使用独立 run 名称，同一名称不要并发。中断后用相同命令续跑，仅补缺失 ID。修改模型、协议、适配文件或生成设置请换名称。HTTP 异常停止，未落盘请求重试可能重复计费。已记录的 length 和 error 均保留。

回传 `local/runs/<名称>/a.jsonl`、`b1.jsonl` 和不含密钥的设置说明。每行仅含五个字符串字段 model、request_id、raw_output、finish_reason（stop、length、error）、protocol。可用下方 score.py 命令，将 predictions 换成对应的运行目录。不要上传原始回复到公开仓库。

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
