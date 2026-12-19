"""Draw the split comparison from replay.py output using only the standard library."""
import json
import sys
from pathlib import Path

def render(source):
    runs = json.loads(source.read_text())['runs']
    table = {(r['summary']['split'], r['summary']['model']): r for r in runs}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1170 630" width="1170" height="630">',
           '<title>Qwen2.5-Instruct on MEDEC-MS paired cases</title>',
           '<rect width="1170" height="630" fill="#f4f7fb"/>',
           '<g font-family="Arial, Helvetica, sans-serif" fill="#16304b">']
    def text(x,y,label,size=16,bold=400,anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" text-anchor="{anchor}">{label}</text>')
    text(32,48,'Qwen2.5-Instruct on MEDEC-MS',30,700)
    text(32,81,'72B ranked last on localization and first on both paired measures in each split.',20)
    splits = [('validation','Validation · 256','#7d889a'),('test','Test · 269','#1261b5'),('train','Train · 960','#00796b')]
    for i,(_,name,color) in enumerate(splits):
        x = 36 + 200*i
        svg.append(f'<circle cx="{x}" cy="115" r="6" fill="{color}"/>')
        text(x+14,121,name)
    text(1130,121,'Points show rates. Lines show 95% bootstrap intervals.',15,400,'end')
    for j,(key,title) in enumerate([('localization','A2   /   Localization'),('BCR','A2   /   Both correct'),('PSR','B1-fix   /   Paired separation')]):
        x = 25+376*j
        svg.append(f'<rect x="{x}" y="143" width="365" height="438" rx="12" fill="white"/>')
        text(x+18,178,title,19,700)
        for tick in range(0,81,20):
            u=x+61+tick*2.88
            svg.append(f'<path d="M{u} 201 v335" stroke="#e1e7ed"/>')
            text(u,561,f'{tick}%',13,400,'middle')
        for i,m in enumerate(['7B','14B','32B','72B']):
            y=219+i*85
            text(x+12,y+25,m,16,700)
            for h,(s,_,color) in enumerate(splits):
                r=table[s,m]
                val=r['summary'][key]
                a,b=r['ci95'][key]
                v=y+h*21
                svg.append(f'<path d="M{x+61+a*288} {v} H{x+61+b*288}" stroke="{color}" stroke-width="3"/>')
                svg.append(f'<circle cx="{x+61+val*288}" cy="{v}" r="5" fill="{color}"/>')
                text(x+351,v+5,f'{val:.1%}',14,700 if h==1 else 400,'end')
    text(32,612,'Each case has two independent presentations. Test is the primary replication. Train is supplementary.',16)
    return '\n'.join(svg+['</g></svg>',''])

if __name__ == '__main__':
    with Path(sys.argv[2]).open('x', encoding='utf8') as f:
        f.write(render(Path(sys.argv[1])))
