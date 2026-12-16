"""A2: legal A answers only. No answer keys enter the decoding callback."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path

from evaluation.submission import ROOT, catalog, evaluate, frozen

CAP = 16
REVISIONS = {
    '7b': 'a09a35458c702b33eeacc393d103063234e8bc28',
    '14b': 'cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8',
    '32b': '5ede1c97bbab6ce5cda5812749b4c0bdf79b18dd',
    '72b': '495f39366efef23836d0cfae4fbe635880d2be31',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Answers:
    def __init__(self, tok, ids, stops):
        if not ids or ids != list(range(len(ids))) or not stops:
            raise ValueError('Expected zero-based IDs and EOS')
        self.next_ids = {}
        self.labels = {}
        self.stops = set(stops)
        for label in ['NONE', *map(str, ids)]:
            seq = tuple(tok.encode(label, add_special_tokens=False))
            if (not seq or len(seq)+1 > CAP or self.stops.intersection(seq)
                    or seq in self.labels or tok.decode(list(seq), skip_special_tokens=False,
                    clean_up_tokenization_spaces=False) != label):
                raise ValueError('Ambiguous or unsupported tokenizer encoding')
            self.labels[seq] = label
            for i, token in enumerate(seq):
                self.next_ids.setdefault(seq[:i], set()).add(token)
            # 1 can finish here or continue as 10, 11, ... where legal.
            self.next_ids.setdefault(seq, set()).update(stops)

    def callback(self, n):
        def allowed(batch_id, input_ids):
            if batch_id != 0:
                raise ValueError('A2 requires batch size one')
            prefix = tuple(input_ids[n:].tolist())
            return sorted(self.next_ids[prefix])
        return allowed

    def answer(self, tokens):
        if not tokens or tokens[-1] not in self.stops or tuple(tokens[:-1]) not in self.labels:
            raise ValueError('Invalid A2 sequence or missing EOS')
        return self.labels[tuple(tokens[:-1])]


def inputs(path):
    checks = json.loads((ROOT/'data/frozen_checksums.json').read_text())['sha256']
    smoke = frozen(path/'smoke.jsonl', checks['smoke.jsonl'])
    index = catalog(path)
    def blind(t):
        return {k:t[k] for k in ('user','sentence_ids')}
    return index, {x['request_id']:blind(x) for x in smoke}, {
        k:blind(t) for k,(t,_) in sorted(index['a'].items())}


def save(path, obj):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, sort_keys=True, indent=2)+'\n')
    tmp.replace(path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--a-dir', type=Path, default=Path('local/data_a7'))
    p.add_argument('--size', choices=REVISIONS, required=True)
    p.add_argument('--weights', type=Path)
    p.add_argument('--output', type=Path)
    p.add_argument('--stage', choices=['check','smoke','formal'], default='check')
    p.add_argument('--resume', action='store_true')
    args = p.parse_args()
    index, smoke, tasks = inputs(args.a_dir)
    print('Verified frozen A tasks:', len(tasks), 'training smoke:', len(smoke))
    if args.stage == 'check':
        return
    if not args.weights or not args.output or not os.getenv('SLURM_JOB_ID'):
        p.error('GPU stages require Slurm, --weights and a dedicated --output')
    weights = args.weights
    rev = REVISIONS[args.size]
    receipts = [weights/f for f in ('download_complete.json','integrity_receipt.json')
                if (weights/f).is_file()]
    if not receipts and weights.name != rev:
        raise ValueError('Supply pinned revision directory or verified download receipt')
    for f in receipts:
        receipt = json.loads(f.read_text())
        if receipt['revision'] != rev or receipt['status'] not in ('PASS','COMPLETE_VERIFIED'):
            raise ValueError('Weight receipt mismatch')
    manifest = weights/'model.safetensors.index.json'
    shards = set(json.loads(manifest.read_text())['weight_map'].values())
    if not shards or not all((weights/f).is_file() and (weights/f).stat().st_size for f in shards):
        raise ValueError('Missing weight shard')
    out = args.output
    if args.resume:
        if not (out/'settings.json').is_file():
            p.error('Resume requires a previous A2 run')
    else:
        out.mkdir(parents=True, exist_ok=False)
    lock = (out/'runner.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    import torch
    import transformers
    import accelerate
    from transformers import AutoTokenizer, AutoModelForCausalLM, GenerationConfig
    cards = 2 if args.size == '72b' else 1
    if torch.cuda.device_count()!=cards or not torch.cuda.is_bf16_supported():
        raise RuntimeError('Check visible GPUs and BF16 support')
    if torch.__version__!='2.2.0+cu121' or transformers.__version__!='4.46.3':
        raise RuntimeError('Use historical PyTorch and Transformers versions')
    torch.manual_seed(20261128)
    torch.cuda.manual_seed_all(20261128)
    torch.set_num_threads(4)
    tok = AutoTokenizer.from_pretrained(weights, local_files_only=True)
    template = digest(tok.chat_template.encode())
    if template != 'cd8e9439f0570856fd70470bf8889ebd8b5d1107207f67a5efb46e342330527f':
        raise ValueError('Unexpected template. Check Instruct weights.')
    config = json.loads((weights/'config.json').read_text())
    if (config['hidden_size'],config['num_hidden_layers']) != {
            '7b':(3584,28),'14b':(5120,48),'32b':(5120,64),'72b':(8192,80)}[args.size]:
        raise ValueError('Wrong model size')
    model = AutoModelForCausalLM.from_pretrained(weights, local_files_only=True,
        torch_dtype=torch.bfloat16, attn_implementation='sdpa', low_cpu_mem_usage=True,
        device_map={'':0} if cards==1 else 'balanced').eval().requires_grad_(False)
    if (not all(v.is_cuda and v.dtype==torch.bfloat16 for v in model.parameters())
            or {v.device.index for v in model.parameters()} != set(range(cards))
            or model.config._attn_implementation!='sdpa'):
        raise RuntimeError('Unexpected device placement, attention or precision')
    dev = model.get_input_embeddings().weight.device
    eos = model.generation_config.eos_token_id
    stops = eos if isinstance(eos,list) else [eos]
    if tok.eos_token_id not in stops:
        raise ValueError('EOS mismatch')
    gc = GenerationConfig(do_sample=False, num_beams=1, max_new_tokens=CAP,
        repetition_penalty=1., eos_token_id=eos, pad_token_id=tok.pad_token_id, use_cache=True)
    name = 'Qwen/Qwen2.5-'+args.size.upper()+'-Instruct'
    grammars = {}
    encoded = {}
    for key, task in {**smoke,**tasks}.items():
        ids = tuple(task['sentence_ids'])
        if ids not in grammars:
            grammars[ids] = Answers(tok, list(ids), stops)
        prompt = tok.apply_chat_template([dict(role='user',content=task['user'])],
                                         tokenize=False,add_generation_prompt=True)
        seq = tok.encode(prompt, add_special_tokens=False, truncation=False)
        if (len(seq)+CAP>model.config.max_position_embeddings or
                tok.decode(seq,clean_up_tokenization_spaces=False)!=prompt):
            raise ValueError('Input too long or altered')
        encoded[key] = (seq, grammars[ids])
    settings = dict(model=name,revision=rev,protocol='A2',template=template,
        seed=20261128,dtype='bfloat16',attention='sdpa',batch=1,greedy=True,
        cap=CAP,stops=stops,torch=str(torch.__version__),transformers=transformers.__version__,
        accelerate=accelerate.__version__,runner=digest(Path(__file__).read_bytes()),
        inputs=digest(json.dumps([smoke,tasks],sort_keys=True).encode()),
        tokenizer=digest(tok.backend_tokenizer.to_str().encode()),
        weights_index=digest(manifest.read_bytes()),devices=model.hf_device_map,
        gpu=[torch.cuda.get_device_name(i) for i in range(cards)])
    settings = json.loads(json.dumps(settings))
    if args.resume and json.loads((out/'settings.json').read_text())!=settings:
        raise ValueError('Resume fingerprint changed')
    if not args.resume:
        save(out/'settings.json',settings)
    ledger = out/'records'
    ledger.mkdir(exist_ok=True)

    @torch.inference_mode()
    def run(key):
        seq, grammar = encoded[key]
        path = ledger/(key+'.json')
        if path.exists():
            record = json.loads(path.read_text())
            if record['request_id'] != key:
                raise ValueError('Resume ID mismatch')
            tokens = record['tokens']
        else:
            x = torch.tensor([seq],device=dev)
            y = model.generate(input_ids=x,attention_mask=torch.ones_like(x),generation_config=gc,
                               prefix_allowed_tokens_fn=grammar.callback(len(seq)))
            tokens = y[0,len(seq):].tolist()
            grammar.answer(tokens)
            save(path,dict(request_id=key,tokens=tokens,job=os.environ['SLURM_JOB_ID']))
        return dict(model=name,protocol='constrained',request_id=key,
                    raw_output=grammar.answer(tokens),finish_reason='stop')

    save(out/'smoke.json',[run(k) for k in smoke])
    print('Smoke passed. Longest input:',max(len(x[0]) for x in encoded.values()),flush=True)
    if args.stage=='smoke':
        return
    results = []
    for key in tasks:
        results.append(run(key))
        if len(results)%32==0:
            print(len(results),'of',len(tasks),flush=True)
    data = ''.join(json.dumps(r)+'\n' for r in results)
    pred = out/'a.jsonl'
    if pred.exists() and pred.read_text()!=data:
        raise ValueError('Existing submission differs')
    if not pred.exists():
        tmp = out/'a.partial'
        tmp.write_text(data)
        tmp.replace(pred)
    report, _ = evaluate(index, {'a':pred})
    if report['a']['strict']['invalid'] or report['a']['strict']!=report['a']['first_line']:
        raise ValueError('Constraint check failed')
    save(out/'verified.json',dict(report=report,peak_GiB=[
        torch.cuda.max_memory_allocated(i)/2**30 for i in range(cards)]))
    print('Verified 512 A2 outputs')


if __name__ == '__main__':
    main()
