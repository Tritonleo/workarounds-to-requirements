"""Plot two fixed tables against the uniform worst-case factor. Standard library."""

import csv
from pathlib import Path


def plot(rows):
    data = [
        ("上界  q + 1", "#854700", [q + 1 for q in range(7)]),
        ("固定 71 行", "#5F48BB", []),
        ("固定 19 行", "#007969", []),
    ]
    for name, index in (("three_free", 1), ("two_free", 2)):
        selected = [r for r in rows if r["name"] == name and int(r["q"]) <= 6]
        assert [int(r["q"]) for r in selected] == list(range(7))
        data[index][2].extend(int(r["first"]) / int(r["mix"]) for r in selected)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="400" viewBox="0 0 900 400" role="img">',
        "<title>增加询问次数与交错验证收益</title>",
        "<desc>最坏费用比上界随询问次数增长。固定十九行例子在两次询问达到峰值，固定七十一行例子在三次询问达到峰值，之后都回落到一。</desc>",
        '<rect width="900" height="400" fill="#F7F9FB" rx="12"/>',
        '<g font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif" fill="#17293B">',
        '<text x="34" y="39" font-weight="bold" font-size="20">最坏费用比　先问完再测 ÷ 交错验证</text>',
    ]
    for j, (title, color, _) in enumerate(data):
        svg.append(
            f'<text x="{480 + 137 * j}" y="39" font-size="17" fill="{color}">{title}</text>'
        )
    for v in range(1, 8):
        y = 377 - v * 43
        svg += [
            f'<path d="M66 {y}H836" stroke="#CCD6DE"/>',
            f'<text x="45" y="{y + 6}" font-size="16" text-anchor="middle">{v}</text>',
            f'<text x="{80 + (v - 1) * 124}" y="360" font-size="16" text-anchor="middle">{v - 1}</text>',
        ]
    for ix, (_, color, values) in enumerate(data):
        points = [(80 + i * 124, 377 - z * 43) for i, z in enumerate(values)]
        coords = " ".join(f"{x},{y:.2f}" for x, y in points)
        dash = 'stroke-dasharray="9 6"' if ix == 0 else ""
        svg.append(
            f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="3.5" {dash}/>'
        )
        for x, y in points:
            svg.append(
                f'<circle cx="{x}" cy="{y:.2f}" r="{8 - ix * 2}" fill="{color}" stroke="#fff" stroke-width="1"/>'
            )
    svg += [
        '<text x="452" y="388" text-anchor="middle" font-size="17">每条路径最多允许的询问次数 q</text>',
        "</g></svg>",
    ]
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    with Path("results/cases.csv").open() as f:
        Path("budget.svg").write_text(plot(list(csv.DictReader(f))))
