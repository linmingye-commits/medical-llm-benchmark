"""Draw small, dependency-free SVG summaries from the audited point estimates."""
from pathlib import Path
import argparse
import html
import json

ROOT = Path(__file__).resolve().parents[1]


def bar_chart(title, labels, series, maximum=100):
    colors = ['#235789', '#c45432']
    width, height = 920, 160 + 84 * len(labels)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="26" y="34" font-family="sans-serif" font-size="21">{html.escape(title)}</text>']
    for j, (name, _) in enumerate(series):
        parts.append(f'<rect x="{26+j*210}" y="54" width="16" height="16" fill="{colors[j]}"/>')
        parts.append(f'<text x="{50+j*210}" y="68" font-family="sans-serif" font-size="14">{html.escape(name)}</text>')
    for i, label in enumerate(labels):
        y = 112 + i * 84
        parts.append(f'<text x="26" y="{y+15}" font-family="sans-serif" font-size="14">{html.escape(label)}</text>')
        for j, (_, values) in enumerate(series):
            value = values[i]
            parts.append(f'<rect x="296" y="{y+j*25}" width="{max(0,value)/maximum*500:.4f}" height="19" fill="{colors[j]}"/>')
            parts.append(f'<text x="{304+max(0,value)/maximum*500:.4f}" y="{y+j*25+15}" font-family="sans-serif" font-size="13">{value:.2f}%</text>')
    parts.append('<text x="26" y="'+str(height-20)+'" font-family="sans-serif" font-size="12">Source: reviewed numeric records; A first-line is a post-hoc endpoint. No new inference.</text></svg>')
    return '\n'.join(parts)+'\n'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, default=ROOT/'local/figures')
    a = p.parse_args()
    if a.output.resolve().is_relative_to((ROOT/'figures').resolve()):
        raise ValueError('Use local/ for regenerated figures; do not overwrite archived figures')
    a.output.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT/'results/summaries/point_estimates.json').read_text())
    series = []
    for m in ['7b', '32b']:
        d = data['A']['first_line'][m]
        series.append((f'Qwen2.5-{m.upper()}-Instruct', [100*d[x] for x in
                       ['localization_rate','corrected_release_rate','paired_accuracy']]))
    (a.output/'paired_detection.svg').write_text(bar_chart(
        'Counterfactual paired detection (n=256 per model)',
        ['Error localization', 'Corrected release', 'Both versions correct'], series))
    names = ['nonzero_to_nonzero','nonzero_to_zero','zero_to_nonzero','zero_to_zero']
    series = [(f'Qwen2.5-{m.upper()}-Instruct',
               [100*data['B1'][m]['normalized']['states'][x]/256 for x in names])
              for m in ['7b','32b']]
    (a.output/'zero_transitions.svg').write_text(bar_chart(
        'All suspicion-state transitions (n=256 per model)',
        [s.replace('_',' ') for s in names], series))
    print('Saved two SVG summaries from audited statistics to', a.output)


if __name__ == '__main__':
    main()
