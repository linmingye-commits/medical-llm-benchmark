# 给模型评测同学的操作说明

已有完整输出可以直接跳到第 3 步。先做 test，约定好预算后再做 train。每个划分单独交付。

## GPT 统一调用

[调用脚本](../adapters/gpt_responses.py)按[上次 GPT 评测](../results/gpt/README.md)的生成参数整理，适用于支持 Responses API 和正则语法自定义工具的模型。Python 3.10+，只需标准库。请在仓库根目录执行。

先在自己的终端设置环境变量。脚本开头的注释只放占位符。用可信服务商的 HTTPS 地址，包含 `/v1`，脚本会追加 `/responses`。密钥可通过终端隐藏输入，关掉命令回显后操作。请勿把真实配置写入文件或发给合作者。

```bash
# Bash 示例
read -r -p 'API base (HTTPS, ending in /v1) ' OPENAI_BASE_URL
read -r -s -p 'API key ' OPENAI_API_KEY
echo
export OPENAI_BASE_URL OPENAI_API_KEY
MODEL=gpt-5.5
RUN=gpt55_run1
SPLIT=test
```

可选 `test`、`train`、`validation` 或 `new525`。只补跑 MedErrBench 时，先执行 `(cd mederr525 && python3 rebuild.py --prepare)`，然后将 `SPLIT` 设为 `new525`。该选项每个模型共 2,100 个独立请求。

```bash
# 预览剩余数量，无须配置凭据，不发请求
python3 adapters/gpt_responses.py --model "$MODEL" --run "$RUN" --split "$SPLIT"

# 实际调用会产生费用。新批次先试跑 A 和 B1 各一条
python3 adapters/gpt_responses.py --model "$MODEL" --run "$RUN" --split "$SPLIT" --execute --limit 2

# 核对输出后续跑。默认串行，可用 --workers 4 调整并发
python3 adapters/gpt_responses.py --model "$MODEL" --run "$RUN" --split "$SPLIT" --execute
unset OPENAI_API_KEY OPENAI_BASE_URL
```

每次只发送一个原始 `user`。强制使用 `answer` 自定义工具和正则语法，禁用并行工具调用，推理强度为 `low`，输出上限 4,096 tokens（含推理），采样沿用服务默认设置。A 为从 0 开始的合法编号或 `NONE`。B1-fix 为从 1 开始的有序紧凑 JSON 对象。两项都记为 `constrained`。服务端模型可能更新，调用参数相同也可能得到不同答案。

每个运行目录同时只启动一个进程。更换模型、服务地址或脚本版本时换用新的 `RUN`。结果在 `local/runs/$RUN/$SPLIT/`。运行记录不保存服务地址和密钥。传输故障、限流和部分服务端错误最多尝试 5 次，超时重试可能重复计费。中断后沿用原命令，只补尚未写入的请求 ID。已保存的 `length` 或 `error` 不会重抽。回传两份预测时遵循第 4 节说明。

```bash
OUT="$PWD/local/runs/$RUN/$SPLIT"
if [ "$SPLIT" = new525 ]; then
  (cd mederr525 && python3 score.py --a "$OUT/a.jsonl" --b1 "$OUT/b1.jsonl" --output "$OUT/report")
else
  python3 scripts/download_data.py --split "$SPLIT" &&
  python3 -m evaluation.benchmark score --split "$SPLIT" --a "$OUT/a.jsonl" --b1 "$OUT/b1.jsonl" --output "$OUT/report"
fi
```

评分请用新的报告目录。其他模型的输入格式、校验和评分说明见下文。

## 1. 读取两份题面

| 目录 | 病例对数 | 每份文件行数 | 每个模型总请求 |
|---|---:|---:|---:|
| data/MEDEC-MS-Paired/test | 269 | 538 | 1,076 |
| data/MEDEC-MS-Paired/train | 960 | 1,920 | 3,840 |
| data/MEDEC-MS-Paired/validation | 256 | 512 | 1,024 |

每个目录有 a.jsonl 和 b1.jsonl。每行只发送 user 原文，单独开上下文。request_id 原样保存在本地。不要把正误版本放在一起，不能按行号对齐不同文件。

- A 要求原始编号（从 0 开始）或 NONE。自由生成填 free，强制合法编号或 NONE 的解码填 constrained。
- B1-fix 要求 JSON 对象，键从 1 开始，整数分数 0 到 100，允许全零。按实际约束填 free、json_schema 或 constrained。给足生成预算。
- 保留模型完整版本名和实际生成设置。两项的 model 字段必须相同。普通提示词要求输出 JSON 仍属于 free。不同解码协议需要单独注明。

## 2. 保存模型回答

在项目根目录下建立 local/my-model/test/，将两份预测分别写为 a.jsonl 和 b1.jsonl。每行严格保留五个字符串字段。下面是写文件的函数，text 传入未经清洗的完整模型回复，B1 也要保存为字符串。

```python
import json

def save_answer(stream, task, model, protocol, text, finish_reason):
    row = dict(request_id=task["request_id"], model=model, protocol=protocol,
               raw_output=text, finish_reason=finish_reason)
    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
```

正常结束填 stop，达到生成上限填 length，请求失败填 error 且 raw_output 为空字符串。不要漏行、擅自去掉解释或把失败写成 NONE。提交前确认协议与真实调用一致。

## 3. 评分

解压后在含 evaluation、scripts 和 data 的根目录执行。使用 Python 3.10 或更高版本，无须 GPU、API 密钥或 pip 安装。第一条命令从官方仓库获取带标注的源 CSV，存放在本机 local/。已有文件会校验并复用。模型推理时不要加载源 CSV。

```bash
python3 scripts/download_data.py --split test
python3 -m evaluation.benchmark validate --split test --a local/my-model/test/a.jsonl --b1 local/my-model/test/b1.jsonl
python3 -m evaluation.benchmark score --split test --a local/my-model/test/a.jsonl --b1 local/my-model/test/b1.jsonl --output local/my-model/test-report
```

将命令里的 test 全部换成 train 或 validation 即可切换划分。每次评分使用新的输出目录。已有固定版本 CSV 时，可以跳过下载，并给 validate 和 score 都加上 `--source-dir` 和 CSV 所在文件夹路径。只有一项输出时可省略另一项参数。

validate 会拒绝混合划分、缺行、重复 ID 或模型名不匹配。程序即使正常退出，也要查看 failures 和有效配对数。答错或格式错误会按规则计入统计。score 默认按病例重采样 2,000 次，快速预览可加 `--bootstrap 0`。

## 4. 回传

回传两份预测和报告目录下的 summary.csv、summary.json、summary.svg，附实际模型版本及生成设置。原始输出只在组内分享，避免包含密钥、请求头和机器路径。

主表看严格定位率、修正版放行率、BCR、PWR、PSR。BCR 和 PSR 均用该划分全体病例作分母。PWR 仅用两版评分有效的配对，持平计半分。全零和并列不自动算成功。反向分离和漏斗见 summary.json 的 runs[0].b1.funnel。自报分数的跨版本可比性仍是一项假设。
