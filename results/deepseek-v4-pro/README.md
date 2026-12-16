# DeepSeek-V4-Pro on paired MEDEC-MS cases

Run on 2026-12-16 using the 256 validation pairs frozen at `1ff4194`.
Each version was submitted independently with the repository's original user message.
Of the 1,024 requests, 1,024 returned valid answers. The scorer found 0 invalid A answers out of 512 and 0 incomplete B1 pairs out of 256.
All 512 B1 answers were valid.
Invalid A answers receive no credit. PSR uses all 256 pairs, while raw score changes use valid B1 pairs only.

| Measure | Estimate | 95% paired bootstrap interval | Cases |
|---|---:|---:|---:|
| Error localization | 63.28% | 57.42% – 69.14% | 162/256 |
| Repair release | 28.91% | 23.44% – 34.38% | 74/256 |
| Both correct (BCR) | 17.97% | 13.28% – 22.66% | 46/256 |
| Persistence after a correct localization | 45.06% | 37.43% – 52.26% | 73/162 |
| Target paired win (PWR) | 69.53% | 64.26% – 74.41% | 256 |
| Mean target score drop | 27.637 | 21.484 – 33.809 | 256 |
| Paired separation (PSR) | 51.56% | 44.92% – 57.81% | 132/256 |
| Normalized target paired win | 62.14% | 55.62% – 68.47% | 173 |
| Mean target share drop | 12.18% | 5.75% – 18.87% | 173 |
| Normalization coverage | 67.58% | 61.72% – 73.44% | 173/256 |
| Valid score pairs | 100.00% | 100.00% – 100.00% | 256/256 |

The target score decreased on 155 pairs, tied on 46 and increased on 55. PWR gives ties half credit. Of 256 valid pairs, 228 received at least one positive score in the erroneous note. The target was the unique maximum in 173 notes and strictly exceeded every score on the repair in 132 of those pairs. Normalized comparisons require positive totals on both versions.

## Inference and scoring

The requested and returned model ID was `deepseek-v4-pro` (DeepSeek-V4-Pro-0813). Each call used one forced function tool named `answer` with a strict JSON schema, thinking disabled, and a 4,096-token output budget. Sampling parameters were left at service defaults. The A raw answer was the enum value inside the function arguments; the B1 raw answer was the function arguments JSON string.

- A used the legal zero-based segment IDs and `NONE` via a strict function enum (`protocol: constrained`).
- B1 used one-based string keys and integer values from 0 through 100 via a strict function schema (`protocol: json_schema`).

DeepSeek does not allow a forced named tool call in thinking mode, so thinking was disabled. The GPT runs used a forced custom tool with a regular-expression grammar and low reasoning effort; the Qwen runs used local masked decoding. Cross-model comparisons therefore also reflect these interface differences.

The 1,024 recorded responses used 718,480 input and 108,421 output tokens (826,901 total). Additional request attempts totaled 0.
The scorer drew 2,000 paired case bootstrap samples with seed 20261128. All 1,024/1,024 tool calls were protocol-valid.

## Files

[Per-case numeric records](records.jsonl) follow the [four-model layout](../README.md).
[Full scoring report](summary.json) and [chart](summary.svg) come from the repository scorer. See the [data notice](../../DATA_NOTICE.md) for attribution.

The input submissions and raw tool-call wrappers are stored privately under `local/`. To rescore on the original machine, run from the repository root with a fresh output directory:

```bash
python3 -m evaluation.benchmark score --a local/deepseek-v4-pro/a.jsonl --b1 local/deepseek-v4-pro/b1.jsonl --output local/deepseek-v4-pro/replay --bootstrap 2000 --seed 20261128
```
