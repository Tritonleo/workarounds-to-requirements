"""Requirement-specific generators. No tested project is imported."""
import ctypes
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess
import sys
from itertools import product

from cards import CARDS
from history import history

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'results'
sys.path.insert(0, str(ROOT.parent/'adaptive'))
from corpus import SUITES, features
from markup import normal
sys.path.pop(0)

CSV = {
    'quote': ('c5 c7 c8 c11 c12 c13 c14 c15 c16 c17 c18 c19 c21 c22 c23 c24 p47', 'c7 c12 c18 p47'),
    'rows': ('p1 p2 p3 p4 p5 p7 p8 p11 p25 p26 p27 p28 p29 p30 p31 p43 p44 p46', 'p3 p11 p29 p44'),
    'sep': ('p12 p13 p14 p15 p17 c30 c31 c32 c33 c34 c35 c37 p43 p44', 'p12 p17 c31 p43'),
}


def packed(x):
    return json.dumps(x, ensure_ascii=True, separators=(',',':'), sort_keys=True)


def save(path, obj):
    path.write_text(packed(obj)+'\n',encoding='utf8')


def load(name):
    return json.loads((DATA/name).read_text(encoding='utf8'))


def cmark(work):
    lib = ctypes.CDLL(str(work/'build/src/libcmark.so'))
    convert = lib.cmark_markdown_to_html
    convert.argtypes = [ctypes.c_char_p,ctypes.c_size_t,ctypes.c_int]
    convert.restype = ctypes.c_void_p
    free = ctypes.CDLL(None).free
    free.argtypes = [ctypes.c_void_p]
    free.restype = None
    @lru_cache(None)
    def render(text):
        b = text.encode()
        ptr = convert(b,len(b),1 << 17)  # pass through raw HTML in the spec, never display it
        if not ptr:
            raise ValueError('no reference result')
        try:
            return ctypes.string_at(ptr).decode()
        finally:
            free(ptr)
    return render


def md_edits(text, rich):
    """Content-preserving and structure-changing perturbations. Expectations come from cmark."""
    lines = text.rstrip('\n').split('\n')
    def pref(s):
        return ''.join(s+x+'\n' for x in lines)
    yield 'quote', pref('> ')
    yield 'list', '- '+pref('  ')[2:]
    yield 'indent', pref('    ')
    yield 'lead', 'p\n'+text
    yield 'tail', text.rstrip('\n')+'\nq\n'
    yield 'tab', text.replace(' ', '\t',1)
    yield 'blank', text.replace('\n','\n\n',1)
    yield 'shift', '   '+text
    if not rich:
        return
    yield 'inner', '\n'.join([lines[0]]+['  '+s for s in lines[1:]])+'\n'
    yield 'tight', text.replace('\n\n','\n')
    yield 'deeper', pref(' ')
    yield 'loose', text.replace('\n','\n\n')
    yield 'plain', re.sub(r'(?m)^ {0,3}> ?', '', text)
    yield 'lazy', '> '+text
    yield 'next', text.rstrip('\n')+'\n- next\n'
    yield 'outside', pref('> ')+'next\n'
    yield 'swap', text.translate(str.maketrans('*_', '_*'))
    for i,m in enumerate(re.finditer(r'[*_`#>~\\()\[\]-]+|\t| +',text)):
        if i >= 10:
            break
        for op,replacement in [('drop',''),('double',m[0]+m[0][0]),('space',m[0]+' ')]:
            yield op+str(i),text[:m.start()]+replacement+text[m.end():]


def csv_edits(topic):
    """Serialize known cells, varying one cell, its quoting and its row context."""
    for sep,q,nl,place,mode,guess in product((',', ';', ', '), ('"',"'"), ('\n','\r\n'),
                                            (0,1,2), ('plain','empty','delim','quoted','lf','crlf','mix'),
                                            (False,True)):
        if guess and len(sep)>1:
            continue
        cells = [['A','B','C'],['d','e','f'],['x','y','z']]
        cells[0][place] = dict(plain='t',empty='',delim='t'+sep+'u',quoted='t'+q+'u',
                              lf='t\nu',crlf='t\r\nu',mix='t,'+q+sep+'u')[mode]
        def field(s,force):
            return q+s.replace(q,q+q)+q if force or any(c in s for c in (q,sep,'\r','\n')) else s
        lines = [sep.join(field(c, i==0 and j==place and mode!='empty') for j,c in enumerate(row))
                 for i,row in enumerate(cells)]
        config = {'quoteChar':q}
        if not guess:
            config.update(delimiter=sep)
        else:
            # No guesswork on ambiguous records. The last two rows use a unique separator.
            assert sep in (',',';')
        if topic == 'sep':
            lines.insert(0,'#note')
            config.update(comments='#')
        elif topic == 'rows':
            lines.insert(1,'')
            config.update(skipEmptyLines=True)
        yield [nl.join(lines),config,cells]


def roundtrip(rows):
    # Render the actual target cells under nearby dialects, preserving their identities.
    for sep,q,nl,style in product((',', ';', ', '), ('"',"'"), ('\n','\r\n'), ('all','auto')):
        def field(s):
            if style=='all' or any(c in s for c in (q,sep,'\r','\n')):
                return q+s.replace(q,q+q)+q
            return s
        table = rows
        cfg = dict(quoteChar=q,delimiter=sep)
        if isinstance(rows[0],dict):
            cfg.update(header=True)
            table = [list(rows[0])] + [list(x.values()) for x in rows]
        text = nl.join(sep.join(field(x) for x in row) for row in table)
        yield text,cfg,rows


