"""Post-hoc sensitivity on stable first-parent tags within the original history."""
from pathlib import Path
import re
import sys

from common import read, save
from prepare import git
from run import run

TIPS = dict(toml='65bab75',tomli='0921abf',tomlkit='5495784')


def bracket(work):
    rows = {}
    for app,tip in TIPS.items():
        p = work/app
        tags = {}
        for s in git(p,'show-ref','--tags','-d').splitlines():
            sha,ref = s.split()
            name = ref.split('/')[-1].removesuffix('^{}')
            if re.fullmatch(r'v?\d+\.\d+\.\d+', name):
                tags[sha] = name
        history = git(p,'rev-list','--first-parent',tip).splitlines()
        for c,t in read('tasks.json').items():
            if t['project']!=app:
                continue
            i = history.index(t['sha'])
            old = next((x for x in history[i+1:] if x in tags),None)
            new = next((x for x in reversed(history[:i+1]) if x in tags),None)
            rows[c] = dict(parent=old,sha=new,before=tags.get(old),after=tags.get(new))
    return rows


if __name__ == '__main__':
    work, out = (Path(x).resolve() for x in sys.argv[1:])
    pairs = bracket(work)
    save(out/'tags.json',pairs)
    run(work,out/'release_pairs.json',False,pairs)
