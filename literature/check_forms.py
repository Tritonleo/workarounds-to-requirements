"""Recheck aggregate counts and a bounded representation test. Python 3.10+.
No third-party libraries, no program from the archive is executed.
Usage: python check_forms.py [path to workarounds-in-software-forms.zip]
Source: MohammadAmin Zaheri, Workarounds in Software Forms (CC BY 4.0).
https://doi.org/10.5281/zenodo.14292103
"""
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import urllib.request
import zipfile
url='https://zenodo.org/api/records/14292103/files/workarounds-in-software-forms.zip/content'
raw=Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else urllib.request.urlopen(url,timeout=60).read()
assert hashlib.md5(raw).hexdigest()=='dc66acc5d4516d48ec29325e2af1b967','Check dataset version'
archive=zipfile.ZipFile(io.BytesIO(raw))
def rows(name):
    return list(csv.DictReader(io.StringIO(archive.read(name).decode('utf-8-sig'))))
labels=rows('user_workaround_data.csv')
group=collections.Counter((r['Participant'],r['FormType'],r['RecordID']) for r in labels)
counts=collections.Counter(r['WorkaroundType']for r in labels)
hr=[r['Phone number'] for f in archive.namelist() if f.startswith('data/HR/') and f.endswith('.csv') for r in rows(f)]
code=archive.read('code/hr.py').decode('utf-8')
limit=int(re.search(r'^max_chars = (\d+)',code,re.M).group(1))
assert all(x in code for x in ['char_string_var.set(value[:max_chars])','char_string_var.trace_add("write", limit_char)','tel_entry = tk.CTkEntry(root, textvariable=char_string_var)','"phone_number": tel_entry.get()'])
# Model only the string truncation policy. No claim about GUI events or how participants actually typed.
def numbers(text):
    return re.findall(r'(?<!\d)[0-9]{10}(?!\d)',text)
triple=[v for v in hr if len(numbers(v))==3]
assert all(v==' - '.join(f'Phone number {j}: {n}' for j,n in enumerate(numbers(v),1)) for v in triple)
assert all(re.fullmatch('[0-9]{10}',v) or v in triple for v in hr)
def check(subset):
    return {'n':len(subset),'as_is_all_numbers_preserved':sum(numbers(v[:limit])==numbers(v) for v in subset),
            'space_separated_all_numbers_preserved':sum(numbers(' '.join(numbers(v))[:limit])==numbers(v) for v in subset),
            'as_is_exact_text_preserved':sum(v[:limit]==v for v in subset),
            'space_separated_exact_text_preserved':sum(' '.join(numbers(v))[:limit]==v for v in subset)}
report={'source':url,'archive_sha256':hashlib.sha256(raw).hexdigest(),'label_rows':len(labels),
        'participant_count':len({r['Participant'] for r in labels}),'type_counts':dict(counts),
        'participant_form_record_keys':len(group),'rows_per_key':dict(collections.Counter(group.values())),
        'hr_max_chars':limit,'hr_input_lengths':dict(collections.Counter(map(len,hr))),
        'hr_all':check(hr),'hr_three_numbers':check(triple),
        'hr_three_numbers_compact_lengths':sorted(set(len(' '.join(numbers(v))) for v in triple))}
print(json.dumps(report,ensure_ascii=False,indent=2))
