"""Reconstruct and optionally run only the frozen MedErrBench supplement."""
import hashlib,json,sys,tempfile
from pathlib import Path
import build_cn,build_en
if not __debug__:raise RuntimeError('Run without -O')
def build(src,ms,out):
    with tempfile.TemporaryDirectory() as temp:
        cn=Path(temp)/'cn'
        en=Path(temp)/'en'
        build_cn.build(src,cn)
        build_en.run(src,ms,en)
        keys=[]
        jobs={'a':{},'b1':{}}
        for lang,d in [('CN',cn),('EN',en)]:
            for line in json.loads((d/'keys.json').read_text()):
                keys.append([lang,*line])
            for k in jobs:
                paths=[d/'jobs'/f'{k}.jsonl'] if lang=='CN' else sorted((d/'blind').glob(f'*/{k}.jsonl'))
                for path in paths:
                    for row in path.read_text().splitlines():
                        q=json.loads(row)
                        jobs[k][q['request_id']]=q
        data={'private/keys.json':json.dumps(keys)}
        for k,items in jobs.items():
            data[f'jobs/{k}.jsonl']=''.join(json.dumps(items[i],ensure_ascii=False)+'\n' for i in sorted(items))
        assert {k:hashlib.sha256(v.encode()).hexdigest() for k,v in data.items()}==json.loads(Path('manifest.json').read_text())
        out.mkdir(exist_ok=False,parents=True)
        for path,text in data.items():
            f=out/path
            f.parent.mkdir(exist_ok=True)
            f.write_bytes(text.encode())
        for lang,d in [('cn',cn),('en',en)]:
            (out/(lang+'_audit.json')).write_bytes((d/'audit.json').read_bytes())
        print('PASS: 525 frozen pairs, exact request and key hashes')


import argparse
import importlib.util

import re
import os
import http.client
from urllib.parse import urlsplit
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import shutil
import subprocess
from evaluation.submission import read_run, PROTOCOLS
from supplement import inputs, read

SOURCES = (
    'https://raw.githubusercontent.com/congboma/MedErrBench/754c2e083b794f2922f002b893bc2e8890feb16d/datasets/',
    'https://raw.githubusercontent.com/abachaa/MEDEC/e9173f861b39706946b6a127394992c00535b1e3/MEDEC-MS/',
)
LOCAL = Path('local')


def prepare():
    if not LOCAL.exists():
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            src = Path(tmp)
            pins = json.loads(Path('cn.json').read_text()) | json.loads(Path('en.json').read_text())

            def fetch(name):
                url = SOURCES[int(name.startswith('MEDEC'))] + name
                print('Fetching', name, flush=True)
                if shutil.which('curl'):
                    data = subprocess.check_output([
                        'curl', '-q', '-fsS', '--retry', '2', '--max-time', '100', url])
                else:
                    with urlopen(url, timeout=90) as response:
                        data = response.read()
                if hashlib.sha256(data).hexdigest() != pins[name]:
                    raise ValueError('Unexpected source version: ' + name)
                path = src / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(data)

            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(fetch, pins))
            build(src, src, src / 'ready')
            if LOCAL.exists():
                raise FileExistsError(LOCAL)
            (src / 'ready').rename(LOCAL)
    read('private/keys.json')
    tasks = {t: inputs('new525', t)[2] for t in ('a', 'b1')}
    print('Verified local/jobs: 1050 A + 1050 B1. No MEDEC-MS inference.')
    return tasks


def chat(model, track, user, ids):
    """One free-format Chat Completions request, no redirects or automatic retries."""
    endpoint = urlsplit(os.environ['CHAT_COMPLETIONS_URL'])
    if (endpoint.scheme != 'https' or not endpoint.hostname or endpoint.username
            or endpoint.query or endpoint.fragment or not endpoint.path.endswith('/chat/completions')):
        raise ValueError('Use a trusted full HTTPS /chat/completions endpoint')
    body = json.dumps(dict(model=model, messages=[dict(role='user', content=user)]))
    conn = http.client.HTTPSConnection(endpoint.hostname, endpoint.port, timeout=240)
    try:
        headers = {'Authorization': 'Bearer ' + os.environ['CHAT_API_KEY'],
                   'Content-Type': 'application/json'}
        conn.request('POST', endpoint.path, body, headers)
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f'HTTP {response.status}. Request not saved.')
        choice = json.load(response)['choices'][0]
        return choice['message']['content'], choice['finish_reason']
    finally:
        conn.close()


