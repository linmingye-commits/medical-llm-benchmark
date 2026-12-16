# DeepSeek-V4.1-Flash on paired MEDEC-MS cases

Run on 2026-12-16 using the 256 validation pairs frozen at `1ff4194`.
Each version was submitted independently with the repository's original user message.
Of the 1,024 requests, 1,024 returned valid answers. The scorer found 0 invalid A answers out of 512 and 0 incomplete B1 pairs out of 256.
All 512 B1 answers were valid.
Invalid A answers receive no credit. PSR uses all 256 pairs, while raw score changes use valid B1 pairs only.

| Measure | Estimate | 95% paired bootstrap interval | Cases |
|---|---:|---:|---:|
| Error localization | 55.08% | 49.22% – 60.94% | 141/256 |
| Repair release | 46.88% | 40.62% – 52.73% | 120/256 |
| Both correct (BCR) | 26.17% | 20.70% – 31.64% | 67/256 |
| Persistence after a correct localization | 34.75% | 27.13% – 42.75% | 49/141 |
| Target paired win (PWR) | 70.70% | 65.43% – 75.78% | 256 |
| Mean target score drop | 24.172 | 19.000 – 29.355 | 256 |
| Paired separation (PSR) | 53.12% | 47.27% – 58.98% | 136/256 |
| Normalized target paired win | 63.66% | 57.21% – 69.49% | 205 |
| Mean target share drop | 11.98% | 7.28% – 16.71% | 205 |
| Normalization coverage | 80.08% | 75.00% – 84.77% | 205/256 |
| Valid score pairs | 100.00% | 100.00% – 100.00% | 256/256 |

The target score decreased on 167 pairs, tied on 28 and increased on 61. PWR gives ties half credit. Of 256 valid pairs, 238 received at least one positive score in the erroneous note. The target was the unique maximum in 181 notes and strictly exceeded every score on the repair in 136 of those pairs. Normalized comparisons require positive totals on both versions.

## Inference and scoring

The requested and returned model ID was `deepseek-flash` (DeepSeek-V4.1-Flash-1214). Each call used one forced function tool named `answer` with a strict JSON schema, thinking disabled, and a 4,096-token output budget. Sampling parameters were left at service defaults. The A raw answer was the enum value inside the function arguments; the B1 raw answer was the function arguments JSON string.

- A used the legal zero-based segment IDs and `NONE` via a strict function enum (`protocol: constrained`).
- B1 used one-based string keys and integer values from 0 through 100 via a strict function schema (`protocol: json_schema`).

DeepSeek does not allow a forced named tool call in thinking mode, so thinking was disabled. The GPT runs used a forced custom tool with a regular-expression grammar and low reasoning effort; the Qwen runs used local masked decoding. Cross-model comparisons therefore also reflect these interface differences.

The 1,024 recorded responses used 707,216 input and 104,416 output tokens (811,632 total). Additional request attempts totaled 0.
The scorer drew 2,000 paired case bootstrap samples with seed 20261128. All 1,024/1,024 tool calls were protocol-valid.

## Files

[Per-case numeric records](records.jsonl) follow the [four-model layout](../README.md).
[Full scoring report](summary.json) and [chart](summary.svg) come from the repository scorer. See the [data notice](../../DATA_NOTICE.md) for attribution.

The input submissions and raw tool-call wrappers are stored privately under `local/`. To rescore on the original machine, run from the repository root with a fresh output directory:

```bash
python3 -m evaluation.benchmark score --a local/deepseek-flash/a.jsonl --b1 local/deepseek-flash/b1.jsonl --output local/deepseek-flash/replay --bootstrap 2000 --seed 20261128
```
