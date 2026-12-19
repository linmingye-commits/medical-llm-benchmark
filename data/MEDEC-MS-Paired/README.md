# MEDEC-MS Paired · v1

Download these English inputs to evaluate medical error detection before and after an author-reference repair. Each pair differs in one numbered segment. The correction is a dataset reference without independent clinical adjudication by our group.

| Split | Pairs | Requests per track | Localization | Suspicion |
|---|---:|---:|---|---|
| Validation · metric development | 256 | 512 | [A](validation/a.jsonl) | [B1-fix](validation/b1.jsonl) |
| Test · same-source replication | 269 | 538 | [A](test/a.jsonl) | [B1-fix](test/b1.jsonl) |
| Train · supplementary evaluation | 960 | 1,920 | [A](train/a.jsonl) | [B1-fix](train/b1.jsonl) |

There are 1,485 pairs, 2,970 note versions and 5,940 requests across both tracks. Split names follow the upstream source. The train split includes two cases previously used for pipeline checks. Keep the splits separate when reporting results.

## Running a model

Read UTF-8 JSONL, one independent conversation per row. Send only the exact `user` string. Keep `request_id` outside the prompt. Never join rows by position. IDs differ across tracks.

- A accepts a zero-based segment number or `NONE`.
- B1-fix expects an ordered JSON object with one-based keys and integer scores from 0 to 100. All-zero scores are valid.
- Save the request ID, model, protocol, unedited response and finish reason using the [submission guide](../../docs/external_evaluation.md). The existing 256-pair scorer covers validation only. For test and train, return predictions to the project team for split-specific scoring. This input release omits answer keys and pairing maps. Public source data make reconstruction possible.

## Verify downloaded files

Run from this directory with Python 3.

```python
from pathlib import Path
import hashlib, json
manifest = json.loads(Path("manifest.json").read_text())
for name, expected in manifest["sha256"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
print("All six prompt files verified")
```

See [attribution and changes](DATA_LICENSE.md) and [source checksums](manifest.json). Research evaluation only.
