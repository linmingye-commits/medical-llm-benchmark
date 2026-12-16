# DeepSeek results on paired MEDEC-MS cases

Both model IDs were evaluated on the same 256 cases using the frozen prompts from `1ff4194`, with one independent request per version and task. A used a strict function enum (protocol label `constrained`); B1 used a strict function JSON schema (protocol label `json_schema`). Thinking was disabled; sampling parameters were service defaults and the output budget was 4,096 tokens. Each model link opens its full report and confidence intervals.

| Model | Localization | Repair release | BCR | PWR | PSR | Invalid A answers | Valid B1 pairs |
|---|---:|---:|---:|---:|---:|---:|---:|
| [DeepSeek-V4.1-Flash](deepseek-flash/README.md) | 55.08% | 46.88% | 26.17% | 70.70% | 53.12% | 0 | 256 |
| [DeepSeek-V4-Pro](deepseek-v4-pro/README.md) | 63.28% | 28.91% | 17.97% | 69.53% | 51.56% | 0 | 256 |

BCR and PSR divide by all 256 cases. PWR uses valid B1 pairs. Invalid outputs remain recorded. These are single-run estimates.

The DeepSeek B1 protocol is labelled `json_schema`; the GPT comparison table uses `constrained`. The A protocols use the same label. Cross-model comparisons also reflect these different constrained interfaces.

The [data notice](../DATA_NOTICE.md) describes the source and eligibility criteria.
