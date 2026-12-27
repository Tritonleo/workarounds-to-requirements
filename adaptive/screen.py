"""Take first-parent, source-touching repair candidates from pinned histories."""
import re
import subprocess

PINS = {'marked': '67e4f08ef0b40258a38a79777a3bd5afe86a6537',
        'mistune': 'f7ec702edfc1ad5579a76f881238841af266d93c'}
REPOS = {'marked': 'markedjs/marked', 'mistune': 'lepture/mistune'}
REPAIR = re.compile(r'fix|bug|correct|common[ -]?mark|compatib|complianc|\bspecs?\b', re.I)
SKIP = re.compile(r'security|vuln|xss|redos|sanitiz|ghsa|cve-|quadratic|performance|recursion|'
                  r'overflow|looping|infinite|\bdeps|\brelease\b|^refactor|denial of service', re.I)


def history(root):
    for name, pin in PINS.items():
        lines = subprocess.check_output(
            ['git', '-C', root/name, 'log', '--first-parent', pin, '--format=%H%x09%cs%x09%s',
             '--', 'src', 'mistune'], encoding='utf8').splitlines()
        for line in lines:
            sha, day, subject = line.split('\t', 2)
            if not '2022' <= day[:4] <= '2025':
                continue
            parent = subprocess.check_output(['git', '-C', root/name, 'rev-parse', sha+'^1'],
                                             encoding='utf8').strip()
            status = 'excluded' if SKIP.search(subject) else 'run' if REPAIR.search(subject) else 'other'
            yield dict(project=name, day=day, sha=sha, parent=parent, subject=subject, status=status)
