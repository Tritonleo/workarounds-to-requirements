"""Widget-level, file-backed replay of a pinned public CustomTkinter form."""
import argparse
from contextlib import chdir, contextmanager
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import time
import sys
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import isolate_current_process, require_active

import slots
from tasks import PATHS

ARCHIVE_SHA = '4d6712ab1479cee6fb26a924ee5e931dcc3a17bb8d485b65445c20a61157b4f8'
PROBE = 'Phone number 1: 0000000001 - Phone number 2: 0000000002 - Phone number 3: 0000000003'
REPLACEMENT = '0000000009'


def require(value, message):
    if not value:
        raise RuntimeError(message)


def numbers(value):
    return re.findall(r'(?<![0-9])[0-9]{10}(?![0-9])', value)


def dataset(source):
    require(hashlib.sha256(source.read_bytes()).hexdigest() == ARCHIVE_SHA, 'unexpected ZIP')
    with zipfile.ZipFile(source) as archive:
        rows = [r['Phone number'] for f in sorted(archive.namelist())
                if f.startswith('data/HR/') and f.endswith('.csv')
                for r in csv.DictReader(io.StringIO(archive.read(f).decode('utf-8-sig')))]
        require(len(rows) == len(set(rows)) == 390 and
                sum(len(numbers(v)) == 3 for v in rows) == 70 and
                all(len(numbers(v)) in (1, 3) and REPLACEMENT not in v for v in rows), 'input')
        return rows


def variant(archive, path):
    code = archive.read('code/hr.py').decode().replace('\r\n', '\n')

    def change(old, new):
        nonlocal code
        require(code.count(old) == 1, f'cannot uniquely locate {old!r}')
        code = code.replace(old, new)

    # Headless Linux Tk cannot use the SVG as a bitmap. Let the harness drive the event loop.
    change('root.iconbitmap("themes/ico/stu.svg")', 'pass')
    change('\nroot.mainloop()\n', '\nroot.update()\n')
    if path == 'wide':
        change('max_chars = 38', 'max_chars = 128')
    if path in ('multi', 'lossy'):
        change('"phone_number": tel_entry.get()', '"phone_number": encode()')
        change('tel_entry.insert(0, record["phone_number"])', 'populate(record["phone_number"])')
        change('def clear_entries():', 'def clear_entries():\n    populate("")')
    return code


def open_form(source, path):
    require_active()
    with zipfile.ZipFile(source) as archive:
        for f in archive.namelist():
            if f.startswith('code/themes/') and not f.endswith('/'):
                item = Path(f).relative_to('code')
                item.parent.mkdir(exist_ok=True, parents=True)
                item.write_bytes(archive.read(f))
        code = variant(archive, path)
    app = {}
    exec(compile(code, 'zenodo/code/hr.py', 'exec'), app)
    app['phone_fields'] = [app['tel_entry']]
    if path in ('multi', 'lossy'):
        slots.install(app, faulty=(path == 'lossy'))
    errors = []
    app['root'].report_callback_exception = lambda *exc: errors.append(exc[1])
    app['errors'] = errors
    app['root'].update()
    return app


def replace(entry, text):
    entry.delete(0, 'end')
    entry.insert(0, text)


def phones(app):
    return tuple(e.get() for e in app['phone_fields'])


def select(app, index):
    app['view_button'].invoke()
    win, = (w for w in app['root'].winfo_children() if isinstance(w, app['tk'].CTkToplevel))
    box, = (w for w in win.winfo_children() if isinstance(w, app['Listbox']))
    button, = (w for w in win.winfo_children() if isinstance(w, app['tk'].CTkButton))
    # Verify the literal phone serialization displayed in View, before re-editing.
    shown = box.get(index)
    literal = app['records'][index]['phone_number']
    require(f' - Phone number: {literal} - Start Date: ' in shown, 'View text mismatch')
    box.selection_set(index)
    button.invoke()
    require(app['selected_record_index'] == index, 'record selection failed')
    return phones(app)


def query(app, number):
    if 'search' not in app:
        return None
    replace(app['term'], number)
    app['search'].invoke()
    return app['matches'].cget('text').split()


def read_disk(app):
    """Independent parser for our comma-free fixture subset of the upstream writer."""
    lines = Path(app['data_file_name']).read_text().splitlines()
    require(lines[0] == lines[2] == '---' and len(lines) == 5, 'unexpected save file')
    records = []
    for row in csv.reader(lines[3:]):
        key, phone, start, job, amenities, hours, color, file = row
        records.append(dict(id=key, phone_number=phone, start_date=start, position=job,
                            amenities=amenities.split(' | ') if amenities else [],
                            working_hours=int(hours), uniform_color=color, file_path=file))
    return records


def other(record):
    return {k: v for k, v in record.items() if k != 'phone_number'}


def attach(app, text):
    source = Path('notes.txt').resolve()
    source.write_text(text, encoding='utf8')
    with patch.object(app['filedialog'], 'askopenfilename', return_value=str(source)), \
         patch.object(app['messagebox'], 'showinfo', return_value='ok'):
        app['upload_file']()
    source.unlink()
    return app['uploaded_files']['target']


