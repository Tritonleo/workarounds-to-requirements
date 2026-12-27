"""Feature extraction and explicit boundary suites using only CommonMark 0.30 inputs."""
import hashlib
import json
from pathlib import Path
import re

DIGEST = 'ae6129f3ce3caf4f99cf4f9a5ad3558a309652b5b887171013e2bf0797289b98'
# Each tuple is (last example inclusive, analyst-selected ordinary and edge cases).
SUITES = {
    1: (11, [1, 5, 9, 10]),
    12: (24, [12, 15, 17, 23]),
    43: (61, [43, 48, 55, 60]),
    62: (79, [62, 63, 76, 79]),
    80: (106, [80, 82, 87, 92]),
    107: (118, [107, 108, 112, 115]),
    119: (147, [119, 125, 128, 143]),
    192: (218, [192, 197, 204, 218]),
    219: (226, [219, 222, 225, 226]),
    228: (252, [228, 231, 237, 250]),
    253: (300, [254, 266, 281, 294]),
    301: (326, [302, 310, 314, 321]),
    328: (349, [328, 329, 335, 347]),
    350: (480, [350, 359, 417, 466]),
    481: (570, [481, 495, 517, 539]),
    571: (592, [571, 573, 580, 584]),
    633: (647, [633, 634, 640, 647]),
}


def examples(filename):
    raw = Path(filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('unexpected spec.json')
    rows = {x['example']: x for x in json.loads(raw)}
    result = {}
    for first, (last, _) in SUITES.items():
        for i in range(first, last+1):
            if rows[i]['section'] != rows[first]['section']:
                raise ValueError('section mismatch')
            result[i] = rows[i]
    return result


def features(text):
    s = text.removesuffix('\n')
    lines = s.split('\n')
    indents = [len(x) - len(x.lstrip(' ')) for x in lines]
    marks = re.findall(r'([*_`~#>+\[\]\\()-])\1*', s)
    runs = re.findall(r'([*_~`#>-])\1*', s)
    spans = [len(m[0]) for m in re.finditer(r'([*_~`#>-])\1*', s)]
    return dict(lines=min(len(lines), 4), blank='' in lines, start=min(4, indents[0]),
                continuation=min(4, max(indents[1:], default=0)), tab='\t' in s,
                trail=any(x.endswith(' ') for x in lines), nonascii=not s.isascii(),
                first=marks[0] if marks else '', last=marks[-1] if marks else '',
                width=min(5, max(spans, default=0)), mix=min(4, len(set(marks))),
                runs=min(len(runs), 4), escape='\\' in s, quote='>' in s, code='`' in s,
                brackets=min(3, s.count('[')), numeric=bool(re.search(r'\d', s)),
                length=min(4, len(s)//12))
