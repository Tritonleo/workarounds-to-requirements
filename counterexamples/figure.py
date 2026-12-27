"""Static plot of relative detection at fixed logical budgets, without counting repeated seeds as users."""
import csv
from pathlib import Path
from statistics import mean
import argparse


def plot(rows):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="550" viewBox="0 0 1080 550">',
           '<title>每条路径执行一到四次测试后检出的不合格路径数</title>',
           '<rect width="1080" height="550" fill="#ffffff"/>',
           '<g font-family="Noto Sans CJK SC, Microsoft YaHei, PingFang SC, sans-serif">']

    def text(x, y, txt, size=16, bold=400, color='#173345', anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" fill="{color}" text-anchor="{anchor}">{txt}</text>')

    def line(x1, y1, x2, y2, color, w=1, dash='none'):
        out.append(f'<line x1="{x1}" x2="{x2}" y1="{y1}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-dasharray="{dash}"/>')

    def dot(x, y, tag, color):
        if tag == 'G':
            out.append(f'<circle cx="{x}" cy="{y}" r="5" stroke="{color}" stroke-width="3" fill="white"/>')
        if tag == 'F':
            out.append(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" fill="{color}"/>')

    text(32, 42, '每条路径给几次测试机会，会改变哪种方法更好', 26, 700)
    text(32, 76, '纵轴为已检出的不合格路径数。两表各有 7 条，其中原版路径 2 条、人工注入故障 5 条。', 17)
    legend = [('R', '均匀随机抽取（32 组均值）', '#718096'), ('F', '人工固定套件', '#ba550b'), ('G', '自动生成', '#007669')]
    for x, (tag,label,c) in zip((32, 360, 600),legend):
        line(x,113,x+52,113,c,3,'6 5' if tag == 'R' else 'none')
        dot(x+26,113,tag,c)
        text(x+65,119,label,17,500,c)
    for x0,domain,title in ((70,'REG','会议注册'), (595,'TA','成绩录入')):
        text(x0,167,title,21,700)
        for n in range(8):
            y = 445 - n*35
            line(x0,y,x0+357,y,'#d4e0e5')
            text(x0-16,y+5,n,15,400,'#425e6e','end')
        for k in range(4):
            text(x0+119*k,474,f'{k+1} 次',16,400,'#425e6e','middle')
        for tag, label, color in legend:
            last = None
            points = []
            for k in range(1,5):
                n = mean(int(r['detected']) for r in rows if r['domain']==domain and
                         r['arm'].startswith(tag) and int(r['budget'])==k)
                x, y = x0+(k-1)*119, round(445-n*35, 3)
                if last:
                    line(*last,x,y,color,3,'6 5' if tag == 'R' else 'none')
                last = (x,y)
                points.append(last)
            for x,y in points:
                dot(x,y,tag,color)
            offset = 0
            if domain == 'REG':
                offset = -6 if tag == 'R' else 7 if tag == 'G' else 0
            text(last[0]+15,last[1]+6+offset, f'{n:.2f}' if tag=='R' else str(n),16,700,color)
    text(32,521,'同一套断言判定。人工套件从普通输入起步，自动生成优先选取覆盖条件多的输入。曲线依赖用例顺序。',16,400,'#425e6e')
    return '\n'.join(out+['</g>', '</svg>'])+'\n'


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    folder = Path(__file__).resolve().parent/'results'
    with (folder/'curves.csv').open() as f:
        svg = plot(list(csv.DictReader(f)))
    path = folder/'budget.svg'
    if args.check:
        if path.read_text() != svg:
            raise ValueError('plot does not match curves')
    else:
        path.write_text(svg)
