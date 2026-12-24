# GPT models on 1,485 paired MEDEC-MS cases

The highest test BCR was achieved by `gpt-5.5` (62.08%, 167/269). The highest test PSR was achieved by `gpt-5.6-sol` (81.41%, 219/269). These are single-run estimates. The rankings do not establish statistical significance.

[Summary CSV](summary.csv) · [Split reports and intervals](metrics.json) · [Paired numeric records](pairs.jsonl) · [Data provenance](sources.json)

On 2026-12-24 the ten models returned 49,160 formal responses for test and train. The 10,240 validation responses from 2026-12-16 were scored again offline and matched the [original results](../gpt-comparison.md). Each model has 5,940 responses across all splits. The upstream train split was used for evaluation only. The pooled rows give every pair equal weight.

## Test · 269 pairs

| Model | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR | Invalid A / B1 answers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-5.4-mini | 70.63% | 68.03% | 47.96% | 20.53% | 72.49% | 55.76% | 10.41% | 0 / 0 |
| gpt-5.5 | 79.93% | 75.46% | 62.08% | 12.09% | 87.92% | 79.18% | 6.32% | 0 / 0 |
| gpt-5.6-luna | 81.78% | 33.09% | 29.74% | 48.18% | 79.93% | 68.40% | 10.78% | 0 / 0 |
| gpt-5.6-sol | 77.70% | 74.72% | 59.11% | 13.40% | 89.78% | 81.41% | 5.95% | 0 / 0 |
| gpt-5.6-terra | 76.21% | 71.00% | 55.02% | 19.51% | 85.32% | 76.58% | 9.29% | 0 / 0 |
| gpt-6-luna | 81.78% | 32.71% | 27.51% | 51.36% | 79.55% | 67.29% | 11.90% | 0 / 0 |
| gpt-6-sol | 78.44% | 74.35% | 59.11% | 14.22% | 87.17% | 77.32% | 6.69% | 0 / 0 |
| gpt-6.1-sol | 79.93% | 73.98% | 60.59% | 12.56% | 87.55% | 77.32% | 5.95% | 0 / 0 |
| gpt-6.1-terra | 77.32% | 69.89% | 54.65% | 20.67% | 87.17% | 76.95% | 7.06% | 0 / 0 |
| gpt-6.2-sol | 85.13% | 62.45% | 54.65% | 25.76% | 87.17% | 76.58% | 7.43% | 0 / 0 |

## Train · 960 supplementary pairs

| Model | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR | Invalid A / B1 answers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-5.4-mini | 77.71% | 76.56% | 60.62% | 11.80% | 76.35% | 58.44% | 9.90% | 0 / 0 |
| gpt-5.5 | 82.40% | 80.10% | 67.29% | 8.98% | 92.08% | 83.85% | 3.96% | 0 / 0 |
| gpt-5.6-luna | 84.79% | 38.12% | 32.81% | 46.44% | 85.16% | 72.60% | 6.98% | 0 / 0 |
| gpt-5.6-sol | 81.98% | 80.94% | 67.71% | 8.64% | 92.45% | 84.17% | 4.17% | 0 / 0 |
| gpt-5.6-terra | 81.15% | 78.12% | 63.96% | 11.94% | 90.00% | 81.35% | 5.10% | 0 / 0 |
| gpt-6-luna | 86.67% | 37.50% | 33.54% | 45.43% | 83.65% | 70.62% | 7.81% | 0 / 0 |
| gpt-6-sol | 81.88% | 80.83% | 67.40% | 9.03% | 92.50% | 84.17% | 3.85% | 0 / 0 |
| gpt-6.1-sol | 82.29% | 81.15% | 67.81% | 8.61% | 93.07% | 84.58% | 3.54% | 0 / 0 |
| gpt-6.1-terra | 81.46% | 78.12% | 64.17% | 12.66% | 90.62% | 82.60% | 5.00% | 0 / 0 |
| gpt-6.2-sol | 90.21% | 69.79% | 63.85% | 17.78% | 92.97% | 86.67% | 4.90% | 1 / 0 |

## Validation · 256 development pairs

| Model | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR | Invalid A / B1 answers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-5.4-mini | 78.12% | 77.73% | 61.33% | 13.50% | 83.59% | 70.31% | 6.64% | 0 / 0 |
| gpt-5.5 | 83.59% | 87.89% | 73.05% | 7.01% | 93.55% | 85.94% | 2.34% | 0 / 0 |
| gpt-5.6-luna | 80.47% | 42.58% | 33.98% | 43.69% | 83.98% | 69.92% | 5.86% | 0 / 0 |
| gpt-5.6-sol | 84.38% | 87.11% | 73.83% | 6.48% | 92.97% | 85.94% | 3.12% | 0 / 0 |
| gpt-5.6-terra | 80.86% | 79.30% | 65.62% | 13.04% | 91.99% | 83.98% | 3.12% | 0 / 0 |
| gpt-6-luna | 81.64% | 47.27% | 40.23% | 35.89% | 86.13% | 69.92% | 6.25% | 0 / 0 |
| gpt-6-sol | 83.98% | 86.33% | 72.66% | 6.98% | 92.58% | 86.33% | 2.34% | 0 / 0 |
| gpt-6.1-sol | 83.20% | 84.77% | 69.53% | 7.98% | 93.95% | 86.72% | 2.34% | 0 / 0 |
| gpt-6.1-terra | 81.25% | 79.30% | 65.62% | 12.50% | 90.82% | 82.81% | 3.52% | 0 / 0 |
| gpt-6.2-sol | 87.89% | 71.48% | 63.28% | 19.11% | 91.99% | 84.77% | 4.69% | 1 / 0 |

