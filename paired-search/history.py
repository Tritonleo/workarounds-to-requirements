"""Screen only source-changing first-parent revisions. No observations, per-test labels or ranking."""
from pathlib import Path
import re
import subprocess

PROJECTS = {
    'PapaParse': ('mholt/PapaParse', '4fb911d9e30bc9d8acd45b1dd44f9e3492764fac',
                  'c2a4dc1d00b894c362dc4687db11f28a6253df93'),
    'markdown-it': ('markdown-it/markdown-it', 'e0f01864e8d4521f70da47c57c8e4049e0422230',
                    'afc279eb12917c9dc336cd366ab369d4ee955913'),
    'commonmark.js': ('commonmark/commonmark.js','2e07ff4a0a65accd45cfbf6c9f63dc71035dbc45',
                      '5698703660e3b56e568687a260529abcdaf6731c')
}
EXCLUDE = re.compile(r'vuln|security|xss|redos|sanitiz|ghsa|cve-|quadratic|performance|recursion|'
                     r'overflow|looping|infinite|hang\b|denial|\bdeps|^release|^refactor|'
                     r'pathological|prototype pollution|catastrophic|\bdos\b|exponential', re.I)


def history(root):
    for app, (_, start, tip) in PROJECTS.items():
        args = ['git','-C',root/app]
        scope = 'papaparse.js' if app == 'PapaParse' else 'lib'
        log = subprocess.check_output([*args,'log','--first-parent',start+'..'+tip,'--format=%H%x09%cs%x09%s',
                                       '--',scope], text=True)
        for line in log.splitlines():
            sha, day, title = line.split('\t',2)
            if day[:4] > '2025' or EXCLUDE.search(title):
                continue
            parent = subprocess.check_output([*args,'rev-parse',sha+'^1'],text=True).strip()
            yield dict(project=app,sha=sha,parent=parent,day=day,title=title)
