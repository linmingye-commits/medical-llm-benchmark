# GPT results on paired MEDEC-MS cases

[All three splits and pooled results](gpt/README.md) · [Summary CSV](gpt/summary.csv)

## Original validation run

All ten model IDs were evaluated on the same 256 cases using the frozen
prompts from `1ff4194`, with one independent request per version and task.
Each model used low reasoning effort, the same constrained answer formats
and a 4,096-token output budget. The previously scored GPT-6.2-Sol run is
included once. Each model link opens its full report and confidence intervals.

| Model | Localization | Repair release | BCR | PWR | PSR | Invalid A answers | Valid B1 pairs |
|---|---:|---:|---:|---:|---:|---:|---:|
| [gpt-5.4-mini](gpt-5.4-mini/README.md) | 78.12% | 77.73% | 61.33% | 83.59% | 70.31% | 0 | 256 |
| [gpt-5.5](gpt-5.5/README.md) | 83.59% | 87.89% | 73.05% | 93.55% | 85.94% | 0 | 256 |
| [gpt-5.6-luna](gpt-5.6-luna/README.md) | 80.47% | 42.58% | 33.98% | 83.98% | 69.92% | 0 | 256 |
| [gpt-5.6-sol](gpt-5.6-sol/README.md) | 84.38% | 87.11% | 73.83% | 92.97% | 85.94% | 0 | 256 |
| [gpt-5.6-terra](gpt-5.6-terra/README.md) | 80.86% | 79.30% | 65.62% | 91.99% | 83.98% | 0 | 256 |
| [gpt-6-luna](gpt-6-luna/README.md) | 81.64% | 47.27% | 40.23% | 86.13% | 69.92% | 0 | 256 |
| [gpt-6-sol](gpt-6-sol/README.md) | 83.98% | 86.33% | 72.66% | 92.58% | 86.33% | 0 | 256 |
| [gpt-6.1-sol](gpt-6.1-sol/README.md) | 83.20% | 84.77% | 69.53% | 93.95% | 86.72% | 0 | 256 |
| [gpt-6.1-terra](gpt-6.1-terra/README.md) | 81.25% | 79.30% | 65.62% | 90.82% | 82.81% | 0 | 256 |
| [gpt-6.2-sol](gpt-6.2-sol/README.md) | 87.89% | 71.48% | 63.28% | 91.99% | 84.77% | 1 | 256 |

BCR requires both correct localization and a separate NONE answer on the repair.
PWR compares the target score before and after repair and gives ties half credit.
PSR requires the erroneous target to outrank every other segment across both
versions. BCR and PSR divide by all 256 cases. PWR uses valid B1 pairs.
Invalid outputs remain recorded. These are single-run estimates.

The [data notice](../DATA_NOTICE.md) describes the source and eligibility criteria.
