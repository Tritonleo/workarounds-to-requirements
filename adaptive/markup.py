"""Conservative HTML normalization for ordinary formatting examples, never render HTML."""
from html.parser import HTMLParser
import re

BLOCK = set('p h1 h2 h3 h4 h5 h6 li ol ul pre blockquote hr br div table tr th td'.split())
VOID = set('br hr img input meta link'.split())


class Structure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens = []
        self.literal = 0

    def handle_starttag(self, tag, attrs):
        self.tokens.append((tag, tuple(sorted(attrs))))
        self.literal += int(tag in ('pre', 'code'))

    def handle_endtag(self, tag):
        if tag not in VOID:
            self.tokens.append(('/'+tag, ()))
        self.literal -= int(tag in ('pre', 'code'))

    def handle_comment(self, data):
        self.tokens.append(('!', data))

    def handle_data(self, data):
        self.tokens.append(('#raw' if self.literal else '#', data))


def normal(html):
    if html is None:
        return None
    parser = Structure()
    parser.feed(html)
    parser.close()
    rows = parser.tokens
    result = []
    for i, (tag, value) in enumerate(rows):
        if tag == '#':
            value = re.sub(r'[ \t\n\r\f]+', ' ', value)
            if not i or rows[i-1][0].lstrip('/') in BLOCK:
                value = value.lstrip(' ')
            if i+1 == len(rows) or rows[i+1][0].lstrip('/') in BLOCK:
                value = value.rstrip(' ')
            if not value:
                continue
        result.append((tag, value))
    return result
