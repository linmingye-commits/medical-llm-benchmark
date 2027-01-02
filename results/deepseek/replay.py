"""Recompute DeepSeek rates and counts from the numeric paired release, offline."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evaluation.metrics import normalized, paired_detection, paired_separation, suspicion
from evaluation.paired_inputs import SPLITS, diagnostics


def load(folder):
    meta = json.loads((folder / "sources.json").read_text())
    data = (folder / "pairs.jsonl").read_bytes()
    if hashlib.sha256(data).hexdigest() != meta["pairs_sha256"]:
        raise ValueError("Unexpected numeric record digest")
    models = meta["models"]
    if len(set(models)) != 2 or len(models) != 2:
        raise ValueError("Expected two distinct model labels")
    groups = {s: [] for s in SPLITS}
    for line in data.splitlines():
        split, *row = json.loads(line)
        lengths = set()
        if len(row) != len(models):
            raise ValueError("Incomplete model row")
        for a, b, e, c in row:
            for x in (a, b):
                if x is not None and (type(x) is not int or x not in (0, 1, 2)):
                    raise ValueError("Invalid A code")
            for scores in (e, c):
                if scores is None:
                    continue
                if not scores or any(type(s) is not int or not 0 <= s <= 100 for s in scores):
                    raise ValueError("Invalid B1 scores")
                lengths.add(len(scores))
        if len(lengths) > 1:
            raise ValueError("Mismatched vector lengths")
        groups[split].append(row)
    if any(len(groups[s]) != SPLITS[s][1] for s in SPLITS):
        raise ValueError("Incomplete split")
    groups["pooled"] = [r for rows in groups.values() for r in rows]
    return models, groups


def summarize(split, model, cases):
    # Position zero always holds the target in the released vectors.
    decisions = {0: "NONE", 1: "0", 2: "other", None: None}
    records, pairs, answers = {}, [], []
    for i, (a, b, e, c) in enumerate(cases):
        for version, code in (("error", a), ("corrected", b)):
            answers.append(dict(case_id=i, version=version, target=0,
                                model=model, strict=decisions[code]))
        records[i] = dict(target=0, b1=dict(error=e, corrected=c))
        if e is not None and c is not None:
            pairs.append(dict(target=0, error_scores=e, corrected_scores=c))
    n = len(cases)
    det = paired_detection(answers, "strict")[model]
    psr = paired_separation(pairs, n)
    funnel = diagnostics(records)
    raw, norm = suspicion(pairs), normalized(pairs)
    if psr["passed"] != funnel["psr_pass"]:
        raise ValueError("PSR mismatch")
    return dict(
        split=split, model=model, pairs=n,
        localization=det["localization_rate"], release=det["corrected_release_rate"],
        BCR=det["paired_accuracy"], persistence=det["persistence_rate"],
        PWR=raw.get("paired_win_rate"), PSR=psr["rate"], reverse_PSR=funnel["reverse_rate"],
        A_invalid=det["invalid"], B1_valid_pairs=len(pairs),
        B1_invalid=sum(int(e is None) + int(c is None) for _, _, e, c in cases),
        normalized_coverage=norm["comparable_pairs"] / n,
        normalized_PWR=norm.get("paired_win_rate"), mean_drop=raw.get("mean_delta"),
        mean_share_drop=norm.get("mean_drop"), hit_n=det["localization"],
        release_n=det["corrected_release"], BCR_n=det["paired_correct"],
        persistence_n=det["persistence"], redirected_n=sum(a == 1 and b == 2 for a,b,_,_ in cases),
        invalid_after_hit_n=sum(a == 1 and b is None for a,b,_,_ in cases),
        error_nonzero_n=funnel["any_suspicion"], unique_target_n=funnel["unique_target"],
        PSR_n=psr["passed"], reverse_n=funnel["reverse_pass"], **norm["states"])


def replay(folder):
    models, groups = load(folder)
    return [summarize(split, model, cases) for split, rows in groups.items()
            for model, cases in zip(models, zip(*rows))]


def write(rows, output):
    with output.open("x", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh CSV file")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write(replay(HERE), args.output)
