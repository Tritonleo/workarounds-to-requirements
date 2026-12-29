"""Post-hoc diagnostic collision. Save normally, introduce a copy error only on edit."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import isolate_current_process

from replay import PROBE, REPLACEMENT, dataset, numbers, query, session, trip


def inject(app):
    original = app['encode']

    def copy_error():
        value = original()
        if app['selected_record_index'] is not None and len(numbers(value)) == 3:
            # A misplaced slot on update, not on insert. Keep length and labels unchanged.
            return value[:-10] + app['phone_fields'][1].get()
        return value

    app['encode'] = copy_error


def exercise(archive):
    inputs = [text for text in dataset(archive) if len(numbers(text)) == 3]
    runs = {}
    for mode in ('multi', 'copy_error'):
        data = []
        with session(archive, 'multi') as app:
            if mode == 'copy_error':
                inject(app)
            for text in [PROBE] + inputs:
                result, visible = trip(app, 'multi', text)
                a, b, c = numbers(text)
                saved = app['records'][1]['phone_number']
                data.append(dict(visible=visible, initial_exact=result['exact'],
                                 correct_lookup=query(app, REPLACEMENT) == ['target'] and query(app, b) == [],
                                 same_length=len(saved) == len(text),
                                 preserved_neighbors=numbers(saved) == [a, REPLACEMENT, c],
                                 full_task=result['lookup']))
        runs[mode] = data
    report = dict(n=len(inputs),
                  same_probe=runs['multi'][0]['visible'] == runs['copy_error'][0]['visible'],
                  same_observations=sum(a['visible'] == b['visible']
                                        for a, b in zip(runs['multi'][1:], runs['copy_error'][1:], strict=True)))
    for mode, rows in runs.items():
        report[mode] = dict(probe=rows[0], counts={k: sum(r[k] for r in rows[1:])
                                                  for k in rows[0] if k != 'visible'})
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    archive, dest = args.archive.resolve(), args.dest.resolve()
    isolate_current_process(
        readable=[archive], writable_files=[dest / 'stress.json'], xvfb=True,
        argv=[archive, dest]
    )
    result = exercise(archive)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'stress.json').write_text(json.dumps(result, indent=2) + '\n')
    print(result)
