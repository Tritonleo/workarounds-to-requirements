"""Shared typed comparison for configuration data and declared parser rejections."""
from datetime import datetime, date, time
from collections.abc import Mapping
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'results'
INVALID = ['invalid']


def pack(x):
    return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False)


def save(path, value):
    Path(path).write_text(pack(value)+'\n', encoding='ascii')


def read(name):
    return json.loads((DATA/name).read_text(encoding='ascii'))


def normalize(x):
    if isinstance(x, Mapping):
        return {str(k): normalize(v) for k, v in x.items()}
    if isinstance(x, list):
        return [normalize(v) for v in x]
    if isinstance(x, bool) or type(x).__name__ == 'Bool':
        return ['bool', x if isinstance(x, bool) else x.value]
    if isinstance(x, int):
        return ['int', int(x)]
    if isinstance(x, float):
        return ['float', repr(float(x))]
    if isinstance(x, str):
        return ['str', str.__str__(x)]
    for cls in (datetime, date, time):
        if isinstance(x, cls):
            return [cls.__name__, cls.isoformat(x)]
    raise TypeError(type(x).__name__)


def sign(want, old, new):
    if old == want:
        return '=' if new == want else '-'
    if new == want:
        return '+'
    return 'x' if old == new else '~'


def tokens(row, role, family):
    s, want = row['text'], row['want']
    fields = dict(role=role, valid=want != INVALID, lines=min(s.count('\n'), 4),
                  length=min(len(s)//16, 5), empty='""' in s or "''" in s,
                  square=min(s.count('['), 3), curly=min(s.count('{'), 3),
                  comment='#' in s, space=' = ' in s, dots=min(s.count('.'), 3),
                  quotes=min(s.count('"'), 4), single="'" in s, crlf='\r\n' in s,
                  escape='\\' in s, sign='+' in s or '-' in s, comma=',' in s,
                  colon=':' in s, digit=any(c.isdigit() for c in s), eof=s.endswith('\n'),
                  table=s.lstrip().startswith('['), assignments=min(s.count('='), 4))

    def structure(x):
        if isinstance(x, dict):
            return tuple(structure(v) for k,v in sorted(x.items()))
        if x and isinstance(x[0], str):
            return x[0]
        return tuple(map(structure,x))
    return dict(role=role, family=family, fields=fields, contract=structure(want))
