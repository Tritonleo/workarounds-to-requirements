"""Explicit acceptance rules for ordinary field values; no imported validator code."""
from datetime import date
from itertools import product
import re


def expect(name, x, opt):
    def full(expr, text=x):
        return re.fullmatch(expr,text,re.ASCII) is not None
    if name=='isBoolean':
        return x.lower() in ('true','false','1','0','yes','no')
    if name=='isInt':
        return full(r'[+-]?\d+')
    if name=='isPort':
        return full(r'\+?(0|[1-9]\d*)') and int(x)<=65535
    if name=='isHexColor':
        if opt.get('require_hashtag') and not x.startswith('#'):
            return False
        return full('[a-fA-F0-9]{3,4}|[a-fA-F0-9]{6}|[a-fA-F0-9]{8}',x.removeprefix('#'))
    if name=='isFloat':
        sep = ',' if opt.get('locale') else '.'
        if any(c not in '0123456789+-eE'+sep for c in x):
            return False
        # Python requires at least one digit, including in a signed mantissa.
        try:
            return float(x.replace(sep,'.')) >= opt.get('min',float('-inf'))
        except ValueError:
            return False
    if name=='isTime':
        return full(r'\d{1,2}:\d\d(:\d\d)?') and all(
            int(s)<limit for s,limit in zip(x.split(':'),(24,60,60)))
    if name=='isDate':
        if opt:
            if not full(r'\d\d\.\d\d\.\d{4}'):
                return False
            m,d,y = map(int,x.split('.'))
        else:
            if not full(r'\d{4}([/-])\d\d\1\d\d'):
                return False
            y,m,d = map(int,re.split(r'[-/]',x))
        try:
            date(y,m,d)
            return True
        except ValueError:
            return False
    if name=='isLength':
        n = len(re.sub(r'([^\ufe0e\ufe0f])[\ufe0e\ufe0f]',r'\1',x))
        return opt.get('min',0)<=n<=opt['max'] and n in opt.get('discreteLengths',[n])
    if name=='isLatLong':
        if x.startswith('(') and x.endswith(')'):
            x = x[1:-1]
        parts = x.split(',')
        if len(parts)!=2:
            return False
        return all(full(r'[+-]?(?:0|[1-9]\d*)(?:\.\d+)?',p.strip()) and abs(float(p))<=lim
                   for p,lim in zip(parts,[90,180]))
    if name=='isRgbColor':
        match = re.fullmatch(r'(rgb|rgba)\(([^()]*)\)',x)
        if not match:
            return False
        parts = match[2].split(',')
        if opt.get('allowSpaces'):
            parts = [p.strip() for p in parts]
        if len(parts)!=len(match[1]):
            return False
        if len(parts)==4 and not full(r'(?:0|1)(?:\.0)?|0?\.\d{1,2}',parts[3]):
            return False
        percent = parts[0].endswith('%')
        for c in parts[:3]:
            if c.endswith('%')!=percent:
                return False
            val = c.removesuffix('%')
            if not full(r'0|[1-9]\d{0,2}',val) or int(val)>(100 if percent else 255):
                return False
        return True
    raise KeyError(name)


def mutate(x):
    """Generate changes to the target's own tokens, without any acceptance or failure data."""
    yield 'case', x.swapcase()
    for i,c in enumerate(x):
        yield 'drop',x[:i]+x[i+1:]
        yield 'repeat',x[:i]+c+x[i:]
        if c in '.:/-()#, %':
            for v in '.:/-, #':
                yield 'delimiter',x[:i]+v+x[i+1:]
        if c.isalpha():
            yield 'case',x[:i]+c.swapcase()+x[i+1:]
    for m in re.finditer('[0-9]+|[A-Za-z]+',x):
        a,b = m.span()
        yield 'token',x[:a]+x[b:]
        if m[0].isdigit():
            for r in ('0','00','1','9','12','24','29','30','31','59','60','99','100','255','256'):
                yield 'boundary', x[:a]+r+x[b:]
        yield 'prefix',x[:a]
        yield 'suffix',x[b:]
    for c in '0+-.# ,x_1':
        yield 'prepend',c+x
        yield 'append',x+c
        if len(x)>1:
            yield 'inside',x[:len(x)//2]+c+x[len(x)//2:]


def grid(name,opt):
    """A separately specified audit grid. Not used by the requirement-guided generator."""
    if name=='isDate':
        for y,m,d in product(('1900','2000','2024','2023'),('01','02','04','12','13'),('00','01','28','29','30','31')):
            for sep in ('-','/','.') if not opt else ('.','/'):
                yield sep.join([m,d,y] if opt else [y,m,d])
    elif name=='isTime':
        for h,m,s in product(('0','01','22','23','24'),('0','00','30','59','60'),('','00','59','60')):
            yield h+':'+m+(':'+s if s else '')
    elif name=='isHexColor':
        for p,c,n in product(('','#','##'),('b','F','6','g'),range(1,10)):
            yield p+c*n
    elif name=='isLength':
        for k in ('a','测','x\ufe0f','✈️','😀'):
            for n in range(1,13):
                yield k*n
    elif name=='isBoolean':
        for x,p in product(('YES','true','False','No','off','y','1','0'),('',' ','_','!')):
            yield p+x
            yield x+p
    elif name=='isRgbColor':
        for v,a in product(('0','00','256','255','100%','101%','01%','1%'),('0','.9','0.01','0.001','1.0')):
            yield f'rgba({v},{v},{v},{a})'
            yield f'rgb({v},{v},{v})'+a
    elif name=='isLatLong':
        for a,b in product(('0','90','91','-90','-0.3'),('179','180','181','-170')):
            for l,r in product(('(','') ,(')','')):
                yield l+a+','+b+r
    else:
        for prefix,v,ext in product(('','+','-','00'),('','0','1','3','99','65535','65536'),
                                    ('','.',',',',01','.125','e2','_0')):
            yield prefix+v+ext
