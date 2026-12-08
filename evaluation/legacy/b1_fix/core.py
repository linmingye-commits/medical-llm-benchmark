import json,hashlib,collections
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def hs(x):return hashlib.sha256(x.encode()).hexdigest()
def read(p):return [json.loads(l)for l in Path(p).read_text().splitlines()if l.strip()]
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2));tmp.replace(p)
class ObjectPairs(list):pass
def parse(raw,t,eos):
 reasons=[];a=None;complete=False;missing=[];extra=[];duplicate=[];vals=[];keys=[];expected=list(map(str,t['display_ids']));kind=t['output_format']
 try:a=json.loads(raw,object_pairs_hook=ObjectPairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError('nonstandard_json_constant')));complete=True
 except (ValueError,TypeError):reasons.append('invalid_json')
 if complete:
  if kind=='object':
   if not isinstance(a,ObjectPairs):reasons.append('expected_object')
   else:
    keys=[k for k,v in a];vals=[v for k,v in a];duplicate=[k for k,n in collections.Counter(keys).items()if n>1];missing=[k for k in expected if k not in keys];extra=[k for k in keys if k not in expected]
    if duplicate:reasons.append('duplicate_ids')
    if missing:reasons.append('missing_ids')
    if extra:reasons.append('extra_ids')
  else:
   if type(a)is not list:reasons.append('expected_array')
   else:
    vals=a
    if len(a)!=len(expected):reasons.append('array_length_mismatch')
  if vals and any(type(v)is not int for v in vals):reasons.append('non_integer_score')
  if vals and any(type(v)is int and not 0<=v<=100 for v in vals):reasons.append('out_of_range_score')
 schema=complete and not reasons
 aligned=None
 if schema:
  aligned=[dict(a)[k]for k in expected]if kind=='object'else list(a)
  assert len(aligned)==len(t['sentence_ids'])
 if not eos:reasons.append('missing_eos')
 return dict(json_complete=complete,schema_valid=schema,valid=schema and eos,scores=aligned,invalid_reasons=reasons,missing_ids=missing,extra_ids=extra,duplicate_ids=duplicate,observed_length=len(a)if isinstance(a,list)else None,expected_length=len(expected),complete_structure_without_eos=schema and not eos)
def validate(root):
 m=json.loads((root/'input_manifest.json').read_text())
 for n,h in m.items():
  if sha(root/n)!=h:raise ValueError('Input hash mismatch '+n)
 return m
def check_parser():
 t=dict(output_format='object',display_ids=[0,1],sentence_ids=[0,1])
 assert parse('{"0":0,"1":100}',t,True)['valid']
 for raw,reason in [('{"0":0,"0":10,"1":100}','duplicate_ids'),('{"1":50}','missing_ids'),('{"0":0,"1":100,"2":0}','extra_ids'),('{"0":true,"1":5}','non_integer_score'),('{"0":0.0,"1":5}','non_integer_score'),('{"0":"0","1":5}','non_integer_score'),('{"0":-1,"1":5}','out_of_range_score'),('{"0":NaN,"1":5}','invalid_json')]:assert reason in parse(raw,t,True)['invalid_reasons'],raw
 assert not parse('{"0":0,"1":100}',t,False)['valid']
 t.update(output_format='array');assert parse('[0,100]',t,True)['valid'];assert not parse('[0]',t,True)['valid']
