"""Run the constrained GPT Responses protocol on frozen, blinded A and B1 inputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

# Set these outside the repository in the calling shell. Keep placeholders here.
# export OPENAI_BASE_URL='<trusted HTTPS gateway base ending in /v1>'
# export OPENAI_API_KEY='<your private API key>'

ROOT = Path(__file__).resolve().parents[1]
TRACKS = ("a", "b1")


def payload(model, track, user, ids):
    """Only the original user string and the allowed numbering enter the request."""
    offset = int(track == "b1")
    if track not in TRACKS or not ids or list(ids) != list(range(offset, len(ids) + offset)):
        raise ValueError("Unexpected segment numbering")
    if track == "a":
        grammar = "(" + "|".join(map(str, ids)) + "|NONE)"
    else:
        grammar = r"\{" + ",".join(f'"{i}":(100|[1-9][0-9]|[0-9])' for i in ids) + r"\}"
    tool = dict(type="custom", name="answer")
    fmt = dict(type="grammar", syntax="regex", definition=grammar)
    return dict(model=model, input=user, reasoning={"effort": "low"},
                max_output_tokens=4096, parallel_tool_calls=False, store=False,
                tools=[dict(tool, format=fmt)], tool_choice=tool)


def parse_response(data, model):
    if data.get("model") != model:
        raise RuntimeError("Returned model differs from request")
    status = data.get("status")
    if status not in ("completed", "incomplete"):
        raise RuntimeError("No final model response")
    calls = [o["input"] for o in data["output"]
             if o["type"] == "custom_tool_call" and o["name"] == "answer"]
    raw = calls[0] if len(calls) == 1 else ""
    if not isinstance(raw, str) or not re.fullmatch(r'[0-9NONE{}":,\s]*', raw):
        raise RuntimeError("Unexpected tool content")
    if status == "completed":
        return raw, "stop"
    reason = (data.get("incomplete_details") or {}).get("reason")
    return raw, "length" if reason == "max_output_tokens" else "error"


def post(endpoint, key, body):
    """One HTTPS request. Never follow redirects or print response bodies."""
    conn = http.client.HTTPSConnection(endpoint.hostname, endpoint.port, timeout=150)
    try:
        headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
        conn.request("POST", endpoint.path + "/responses", body, headers)
        res = conn.getresponse()
        if res.status == 200:
            return 200, 0, json.load(res)
        delay = res.getheader("Retry-After", "")
        return res.status, int(delay) if delay.isdigit() else 0, None
    finally:
        conn.close()


def generate(model, track, user, ids):
    """Also compatible with mederr525/rebuild.py --adapter."""
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    try:
        url = urlsplit(os.environ.get("OPENAI_BASE_URL", "").strip().rstrip("/"))
        valid = (url.scheme == "https" and url.hostname and url.username is None
                 and not url.query and not url.fragment and url.path.endswith("/v1")
                 and url.port != 0)
    except ValueError:
        valid = False
    if not valid or not key or "\n" in key or "\r" in key:
        raise ValueError("Set OPENAI_BASE_URL (HTTPS base ending in /v1) and OPENAI_API_KEY")
    body = json.dumps(payload(model, track, user, ids)).encode()
    for attempt in range(5):
        try:
            status, delay, data = post(url, key, body)
        except (OSError, http.client.HTTPException):
            status, delay = 0, 0
        except ValueError:
            raise RuntimeError("Invalid response encoding or JSON") from None
        if status == 200:
            try:
                return parse_response(data, model)
            except (KeyError, TypeError, AttributeError):
                raise RuntimeError("Unexpected response structure") from None
        if attempt == 4 or status not in (0, 408, 429, 500, 502, 503, 504):
            reason = f"HTTP {status}" if status else "Transport failure"
            raise RuntimeError(reason + ". Resume the same run after resolving the issue.")
        time.sleep(max(delay, 2 ** (attempt + 1)))


def load_tasks(split):
    """Read only checksummed prompt files. No labels or upstream CSVs are needed."""
    extra = split == "new525"
    base = ROOT / ("mederr525" if extra else "data/MEDEC-MS-Paired")
    spec = json.loads((base / "manifest.json").read_text())
    hashes = spec if extra else spec["sha256"]
    expected = 1050 if extra else spec["splits"][split]["requests_per_track"]
    tasks = {}
    for track in TRACKS:
        name = f"{'jobs' if extra else split}/{track}.jsonl"
        path = (base / "local" if extra else base) / name
        if extra and not path.is_file():
            raise ValueError("First run python3 rebuild.py --prepare inside mederr525/")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != hashes[name]:
            raise ValueError("Prompt checksum mismatch")
        jobs = tasks[track] = {}
        for line in data.splitlines():
            q = json.loads(line)
            rid, user = q["request_id"], q["user"]
            ids = [int(i) for i in re.findall(r"^([0-9]+) ", user.split("\n\n")[-1], re.M)]
            start = int(track == "b1")
            if (set(q) != {"user", "request_id"} or rid in jobs or len(ids) < 2
                    or ids != list(range(start, start + len(ids)))):
                raise ValueError("Unexpected prompt format or duplicate ID")
            jobs[rid] = (user, ids)
        if len(jobs) != expected:
            raise ValueError("Incomplete prompt set")
    return tasks


def run(args, tasks, out):
    from evaluation.submission import read_run

    config = dict(model=args.model, split=args.split, a="constrained", b1="constrained",
                  adapter_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    meta = out / "run.json"
    if meta.exists():
        if json.loads(meta.read_text()) != config:
            raise ValueError("Run configuration changed. Choose a new --run name.")
    elif out.exists() and any(out.iterdir()):
        raise ValueError("Unrecognized output directory")
    pending = []
    for track, jobs in tasks.items():
        path = out / (track + ".jsonl")
        done = set()
        if path.exists() and path.stat().st_size:
            data = path.read_bytes()
            if not data.endswith(b"\n"):
                raise ValueError("Check interrupted final line before resuming")
            done = {json.loads(line)["request_id"] for line in data.splitlines()}
            if not done <= jobs.keys():
                raise ValueError("Unknown saved request ID")
            identity, _ = read_run(path, {rid: jobs[rid] for rid in done}, track)
            if identity != (args.model, "constrained"):
                raise ValueError("Saved model or protocol mismatch")
        print(track, len(done), "saved,", len(jobs) - len(done), "remaining")
        pending.extend((i, track, rid) for i, rid in enumerate(jobs) if rid not in done)
    if not args.execute or not pending:
        return
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not meta.exists():
        with meta.open("x", encoding="utf8") as f:
            json.dump(config, f, indent=2)
    # Interleave tracks for a small smoke run. Only the main thread writes JSONL.
    batch = sorted(pending)[:args.limit]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for start in range(0, len(batch), args.workers):
            futures = {pool.submit(generate, args.model, t, *tasks[t][rid]): (t, rid)
                       for _, t, rid in batch[start:start + args.workers]}
            failure = None
            for future in as_completed(futures):
                track, rid = futures[future]
                try:
                    raw, reason = future.result()
                except (RuntimeError, ValueError) as exc:
                    failure = exc
                    continue
                row = dict(request_id=rid, model=args.model, protocol="constrained",
                           raw_output=raw, finish_reason=reason)
                with (out / (track + ".jsonl")).open("a", encoding="utf8") as f:
                    print(json.dumps(row), file=f)
                if reason == "error":
                    failure = RuntimeError("Recorded an incomplete response. Check the provider.")
            if failure:
                raise failure
            count = min(start + args.workers, len(batch))
            if count % 50 < args.workers or count == len(batch):
                print("Saved", count, "of", len(batch), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True)
    p.add_argument("--split", required=True, choices=["test", "train", "validation", "new525"])
    p.add_argument("--run", required=True, help="Name under local/runs, one writer per run")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--limit", type=int, help="Maximum new requests across both tracks")
    p.add_argument("--execute", action="store_true", help="Enable billable API calls")
    a = p.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", a.run) or not a.model.strip() or not a.model.isprintable():
        p.error("Use a printable model ID and letters, digits, _ or - for --run")
    if not 1 <= a.workers <= 32 or (a.limit is not None and a.limit < 1):
        p.error("Use 1 to 32 workers and a positive limit")
    sys.path.insert(0, str(ROOT))
    os.umask(0o077)
    run(a, load_tasks(a.split), ROOT / "local" / "runs" / a.run / a.split)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as exc:
        raise SystemExit(str(exc)) from None