def trip(app, path, text):
    """Use one old record as a distractor, including the middle number in the wrong slot."""
    ns = numbers(text)
    triple = len(ns) == 3
    old = dict(id='prior', phone_number=ns[1] if triple else '0000000000',
               start_date='2025-04-05', position='Designer', amenities=['Laptop'],
               working_hours=12, uniform_color='blue', file_path='')
    app['records'][:] = [old.copy()]
    app['selected_record_index'] = None
    app['uploaded_files'].clear()
    app['clear_entries']()
    replace(app['id_entry'], 'target')
    app['start_date_entry'].set_date(date(2025, 5, 6))
    app['position_var'].set('Software Engineer')
    app['working_hours_slider'].set(16)
    app['amenity_var2'].set(True)
    app['color_var'].set('red')
    file = attach(app, text) if path == 'attach' else ''
    fields = app['phone_fields']
    if len(fields) == 3:
        for widget, value in zip(fields, ns):
            replace(widget, value)
    else:
        value = {'compact': ' '.join(ns), 'attach': ns[0]}.get(path, text)
        replace(fields[0], value)
    expected = dict(id='target', start_date=app['start_date_entry'].get(),
                    position='Software Engineer', amenities=['Furniture'],
                    working_hours=16, uniform_color='red', file_path=file)
    before = phones(app)
    app['save_button'].invoke()
    first = read_disk(app)
    saved = first[1]['phone_number']
    native = select(app, 1)
    # No native import. Replace in-memory records with the parsed disk file, then reselect.
    app['records'][:] = first
    recovered = select(app, 1)
    stable = first[0] == old and other(first[1]) == expected and native == recovered
    file_text = Path(first[1]['file_path']).read_text(encoding='utf8') if first[1]['file_path'] else ''
    ordered = stable and numbers(saved) == numbers(' '.join(recovered)) == ns
    exact = stable and saved == text and (recovered == (text,) or recovered == tuple(ns)
                                           or (not triple and recovered == (text, '', '')))
    result = dict(stable=stable, order=ordered, exact=exact,
                  archive=exact or (stable and file_text == text),
                  changed_on_save=before != native)
    obs = dict(count=len(numbers(' '.join(recovered))), length=len(saved),
               file_chars=len(file_text), hours=first[1]['working_hours'],
               title_chars=len(first[1]['position']))
    if triple:
        hits = query(app, ns[1])
        obs['hits'] = '-' if hits is None else len(hits)
        editable = ns[1] in recovered[0] if len(fields) == 1 else recovered[1] == ns[1]
        manual = searchable = False
        if editable:
            if len(fields) == 1:
                pos = recovered[0].index(ns[1])
                fields[0].delete(pos, pos+10)
                fields[0].insert(pos, REPLACEMENT)
            else:
                replace(fields[1], REPLACEMENT)
            app['save_button'].invoke()
            second = read_disk(app)
            app['records'][:] = second
            edited = select(app, 1)
            target = [ns[0], REPLACEMENT, ns[2]]
            manual = (ordered and second[0] == old and other(second[1]) == expected
                      and second[1]['phone_number'] == saved.replace(ns[1], REPLACEMENT, 1)
                      and numbers(' '.join(edited)) == target)
            searchable = (manual and hits == ['target'] and query(app, REPLACEMENT) == ['target']
                          and query(app, ns[1]) == [] and query(app, REPLACEMENT[:-1]) == [])
        result.update(edit=manual, lookup=searchable)
    app['root'].update()
    if app['errors']:
        raise app['errors'][0]
    return result, obs


@contextmanager
def session(source, path):
    require_active()
    with tempfile.TemporaryDirectory() as folder, chdir(folder):
        app = open_form(source, path)
        try:
            yield app
        finally:
            root = app['root']
            for timer in root.tk.splitlist(root.tk.call('after', 'info')):
                root.tk.call('after', 'cancel', timer)
            root.destroy()


def replay(source, dest, mode):
    rows = dataset(source)
    dest.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    probe, checks = {}, []
    for path in PATHS:
        with session(source, path) as app:
            if mode == 'probe':
                _, probe[path] = trip(app, path, PROBE)
            else:
                seen = set()
                for i, text in enumerate(rows, 1):
                    kind = len(numbers(text))
                    if mode == 'smoke' and kind in seen:
                        continue
                    result, _ = trip(app, path, text)
                    checks.append(dict(row=i, kind=kind, path=path, **result))
                    seen.add(kind)
        print(path, mode, len(checks), round(time.monotonic()-start, 2), flush=True)
    target = dest / (mode + '.json')
    target.write_text(json.dumps(probe, indent=2) + '\n' if probe else
                      '[\n' + ',\n'.join(json.dumps(row) for row in checks) + '\n]\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('zip', type=Path)
    cli.add_argument('dest', type=Path)
    cli.add_argument('mode', choices=['smoke', 'probe', 'replay'])
    args = cli.parse_args()
    source, dest = args.zip.resolve(), args.dest.resolve()
    isolate_current_process(
        readable=[source], writable_files=[dest / (args.mode + '.json')], xvfb=True,
        argv=[source, dest, args.mode]
    )
    replay(source, dest, args.mode)