def run(args, tasks):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', args.run):
        raise ValueError('Use letters, digits, _ or - for the run name')
    adapter = args.adapter
    config = dict(model=args.model, a=args.a, b1=args.b1,
                  adapter_sha256=hashlib.sha256(adapter.read_bytes()).hexdigest() if adapter else None,
                  endpoint_hash=None if adapter else hashlib.sha256(
                      os.environ['CHAT_COMPLETIONS_URL'].encode()).hexdigest(),
                  manifest=json.loads(Path('manifest.json').read_text()))
    out = LOCAL / 'runs' / args.run
    out.mkdir(parents=True, exist_ok=True)
    meta = out / 'run.json'
    if not meta.exists() and not any(out.iterdir()):
        with meta.open('x') as f:
            json.dump(config, f, indent=2)
    if json.loads(meta.read_text()) != config:
        raise ValueError('Run configuration changed. Choose another --run name.')
    pending = []
    for track, jobs in tasks.items():
        path = out / (track + '.jsonl')
        done = set()
        if path.exists() and path.stat().st_size:
            data = path.read_bytes()
            if not data.endswith(b'\n'):
                raise ValueError('Check interrupted last line in ' + str(path))
            done = {json.loads(line)['request_id'] for line in data.splitlines()}
            identity, _ = read_run(path, {i: jobs[i] for i in done}, track)
            if identity != (args.model, config[track]):
                raise ValueError('Wrong submission identity')
        pending.extend((track, i, q) for i, q in jobs.items() if i not in done)
    print(len(pending), 'remaining in', out)
    if not pending or not args.execute:
        return
    generate = chat
    if adapter:
        spec = importlib.util.spec_from_file_location('team_adapter', adapter)
        mod = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(adapter.resolve().parent))
        spec.loader.exec_module(mod)
        generate = mod.generate
    for n, (track, rid, q) in enumerate(pending[:args.limit], 1):
        ids = q['sentence_ids' if track == 'a' else 'display_ids']
        raw, reason = generate(args.model, track, q['user'], ids)
        if not isinstance(raw, str) or reason not in ('stop', 'length', 'error'):
            raise ValueError('Expected a text response and stop, length or error')
        row = dict(request_id=rid, model=args.model, protocol=config[track],
                   raw_output=raw, finish_reason=reason)
        with (out / (track + '.jsonl')).open('a', encoding='utf8') as f:
            print(json.dumps(row, ensure_ascii=False), file=f)
        if n % 50 == 0 or n == min(args.limit, len(pending)):
            print('Saved', n, flush=True)
        if reason == 'error':
            raise RuntimeError('Recorded error. Inspect provider before resuming.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('offline', nargs='*', help='Legacy: DATASETS MEDEC_MS NEW_OUTPUT')
    p.add_argument('--prepare', action='store_true', help='Build or verify local/jobs')
    p.add_argument('--run', help='Unique run name under local/runs')
    source = p.add_mutually_exclusive_group()
    source.add_argument('--chat', action='store_true', help='Free format via CHAT_COMPLETIONS_URL and CHAT_API_KEY')
    source.add_argument('--adapter', type=Path, help='Trusted Python file with generate()')
    p.add_argument('--model')
    for task in ('a', 'b1'):
        p.add_argument('--' + task, choices=sorted(PROTOCOLS[task]))
    p.add_argument('--execute', action='store_true', help='Enable API calls')
    p.add_argument('--limit', type=int, default=2100)
    args = p.parse_args()
    if args.offline:
        if len(sys.argv) != 4 or len(args.offline) != 3:
            p.error('Use three offline paths alone')
        return build(*map(Path, args.offline))
    if args.run:
        if args.chat and (args.a, args.b1) != ('free', 'free'):
            p.error('--chat requires --a free --b1 free')
        if not ((args.chat or (args.adapter and args.adapter.is_file())) and args.model and
                args.model.strip() and args.model.isprintable() and args.a and
                args.b1 and args.limit > 0):
            p.error('Specify --adapter FILE.py --model MODEL --a MODE --b1 MODE and positive limit')
        return run(args, prepare())
    if not args.prepare or args.execute:
        p.error('Specify --prepare or --run NAME')
    prepare()


if __name__ == '__main__':
    main()
