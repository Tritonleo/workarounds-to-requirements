"""Drive original Tk callbacks in a virtual display. Capture observations before judging."""
import csv
from datetime import date
from pathlib import Path
import re

from generate import TOPICS, after
from variants import SCORES, set_text


def put_topics(app, path, topics):
    widget = app['topics_menu']
    if path == 'menu':
        widget._dropdown_callback(TOPICS[topics[0]])
    else:
        assert widget.cget('state') == 'normal'
        sep = ', ' if path in ('comma', 'quoted') else ' | '
        set_text(widget._entry, sep.join(TOPICS[x] for x in topics))


def put_score(app, path, k, value):
    if path == 'slider':
        if value != '':
            app[k+'_scale'].set(value)
    elif path in ('spin', 'expanded'):
        set_text(app[k+'_spinbox'].entry, value)
    else:
        set_text(app[k+'_entry'], value)


def begin(app, domain, path, values):
    app['records'].clear()
    app['selected_record_index'] = None
    app['clear_entries']()
    if domain == 'REG':
        set_text(app['id_entry'], 'fixture')
        set_text(app['email_entry'], 'fixture@example.org')
        app['meal_pref_var'].set('Fish')
        app['website_rating_slider'].set(4)
        app['reminder_date_entry'].set_date(date(2025, 5, 6))
        app['prev_particip_spinbox'].set(2)
        put_topics(app, path, values)
    else:
        set_text(app['student_id_entry'], 'fixture')
        for k, v in zip(SCORES, values, strict=True):
            put_score(app, path, k, v)


def read_widget(app, domain, path):
    if domain == 'REG':
        return (app['id_entry'].get(), app['email_entry'].get(), app['meal_pref_var'].get(),
                'Yes' if app['allergic_var'].get() else 'No', app['topics_menu'].get(),
                str(int(app['website_rating_slider'].get())), app['reminder_date_entry'].get(),
                str(app['prev_particip_spinbox'].get()))
    if path == 'slider':
        scores = [str(int(app[k+'_scale'].get())) for k in SCORES]
    elif path in ('spin', 'expanded'):
        scores = [app[k+'_spinbox'].entry.get() for k in SCORES]
    else:
        scores = [app[k+'_entry'].get() for k in SCORES]
    feedback = app['feedback_text'].get('1.0', 'end-1c') if 'feedback_text' in app else ' | '.join(app['get_feedback']())
    return (app['student_id_entry'].get(), *scores, feedback, 'Yes' if app['flag_var'].get() else 'No',
            app['uploaded_files'].get('fixture', ''))


def save_select(app, domain, path):
    app['save_button'].invoke()
    lines = Path(app['data_file_name']).read_text().splitlines()
    if len(lines) != 4 or lines[0] != lines[2] or lines[0] != '---':
        raise RuntimeError('Unexpected file header or record count')
    disk = tuple(next(csv.reader([lines[3]])))
    app['view_button'].invoke()
    win, = (w for w in app['root'].winfo_children() if isinstance(w, app['tk'].CTkToplevel))
    box, = (w for w in win.winfo_children() if isinstance(w, app['Listbox']))
    button, = (w for w in win.winfo_children() if isinstance(w, app['tk'].CTkButton))
    box.selection_set(0)
    try:
        button.invoke()
    except TypeError as exc:
        # The unmodified TA3 control calls int(None) when a saved spinbox was empty.
        if path != 'spin' or 'NoneType' not in str(exc) or 'None' not in disk[1:5]:
            raise
        win.destroy()
        return disk, None
    if app['selected_record_index'] != 0:
        raise RuntimeError('selection failed')
    return disk, read_widget(app, domain, path)


def exercise(app, domain, path, case):
    values, op = case
    begin(app, domain, path, values)
    first = save_select(app, domain, path)
    events = [first]
    if first[1] is not None:
        new, _ = after(domain, case)
        if op == 'flag':
            app['allergic_check' if domain == 'REG' else 'flag_check'].select()
        elif domain == 'REG':
            put_topics(app, path, new)
        else:
            put_score(app, path, 'q2', new[1])
            put_score(app, path, 'grade', new[3])
        events.append(save_select(app, domain, path))
    app['root'].update()
    if app['errors']:
        raise app['errors'][0]
    return events


def fmt(v, flag):
    return '/'.join(str(x) if x != '' else '_' for x in v) + '|' + str(flag)


def display(domain, fields):
    if fields is None:
        return 'ERR:select'
    if len(fields) != 8:
        return 'ERR:columns'
    f = fields[3 if domain == 'REG' else 6]
    if f not in ('No', 'Yes') or fields[0] != 'fixture':
        return 'ERR:metadata'
    if domain == 'REG':
        if fields[1:3] != ('fixture@example.org', 'Fish') or fields[5:] != ('4', '2025-05-06', '2'):
            return 'ERR:metadata'
        try:
            v = tuple(TOPICS.index(s.strip()) for s in re.split('[|,]', fields[4]))
        except ValueError:
            return 'ERR:token'
    else:
        if fields[5] or fields[7]:
            return 'ERR:metadata'
        v = fields[1:5]
    return fmt(v, int(f == 'Yes'))


def project(domain, case, events):
    expected = [(case[0], 0), after(domain, case)]
    log = []
    for (disk, gui), (values, flag) in zip(events, expected):
        a, b = display(domain, disk), display(domain, gui)
        log.append(dict(wanted=fmt(values, flag), observed=a if a == b else f'file={a},ui={b}'))
    return log
