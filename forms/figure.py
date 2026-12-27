"""Static GitHub chart. Each symbol represents one option order, not a user."""
import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

LABELS = dict(N='按顺序保存', E='人工编辑第二号', A='原文可放附件', L='原文须在栏内', S='按第二槽查改')
ARMS = dict(T='文字推演', B='仅原版', P='无关对照', C='配对执行')
COLORS = dict(best='#006957', extra='#95510d', wrong='#b6333e', none='#5c6b7d')


def draw(rows):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="748" viewBox="0 0 1120 748">',
           '<title>单表单五种要求下的模型决策。每个符号代表一种选项排列。</title>',
           '<rect width="1120" height="748" fill="#ffffff"/>',
           '<g font-family="Noto Sans CJK SC, Microsoft YaHei, PingFang SC, sans-serif" fill="#15293d">']

    def text(x, y, s, size=17, weight=400, anchor='start', color='#15293d'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}" fill="{color}">{escape(s)}</text>')

    def mark(x, y, key):
        color = COLORS[key]
        if key == 'best':
            svg.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{color}"/>')
        elif key == 'extra':
            svg.append(f'<path d="M{x} {y-8}l8 8 -8 8 -8 -8Z" fill="{color}"/>')
        elif key == 'wrong':
            svg.append(f'<path d="M{x-6} {y-6}l12 12m0 -12l-12 12" stroke="{color}" stroke-width="4"/>')
        else:
            svg.append(f'<rect x="{x-7}" y="{y-2}" width="14" height="4" fill="{color}"/>')

    text(28, 40, '给定同一需求，换一种证据或选项顺序，模型会怎样选？', 25, 700)
    for x, key, label in [(40, 'best', '最小合格方案'), (234, 'extra', '能完成但改动更多'),
                          (468, 'wrong', '不满足约束'), (634, 'none', '暂缓或无效')]:
        mark(x, 78, key)
        text(x+16, 84, label, 17)
    text(1092, 84, '每个符号代表一种排列', 16, anchor='end', color='#536478')
    cells = {(r['model'], r['order'], r['arm'], r['goal']): r for r in rows}
    for ix, (model, name) in enumerate([('qwen', 'Qwen3 4B'), ('ministral', 'Ministral 3 8B')]):
        x0 = 196 + ix*452
        text(x0 + 222, 131, name, 22, 700, 'middle')
        for j, (arm, label) in enumerate(ARMS.items()):
            text(x0+54+j*111, 164, label, 17, 600, 'middle')
    for section, (title, seq) in enumerate([('含故障候选', ('p1', 'm1', 'p2', 'm2')),
                                            ('去掉故障候选', ('c1', 'c2'))]):
        y0 = 180 + 263*section
        svg.append(f'<rect x="24" y="{y0}" width="1072" height="36" fill="#e8eff4"/>')
        text(36, y0+25, title, 18, 700)
        text(1084, y0+24, '从左至右为 ' + '、'.join(seq), 15, anchor='end', color='#47596b')
        for i, (goal, name) in enumerate(LABELS.items()):
            y = y0 + 60 + 43*i
            if i % 2:
                svg.append(f'<rect x="24" y="{y-21}" width="1072" height="43" fill="#f5f8fa"/>')
            text(36, y+6, goal, 17, 700, color='#516779')
            text(65, y+6, name, 17)
            for ix, model in enumerate(('qwen', 'ministral')):
                for j, arm in enumerate(ARMS):
                    x = 250 + 452*ix + 111*j
                    for k, order in enumerate(seq):
                        row = cells[model, order, arm, goal]
                        key = ('best' if row['minimal'] == '1' else 'extra' if row['feasible'] == '1'
                               else 'wrong' if row['decided'] == '1' else 'none')
                        mark(x + (2*k - len(seq) + 1)*11, y, key)
        svg.append(f'<path d="M644 {y0+36}v218" stroke="#c4d2dd"/>')
    text(28, 727, '只有一个任务族。镜像排列 m1、m2 仅交换两个同描述实现的身份。未指定要求的 U 题另计。', 16, color='#536478')
    svg += ['</g>', '</svg>']
    return '\n'.join(svg) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent/'results'
    with (folder/'decisions.csv').open(encoding='utf8') as f:
        image = draw(list(csv.DictReader(f)))
    target = folder/'choices.svg'
    if args.check:
        if image != target.read_text(encoding='utf8'):
            raise ValueError('figure differs from decisions.csv')
    else:
        target.write_text(image, encoding='utf8')
