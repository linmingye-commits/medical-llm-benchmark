# Qwen2.5-Instruct on 1,485 MEDEC-MS pairs

On the **269-pair test split**, 32B located 171 errors and 72B located 111. Requiring both a correct location and a separate `NONE` on the reference repair changed the ranking. **32B passed 14 pairs and 72B passed 64.** Among 32B's 171 hits, it flagged the same segment after repair 115 times and a different segment 42 times. This accounts for all 157 missed releases after a hit.

![Three split comparison with case bootstrap intervals](comparison.svg)

## Scope

Each model saw the two versions in separate contexts, once for constrained localization (A2) and once for ordered integer scoring (B1-fix). This gives 5,940 formal responses per model and 23,760 across four sizes. All paired records are complete. These tables use strict A2 decisions throughout. Earlier free-generation and first-line analyses remain separate in the [project report](../../README.md).

The validation split informed metric development. The test split checks the frozen design on more cases from the same source. The upstream train split provides supplementary evaluation only. Two train cases had appeared in pipeline checks. The pooled rows weight each case equally and include all three splits. Use matching splits when comparing other model families.

### Primary replication · 269 pairs

| Size | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR |
|---|---:|---:|---:|---:|---:|---:|---:|
| 7B | 43.12% | 34.20% | 8.55% | 68.97% | 51.30% | 10.41% | 6.32% |
| 14B | 59.11% | 9.67% | 5.58% | 68.55% | 58.36% | 27.88% | 13.75% |
| 32B | 63.57% | 8.92% | 5.20% | 67.25% | 61.15% | 24.91% | 8.55% |
| 72B | 41.26% | 66.17% | 23.79% | 35.14% | 63.20% | 34.94% | 10.78% |

### Development · 256 pairs

| Size | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR |
|---|---:|---:|---:|---:|---:|---:|---:|
| 7B | 39.45% | 35.94% | 6.64% | 63.37% | 52.15% | 8.98% | 6.25% |
| 14B | 62.89% | 10.94% | 6.25% | 72.67% | 59.38% | 28.91% | 11.72% |
| 32B | 62.50% | 12.89% | 7.42% | 65.62% | 59.18% | 23.44% | 10.16% |
| 72B | 38.28% | 70.31% | 24.22% | 30.61% | 62.30% | 33.59% | 8.59% |

### Supplementary evaluation · 960 pairs

| Size | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR |
|---|---:|---:|---:|---:|---:|---:|---:|
| 7B | 42.29% | 39.48% | 9.90% | 63.79% | 50.52% | 8.23% | 7.29% |
| 14B | 66.04% | 8.54% | 4.58% | 69.09% | 58.96% | 29.48% | 14.37% |
| 32B | 61.35% | 14.17% | 7.71% | 57.39% | 60.94% | 25.73% | 9.69% |
| 72B | 40.31% | 68.02% | 24.69% | 31.52% | 62.14% | 35.73% | 12.60% |

### Pooled description · 1,485 pairs

| Size | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR |
|---|---:|---:|---:|---:|---:|---:|---:|
| 7B | 41.95% | 37.91% | 9.09% | 64.69% | 50.94% | 8.75% | 6.94% |
| 14B | 64.24% | 9.16% | 5.05% | 69.60% | 58.92% | 29.09% | 13.80% |
| 32B | 61.95% | 13.00% | 7.21% | 60.65% | 60.67% | 25.19% | 9.56% |
| 72B | 40.13% | 68.08% | 24.44% | 32.05% | 62.36% | 35.22% | 11.58% |

## Where separation fails on the test split

| Size | All | Error version nonzero | Target uniquely highest there | Target strictly above both versions’ remaining scores |
|---|---:|---:|---:|---:|
| 7B | 269 | 174 | 61 | 28 |
| 14B | 269 | 197 | 123 | 75 |
| 32B | 269 | 223 | 133 | 67 |
| 72B | 269 | 180 | 138 | 94 |

The stages are cumulative counts. For example, 72B gave nonzero scores in 180 cases, placed the target alone at the top in 138, and separated 94. In the other 44 of those 138, at least one repaired-version segment matched or exceeded the original target score.

## Reading the measures

- **Location** counts correct error-version locations. **Release** counts repaired versions answered `NONE`. **BCR** requires both on the same pair. Persistence and redirection use only correct initial locations as the denominator. A repair can lead to release, the original location or another location.
- **PWR** gives one point for a lower repaired target score and half for a tie. **PSR** requires the erroneous target to strictly exceed every other score in both presentations. Ties fail. An all-zero repair can pass. Reverse PSR swaps the versions and tests the same target. The forward minus reverse rate is exploratory.
- Raw scores are self-reported. PSR assumes a comparable scale across presentations. A target can drop from 100 to 99 and still pass if all other scores are lower. A2 measures an actual decision under a separate prompt. Differences between these tasks cannot isolate a causal mechanism.
- Normalized shares use only pairs with two nonzero totals. The four zero-state transitions retain all pairs. The threshold analysis is retrospective. The author's repair is a reference with no independent clinical adjudication here. All three splits share the same source and potential exposure to pretraining.

## Reproduce the tables and figure

Run from the repository root with Python 3.10+ and a fresh output directory. The scripts use the standard library and the repository's existing [metric functions](../../evaluation/metrics.py). No model calls or patient text are needed.

```bash
python3 results/qwen2.5/replay.py --output local/qwen1485
python3 results/qwen2.5/plot.py local/qwen1485/metrics.json local/qwen1485/comparison.svg
```

- [summary.csv](summary.csv) gives rates on a 0–1 scale and counts, including paired decision cells, the separation funnel and zero states. [metrics.json](metrics.json) adds raw and normalized score analyses, AUC, rank changes and threshold results.
- [pairs.jsonl](pairs.jsonl) has one shuffled row per pair, ordered as `[split, 7B, 14B, 32B, 72B]`. Each model entry is `[A2_error, A2_repair, B1_error, B1_repair]`. Decision codes are 0 for NONE, 1 for the target and 2 for another location. Each score array puts the target first and sorts the other values independently. Index zero here denotes the target by construction. Original sentence order, request IDs and answer keys are omitted. This preserves the reported statistics and cross-model pairing but cannot reproduce position-specific analysis or raw parsing.
- Each split uses 2,000 case bootstrap draws with seed 20261128. The figure and [metrics.json](metrics.json) use the released row order. [reported_ci.json](reported_ci.json) preserves selected cluster intervals for test and train in the original case order. Reordering changes finite resamples and can slightly shift endpoints. Neither set is a simultaneous confidence band. Pooled results are descriptive.
- [sources.json](sources.json) identifies the source archives by digest, the [validation records](../records/four_models.jsonl) and the release base. The raw cluster archives stay outside Git. See [prompts and attribution](../../data/MEDEC-MS-Paired/README.md) and the [A2 protocol](../../docs/a2.md). This release supports offline metric replay. It does not include the cluster environment or raw inference logs.
