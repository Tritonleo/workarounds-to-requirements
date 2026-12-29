"""Candidate adaptations, including explicitly marked fault injections."""
from contextlib import contextmanager, chdir
import csv
import hashlib
from pathlib import Path
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import require_active

SHA256 = '4d6712ab1479cee6fb26a924ee5e931dcc3a17bb8d485b65445c20a61157b4f8'
PATHS = {
    'REG': ('menu', 'pipe', 'comma', 'quoted', 'sorted', 'limit32', 'alias', 'neighbor', 'conditional'),
    'TA': ('entry', 'slider', 'spin', 'expanded', 'no_bonus', 'zero', 'limit104', 'neighbor', 'negative')
}
SCORES = ('q1', 'q2', 'q3', 'grade')


def check_archive(source):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Wrong Zenodo archive')


def change_record(domain, path, item, previous):
    """Faults operate on the form's own record, without seeing expected values or test IDs."""
    if domain == 'REG':
        tags = item['topic_of_interest'].split(' | ')
        if path == 'sorted':
            tags.sort()
        if path == 'alias' and 'AI4SE' in tags and 'SE4AI' in tags:
            tags.remove('SE4AI')
        if path == 'neighbor' and previous and len(tags) == 3 and (
                previous['topic_of_interest'] != item['topic_of_interest']):
            tags[2] = tags[1]
        if path == 'conditional' and item['allergic'] and 'Software Testing' in tags:
            tags.remove('Software Testing')
        item['topic_of_interest'] = ' | '.join(tags)
        if path == 'limit32':
            item['topic_of_interest'] = item['topic_of_interest'][:32]
    else:
        if path == 'no_bonus' and item['q1']:
            item['grade'] = str(sum(int(item[k]) for k in SCORES[:3]))
        if path == 'zero':
            for k in SCORES:
                item[k] = item[k] or '0'
        if path == 'limit104' and item['grade']:
            item['grade'] = str(min(104, int(item['grade'])))
        if path == 'neighbor' and previous and item['q2'] != previous['q2']:
            item['q3'] = item['q2']
        if path == 'negative' and item['q2'].startswith('-'):
            item['q2'] = item['q2'][1:]


def write_quoted(app):
    with open(app['data_file_name'], 'w', newline='') as out:
        out.write('---\n' + app['datetime'].now().strftime('%Y-%m-%d %H:%M:%S') + '\n---\n')
        writer = csv.writer(out)
        for r in app['records']:
            writer.writerow([r['id'], r['email'], r['meal_preference'], 'Yes' if r['allergic'] else 'No',
                             r['topic_of_interest'], int(r['website_rating']), r['reminder_date'],
                             r['previous_versions']])


def prepare(z, domain, path):
    require_active()
    version = 'reg' if domain == 'REG' else {'slider':'ta2', 'spin':'ta3', 'expanded':'ta3'}.get(path, 'ta1')
    code = z.read(f'code/{version}.py').decode().replace('\r\n', '\n')

    def replace(a, b):
        nonlocal code
        if code.count(a) != 1:
            raise ValueError(f'Unexpected source for {version}: {a}')
        code = code.replace(a, b)

    replace('root.iconbitmap("themes/ico/stu.svg")', 'pass')
    replace('\nroot.mainloop()\n', '\nroot.update()\n')
    app = {}
    if version in ('reg', 'ta3'):
        # Load only the pinned helper, not another common package on the caller's path.
        replace('sys.path.insert(0, dirname(dirname(abspath(__file__))))', 'pass')
        replace('from common.CTkSpinbox import CTkSpinbox', 'pass')
        helpers = {}
        exec(compile(z.read('code/common/CTkSpinbox.py'), 'CTkSpinbox.py', 'exec'), helpers)
        app['CTkSpinbox'] = helpers['CTkSpinbox']
    if path == 'expanded':
        replace('CTkSpinbox(parent, width=135)', 'CTkSpinbox(parent, width=135, max=105)')
        for k in SCORES:
            replace(f'"{k}": {k}_spinbox.get()', f'"{k}": {k}_spinbox.entry.get()')
            replace(f'{k}_spinbox.set(record["{k}"])', f'set_text({k}_spinbox.entry, record["{k}"])')
        app['set_text'] = set_text
    if path in PATHS[domain][4:]:
        app['inject'] = lambda item, prev: change_record(domain, path, item, prev)
        marker = '    if selected_record_index is not None:\n'
        replace(marker, '    inject(record, records[selected_record_index] if selected_record_index is not None else None)\n'+marker)
    exec(compile(code, f'zenodo/{version}.py', 'exec'), app)
    if path == 'quoted':
        app['save_records_to_file'] = lambda: write_quoted(app)
    app['errors'] = []
    app['root'].report_callback_exception = lambda *exc: app['errors'].append(exc[1])
    return app


def set_text(entry, value):
    entry.delete(0, 'end')
    entry.insert(0, str(value))


@contextmanager
def session(source, domain, path):
    require_active()
    check_archive(source)
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp), zipfile.ZipFile(source) as z:
        for name in z.namelist():
            if name.startswith('code/themes/') and not name.endswith('/'):
                item = Path(name).relative_to('code')
                item.parent.mkdir(exist_ok=True, parents=True)
                item.write_bytes(z.read(name))
        app = prepare(z, domain, path)
        root = app['root']
        try:
            yield app
        finally:
            for timer in root.tk.splitlist(root.tk.call('after', 'info')):
                root.tk.call('after', 'cancel', timer)
            root.destroy()
