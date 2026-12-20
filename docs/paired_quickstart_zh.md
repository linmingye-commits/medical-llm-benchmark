# 给模型评测同学的操作说明

本工具负责校验和评分。继续用你自己的模型调用脚本。已有完整输出可以直接跳到第 3 步。先做 test，约定好预算后再做 train。每个划分单独交付。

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
