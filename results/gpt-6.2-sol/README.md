# GPT-6.2-Sol on paired MEDEC-MS cases

Run on 2026-12-16 using the 256 validation pairs frozen at `1ff4194`.
Each version was submitted independently with the repository's original user
message. Of the 1,024 requests, 1,023 returned valid answers. The A response
for the repaired version of `ms-val-375` reached the output limit. The scorer
counted it as a failure in the full denominator. All 512 B1 answers were valid.

| Measure | Estimate | 95% paired bootstrap interval | Cases |
|---|---:|---:|---:|
| Error localization | 87.89% | 83.59% – 91.80% | 225/256 |
| Repair release | 71.48% | 65.62% – 76.56% | 183/256 |
| Both correct (BCR) | 63.28% | 57.03% – 68.75% | 162/256 |
| Persistence after a correct localization | 19.11% | 14.03% – 24.45% | 43/225 |
| Target paired win (PWR) | 91.99% | 88.87% – 94.73% | 256 |
| Mean target score drop | 68.055 | 62.773 – 72.844 | 256 |
| Paired separation (PSR) | 84.77% | 80.08% – 89.06% | 217/256 |
| Normalized target paired win | 75.00% | 70.06% – 79.67% | 160 |
| Mean target share drop | 31.90% | 25.91% – 37.98% | 160 |
| Normalization coverage | 62.50% | 56.64% – 68.75% | 160/256 |
| Valid score pairs | 100.00% | 100.00% – 100.00% | 256/256 |

The target score decreased on 229 pairs, tied on 13 and increased on 14.
PWR gives ties half credit. Of 256 erroneous notes, 252 received at least
one positive score. The target was the unique maximum in 235 notes and
strictly exceeded every score on the repair in 217 of those pairs.
Normalized comparisons require positive totals on both versions.

## Inference and scoring

The requested and returned model ID was `gpt-6.2-sol`. Each call used one
forced custom tool named `answer` with a regular-expression grammar, parallel
calls disabled, low reasoning effort and a 4,096-token output budget including
reasoning. Sampling parameters were left at service defaults. The raw answer
was the tool input string. The service controls the weights, chat template,
precision and token selection. The answer format matches the benchmark's
constrained tasks. The Qwen runs use local greedy masking and a different
token budget, so cross-model comparisons also reflect decoding differences.

- A used the set of legal zero-based segment IDs and `NONE`. Strict scoring
  requires a valid answer and normal completion.
- B1 used an ordered compact JSON object with one-based string keys and
  integer values from 0 through 100. Only segment counts determined the grammar.
- The scorer drew 2,000 paired case bootstrap samples with seed 20261128.
  The recorded responses used 552,868 input and 37,237 output tokens,
  including 1,626 reasoning tokens. Each formal request ran once.
  Token totals exclude the separate synthetic protocol probes.

## Files

[Per-case numeric records](records.jsonl) follow the [four-model layout](../README.md).
Each line contains the model ID, case ID, zero-based target, erroneous and
repaired A answers, then both B1 score vectors in segment order. A missing A answer is encoded as JSON `null`.
[Full scoring report](summary.json) and [chart](summary.svg) come from the
repository scorer. See the [data notice](../../DATA_NOTICE.md) for attribution.

To rescore on the original machine, run from the repository root with a
fresh output directory. The input submissions are stored privately under
`local/`.

```bash
python3 -m evaluation.benchmark score --a local/gpt-6.2-sol/a.jsonl --b1 local/gpt-6.2-sol/b1.jsonl --output local/gpt-6.2-sol/replay --bootstrap 2000 --seed 20261128
```
