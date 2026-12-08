import json,time,os
def recover_records(path):
    if not path.exists():return []
    data=path.read_bytes();lines=data.splitlines(keepends=True);records=[];offset=0
    for i,line in enumerate(lines):
        try:records.append(json.loads(line))
        except (json.JSONDecodeError,UnicodeDecodeError):
            if i!=len(lines)-1:raise ValueError(f'Corrupt non-final JSONL record in {path}')
            quarantine=path.with_name(path.name+'.interrupted_tail_'+str(time.time_ns())+'.bin');quarantine.write_bytes(line)
            with path.open('r+b')as f:f.truncate(offset)
            break
        offset+=len(line)
    if records and path.stat().st_size and not path.read_bytes().endswith(b'\n'):
        with path.open('ab')as f:f.write(b'\n');f.flush();os.fsync(f.fileno())
    return records
