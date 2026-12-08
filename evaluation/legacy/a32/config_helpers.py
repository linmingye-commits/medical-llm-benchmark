"""Validate config and expose the values actually passed to torch/Transformers."""
def settings_from_config(c):
    required=['dtype','seed','max_new_tokens','do_sample','num_beams','repetition_penalty','attention','batch_size','truncation']
    missing=[k for k in required if k not in c]
    if missing:raise ValueError(('missing_run_settings',missing))
    if c['dtype']not in ['bfloat16','float16','float32']:raise ValueError(('unsupported_dtype',c['dtype']))
    if c['batch_size']!=1:raise ValueError('This independent-context runner supports batch_size=1 only')
    if c['truncation']is not False:raise ValueError('Experiment A forbids truncating cases')
    if type(c['do_sample'])is not bool:raise ValueError('do_sample must be boolean')
    if type(c['seed'])is not int or type(c['max_new_tokens'])is not int or c['max_new_tokens']<1:raise ValueError('Invalid seed or generation length')
    if type(c['num_beams'])is not int or c['num_beams']<1:raise ValueError('Invalid num_beams')
    if float(c['repetition_penalty'])<=0:raise ValueError('Invalid repetition_penalty')
    return dict(dtype=c['dtype'],seed=c['seed'],max_new_tokens=c['max_new_tokens'],do_sample=c['do_sample'],num_beams=c['num_beams'],repetition_penalty=float(c['repetition_penalty']),attention=c['attention'],batch_size=c['batch_size'],truncation=c['truncation'])
