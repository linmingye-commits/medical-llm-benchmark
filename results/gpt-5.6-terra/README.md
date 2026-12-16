# gpt-5.6-terra on paired MEDEC-MS cases

Run on 2026-12-16 using the 256 validation pairs frozen at `1ff4194`.
Each version was submitted independently with the repository's original user
message. The scorer found 0 invalid A answers out of 512 and 0
incomplete B1 pairs out of 256. Invalid A answers receive no credit.
PSR uses all 256 pairs, while raw score changes use valid B1 pairs only.

| Measure | Estimate | 95% paired bootstrap interval | Cases |
|---|---:|---:|---:|
| Error localization | 80.86% | 75.78% – 85.55% | 207/256 |
| Repair release | 79.30% | 74.22% – 84.38% | 203/256 |
| Both correct (BCR) | 65.62% | 59.77% – 71.48% | 168/256 |
| Persistence after a correct localization | 13.04% | 8.50% – 17.84% | 27/207 |
| Target paired win (PWR) | 91.99% | 89.06% – 94.73% | 256 |
| Mean target score drop | 61.387 | 56.199 – 66.480 | 256 |
| Paired separation (PSR) | 83.98% | 79.30% – 88.28% | 215/256 |
| Normalized target paired win | 66.10% | 61.36% – 70.76% | 118 |
| Mean target share drop | 19.77% | 13.88% – 26.18% | 118 |
| Normalization coverage | 46.09% | 40.23% – 52.73% | 118/256 |
| Valid score pairs | 100.00% | 100.00% – 100.00% | 256/256 |

The target score decreased on 224 pairs, tied on 23 and increased on 9.
PWR gives ties half credit. Of 256 valid pairs, 243 received at least
one positive score in the erroneous note. The target was the unique maximum in 227 notes and
strictly exceeded every score on the repair in 215 of those pairs.
Normalized comparisons require positive totals on both versions.

## Inference and scoring

The requested and returned model ID was `gpt-5.6-terra`. Each call used one
forced custom tool named `answer` with a regular-expression grammar, parallel
calls disabled, low reasoning effort and a 4,096-token output budget including
reasoning. Sampling parameters were left at service defaults. The raw answer
was the tool input string when available. The service controls the weights, chat template,
precision and token selection. The answer format matches the benchmark's
constrained tasks. The Qwen runs use local greedy masking and a different
token budget, so cross-model comparisons also reflect decoding differences.

- A used the set of legal zero-based segment IDs and `NONE`. Strict scoring
  requires a valid answer and normal completion.
- B1 used an ordered compact JSON object with one-based string keys and
  integer values from 0 through 100. Only segment counts determined the grammar.
- The scorer drew 2,000 paired case bootstrap samples with seed 20261128.
  The recorded responses used 552,868 input and 70,708 output tokens,
  including 37,304 reasoning tokens. Additional request attempts totaled 0.
  Totals cover recorded responses only.

## Files

[Per-case numeric records](records.jsonl) follow the [four-model layout](../README.md).
Each line contains the model ID, case ID, zero-based target, erroneous and
repaired A answers, then both B1 score vectors in segment order. An invalid answer is encoded as JSON `null`.
[Full scoring report](summary.json) and [chart](summary.svg) come from the
repository scorer. See the [data notice](../../DATA_NOTICE.md) for attribution.

To rescore on the original machine, run from the repository root with a
fresh output directory. The input submissions are stored privately under
`local/`.

```bash
python3 -m evaluation.benchmark score --a local/gpt-5.6-terra/a.jsonl --b1 local/gpt-5.6-terra/b1.jsonl --output local/gpt-5.6-terra/replay --bootstrap 2000 --seed 20261128
```