## Pooled · 1,485 pairs

| Model | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR | Invalid A / B1 answers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-5.4-mini | 76.50% | 75.22% | 58.45% | 13.56% | 76.90% | 60.00% | 9.43% | 0 / 0 |
| gpt-5.5 | 82.15% | 80.61% | 67.34% | 9.18% | 91.58% | 83.37% | 4.11% | 0 / 0 |
| gpt-5.6-luna | 83.50% | 37.98% | 32.46% | 46.29% | 84.01% | 71.38% | 7.47% | 0 / 0 |
| gpt-5.6-sol | 81.62% | 80.88% | 67.21% | 9.08% | 92.05% | 83.97% | 4.31% | 0 / 0 |
| gpt-5.6-terra | 80.20% | 77.04% | 62.63% | 13.43% | 89.49% | 80.94% | 5.52% | 0 / 0 |
| gpt-6-luna | 84.92% | 38.32% | 33.60% | 44.89% | 83.33% | 69.90% | 8.28% | 0 / 0 |
| gpt-6-sol | 81.62% | 80.61% | 66.80% | 9.57% | 91.55% | 83.30% | 4.11% | 0 / 0 |
| gpt-6.1-sol | 82.02% | 80.47% | 66.80% | 9.20% | 92.22% | 83.64% | 3.77% | 0 / 0 |
| gpt-6.1-terra | 80.67% | 76.84% | 62.69% | 14.02% | 90.03% | 81.62% | 5.12% | 0 / 0 |
| gpt-6.2-sol | 88.89% | 68.75% | 62.09% | 19.39% | 91.75% | 84.51% | 5.32% | 2 / 0 |

## Protocol and validity

Each version and task used an independent request with the original [blinded user prompt](../../data/MEDEC-MS-Paired/README.md). A forced custom tool named `answer` used a regular-expression grammar with parallel calls disabled. Reasoning effort was low, the output budget was 4,096 tokens including reasoning, and sampling used service defaults. A accepted a zero-based location or `NONE`. B1-fix required an ordered JSON object with one-based keys and integer scores from 0 to 100. Hosted models may change between dates. Decoding differs from the local Qwen protocol.

One A response from `gpt-6.2-sol` on train reached the output limit and received no credit. All other new A responses and all 24,580 new B1 responses were valid. The 49,477 attempts include 49 HTTP 429 and 268 HTTP 502 responses followed by retries. The original validation run includes one truncated A answer for `gpt-6.2-sol`. Reported usage for the additional responses was 26,935,080 input and 4,217,988 output tokens, including 2,667,564 reasoning tokens. Usage excludes unsuccessful attempts.

- Location measures the error version. Release requires `NONE` on the repair. BCR requires both on the same pair. Persistence is conditional on correct localization. Invalid A decisions receive no credit.
- PWR gives one point for a drop in the target score and half for a tie on valid B1 pairs. Normalized PWR requires positive totals on both versions.
- PSR requires the erroneous target score to exceed all remaining scores across both versions. Reverse PSR applies this rule to the repaired target. Both use all pairs, including failures. The CSV includes the cumulative counts for each stage of separation.
- The [repository scorer](../../evaluation/benchmark.py) produced the split estimates with 2,000 paired bootstrap draws and seed 20261128. Intervals use the original case order of the scorer, sorted by case ID. Pooled estimates are descriptive. See the [data notice](../../DATA_NOTICE.md) for source attribution.

## Offline verification

Run from the repository root with Python 3.10+ and a fresh output filename.

```bash
python3 results/gpt/replay.py --output local/gpt-replay.csv
diff -u results/gpt/summary.csv local/gpt-replay.csv
```

Each shuffled row in `pairs.jsonl` contains a split followed by the ten model entries in the order listed in `sources.json`. Each entry is `[A_error, A_repair, B1_error, B1_repair]`. Decision codes are 0 for NONE, 1 for the target and 2 for another location. An invalid answer is null. Each score vector puts the target first and sorts the remaining values independently. Model alignment is preserved within a row. Row order is independent of other model families.

The replay reproduces CSV counts and rates. Original positions, answer keys, request IDs, raw replies and case text are excluded from this numeric release. The split reports omit invalid request IDs. The released ordering cannot reproduce the original finite bootstrap draws.
