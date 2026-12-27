"""Plot the full distribution, not just the chosen tie order."""
from collections import Counter
from pathlib import Path
import argparse
import csv

DATA = Path(__file__).resolve().parent/'results'
INK, MUTED, TEAL, RUST, GRAY = '#132F3D', '#425F71', '#007465', '#BE521F', '#DAE4E8'


def chart():
    with (DATA/'curves.csv').open() as f:
        curves = [r for r in csv.DictReader(f) if r['group']=='all']
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="470" viewBox="0 0 1080 470">',
           '<title>四次测试的检出数，横轴是自适应方案检出的修复数，纵轴是种子数</title>',
           '<rect width="1080" height="470" fill="white"/>',
           '<g font-family="Noto Sans CJK SC,Microsoft YaHei,PingFang SC,sans-serif">']

    def text(x,y,value,size=19,color=INK,bold=False,align='start'):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{align}" '
                   f'font-size="{size}" font-weight="{700 if bold else 400}">{value}</text>')

    text(22,34,'四次测试后，哪些起始顺序能超过固定用例？',27,INK,True)
    text(22,72,'每根柱表示 32 个种子中有多少次得到该检出数。颜色表示与事先挑选的四条固定用例 F 比较的结果。',18,MUTED)
    for x,cohort,title in [(22,'commit','历史修复'),(558,'release','稳定版本复查')]:
        rows = [r for r in curves if r['cohort']==cohort]
        f = int(next(r['b4'] for r in rows if r['arm']=='F'))
        dist = Counter(int(r['b4']) for r in rows if r['arm']=='A')
        seed = next(r['b4'] for r in rows if r['arm']=='A' and r['seed']=='0')
        text(x,126,f"{title}  /  {rows[0]['n']} 项",23,INK,True)
        text(x+493,126,f'固定 F 检出 {f} 项',18,MUTED,False,'end')
        for height in (0,5,10,15):
            y = 345-height*12
            svg.append(f'<path d="M{x+36} {y}h460" stroke="{GRAY}" stroke-width="1.5"/>')
            text(x+27,y+6,height,16,MUTED,False,'end')
        w = 460/(max(dist)-min(dist)+1)
        for j,i in enumerate(range(min(dist),max(dist)+1)):
            center, h = x+36+round(w*(j+.5)), dist[i]*12
            color = TEAL if i>f else RUST if i<f else '#7790A0'
            svg.append(f'<rect x="{center-19}" y="{345-h}" width="38" height="{h}" fill="{color}"/>')
            text(center,335-h,dist[i],18,INK,True,'middle')
            text(center,373,str(i),18,color,True,'middle')
        low = sum(v for k,v in dist.items() if k<f)
        high = sum(v for k,v in dist.items() if k>f)
        text(x+11,422,f'较少  {low}',19,RUST,True)
        text(x+122,422,f'相同  {dist[f]}',19,MUTED,True)
        text(x+238,422,f'较多  {high}',19,TEAL,True)
        text(x+494,422,f'主种子检出 {seed} 项',18,INK,False,'end')
    svg.append('</g></svg>')
    return '\n'.join(svg)+'\n'


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    path = DATA/'seeds.svg'
    if p.parse_args().check:
        if path.read_text(encoding='utf8') != chart():
            raise ValueError('chart differs')
    else:
        path.write_text(chart(), encoding='utf8')