def generate(work, out):
    out.mkdir(parents=True,exist_ok=True)
    render = cmark(work)
    base = {r['example']:r for r in json.loads((ROOT.parent/'adaptive/results/examples.json').read_text())}
    diff = [k for k,v in base.items() if normal(render(v['markdown'])) != normal(v['html'])]
    print('Human spec vs independent renderer, differences',diff)
    source = subprocess.check_output(['git','-C',work/'PapaParse','show','4fb911d9:tests/test-cases.js'])
    upstream = json.loads(subprocess.check_output(['node','--permission',ROOT/'fixtures.js'],input=source))
    inputs, topics, anchors = {}, {}, {}

    def insert(key, text, config, expected, parent, edit):
        rec = dict(text=text,config=config,want=expected,family=parent,edit=edit)
        if key in inputs and inputs[key]!=rec:
            raise ValueError('id collision')
        inputs[key] = rec

    for d,(names,fixed) in CSV.items():
        names = names.split()
        for k in names:
            text, config, expect = upstream[k]
            if k.startswith('c'):
                config = dict(delimiter=',',newline='\n',**config)
            insert(k,text,config,expect,k,'author')
        ids = names.copy()
        for j,(text,config,expect) in enumerate(csv_edits(d)):
            k = f'{d}{j}'
            insert(k,text,config,expect,'table','serialize')
            ids.append(k)
        topics[d] = dict(ids=ids,authors=names[:4],fixed=fixed.split())
    for d,(end,hand) in SUITES.items():
        human = list(range(d,end+1))
        ids = []
        for i in human:
            k = 'm'+str(i)
            insert(k,base[i]['markdown'],None,base[i]['html'],k,'author')
            ids.append(k)
        topics[str(d)] = dict(ids=ids,authors=ids[:4],fixed=['m'+str(i) for i in hand])
        for i in human:
            if i in diff:
                continue
            for op,text in md_edits(base[i]['markdown'],False):
                k = f'm{i}.{op}'
                insert(k,text,None,render(text),'m'+str(i),op)
                ids.append(k)
    for prefix,(topic,guards,raw,origin,goal) in CARDS.items():
        k = 'a'+prefix
        if isinstance(topic,str):
            insert(k,*raw,k,'anchor')
            neighbors = []
            for i, request in enumerate(roundtrip(raw[2])):
                key = k+'.dialect'+str(i)
                insert(key,*request,k,'dialect')
                neighbors.append(key)
        else:
            text = base[raw]['markdown'] if isinstance(raw,int) else raw
            if isinstance(raw,int):
                k = 'm'+str(raw)
            else:
                insert(k,text,None,render(text),k,'anchor')
            neighbors = []
            for op,value in md_edits(text,True):
                key = k+'.'+op
                insert(key,value,None,render(value),k,op)
                neighbors.append(key)
        anchors[prefix] = dict(anchor=k,neighbors=neighbors)
    records = list(history(work))
    picked = [r for r in records if r['sha'][:7] in CARDS]
    assert len(CARDS)==len(picked)==len({r['sha'][:7] for r in picked})
    save(out/'corpus.json',dict(inputs=inputs,topics=topics,anchors=anchors,disagreements=diff))
    save(out/'selection.json',picked)
    print(len(inputs),'named candidates;',len(picked),'repair candidates')


def prepare(corpus, case):
    d, guards, _, _, _ = CARDS[case]
    a = corpus['anchors'][case]
    topic = corpus['topics'][str(d)]
    guard = [guards] if isinstance(guards,str) else guards
    # Deduplicate requests before scoring. Keep original author IDs when possible.
    primary = [a['anchor']] + topic['ids'] + a['neighbors']
    order = primary + [k for g in guard for k in corpus['topics'][str(g)]['ids']]
    ids, seen, remap = {}, {}, {}
    for k in order:
        item = corpus['inputs'][k]
        key = (item['text'],packed(item['config']))
        if key not in seen:
            ids[k] = item
            seen[key] = k
        else:
            check = normal if item['config'] is None else packed
            if check(item['want']) != check(ids[seen[key]]['want']):
                raise ValueError(('inconsistent expectations',k,seen[key]))
        remap[k] = seen[key]
    focus = set(remap[k] for k in primary)
    return ids, focus, [remap[k] for k in topic['authors']], [remap[k] for k in topic['fixed']], a['anchor']


@lru_cache(None)
def canon(s):
    return packed(normal(s))


def attributes(item):
    s, opts = item['text'],item['config']
    if opts is None:
        f = features(s)
        tags = [k for k,_ in normal(item['want']) if not k.startswith(('/', '#','!'))]
        contract = tuple(tags)
        f.update(unbalanced=s.count('(')!=s.count(')'), nbsp='\xa0' in s,
                 newline_before=bool(re.search(r'\n[ \t]+',s)))
    else:
        q = opts.get('quoteChar','"')
        f = dict(sep=opts.get('delimiter','guess'),quote=q,explicit='newline' in opts,
                 has_lf='\n' in s,has_cr='\r' in s,quote_at_start=s.startswith(q),nq=min(s.count(q),5),
                 double=q*2 in s, header=opts.get('header',False),skip=opts.get('skipEmptyLines',False),
                 comment=bool(opts.get('comments')),blank=',,' in s or s.startswith(','),
                 quote_pos=min(3,max(-1,s.find(q))),width=min(len(s)//10,5))
        contract = (tuple(map(len,item['want'])),q*2 in s,'\n' in s.strip('\r\n'),s.startswith(q))
    return dict(fields=f, family=item['family'], contract=contract)


if __name__ == '__main__':
    generate(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
