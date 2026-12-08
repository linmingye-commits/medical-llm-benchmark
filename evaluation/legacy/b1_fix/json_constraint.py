"""Finite-state token mask for a fixed ordered JSON integer-score object.
Only syntax, canonical segment IDs and integer range 0..100 are constrained.
Every integer score remains available at every segment; no gold information used.
No external dependency beyond the already used tokenizer/Transformers."""
class FixedScoreObject:
 def __init__(self,tokenizer,display_ids,eos_ids):
  self.ids=list(map(str,display_ids));self.literals=[('{"'if i==0 else ',"')+k+'":'for i,k in enumerate(self.ids)];self.eos=list(eos_ids);self.allowed_chars=set('{}":,0123456789');self.text={}
  for token,idx in tokenizer.get_vocab().items():
   if token and set(token)<=self.allowed_chars:
    s=tokenizer.decode([idx],skip_special_tokens=False,clean_up_tokenization_spaces=False)
    if s and set(s)<=self.allowed_chars:self.text[idx]=s
  self.values={str(i)for i in range(101)};self.prefixes={s[:j]for s in self.values for j in range(1,len(s)+1)};self.allowed_cache={};self.states={():('literal',0,0)}
 def char(self,state,ch):
  mode,slot,p=state
  if mode=='done':return None
  if mode=='literal':
   literal=self.literals[slot]
   if ch!=literal[p]:return None
   return ('number',slot,'')if p+1==len(literal)else('literal',slot,p+1)
  # number state: values are canonical integer strings, no leading zeros.
  if ch.isdigit() and p+ch in self.prefixes:return ('number',slot,p+ch)
  if p not in self.values:return None
  if slot==len(self.ids)-1:return ('done',slot,0)if ch=='}'else None
  return self.char(('literal',slot+1,0),ch)
 def transition(self,state,token_id):
  if token_id not in self.text:return None
  for ch in self.text[token_id]:
   state=self.char(state,ch)
   if state is None:return None
  return state
 def allowed(self,state):
  if state[0]=='done':return self.eos
  if state not in self.allowed_cache:
   self.allowed_cache[state]=[i for i in self.text if self.transition(state,i)is not None]
   if not self.allowed_cache[state]:raise RuntimeError('Constraint grammar dead end '+str(state))
  return self.allowed_cache[state]
 def state_for(self,tokens):
  tokens=tuple(tokens)
  if tokens not in self.states:
   parent=self.state_for(tokens[:-1]);state=self.transition(parent,tokens[-1])
   if state is None:raise RuntimeError('Generated prefix violates fixed JSON grammar')
   self.states[tokens]=state
  return self.states[tokens]
 def callback(self,input_length):
  def fn(batch_id,input_ids):return self.allowed(self.state_for(input_ids[input_length:].tolist()))
  return fn
 def validate_encoded(self,tokenizer,text):
  ids=tokenizer.encode(text,add_special_tokens=False);state=('literal',0,0)
  for token in ids:
   assert token in self.allowed(state),(text,token,state);state=self.transition(state,token)
  assert state[0]=='done';assert self.allowed(state)==self.eos
