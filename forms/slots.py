"""Our two HR variants. Add a second-slot lookup and a reversible three-entry editor."""
import re


def install(app, faulty):
    tk, root = app['tk'], app['root']
    fields = [app['tel_entry']]
    for slot in (2, 3):
        tk.CTkLabel(root, text=f'Phone number {slot}').grid(row=slot+3, column=2)
        entry = tk.CTkEntry(root)
        entry.grid(row=slot+3, column=3, sticky='w', padx=10)
        fields.append(entry)

    def decode(value):
        parts = re.fullmatch(r'Phone number 1: (\d{10}) - Phone number 2: (\d{10}) - Phone number 3: (\d{10})', value)
        if parts:
            return parts.groups()
        if re.fullmatch(r'\d{10} \d{10} \d{10}', value):
            return value.split()
        return (value, '', '')

    def encode():
        a, b, c = [entry.get() for entry in fields]
        if faulty or not (b or c):
            return a
        return f'Phone number 1: {a} - Phone number 2: {b} - Phone number 3: {c}'

    def populate(value):
        for field, part in zip(fields, decode(value)):
            field.delete(0, tk.END)
            field.insert(0, part)

    term = tk.CTkEntry(root)
    term.grid(row=7, column=3, sticky='w', padx=10)
    matches = tk.CTkLabel(root, text='')
    matches.grid(row=7, column=1)

    def lookup():
        found = [r['id'] for r in app['records']
                 if term.get() and decode(r['phone_number'])[1] == term.get()]
        matches.configure(text=' '.join(found))

    search = tk.CTkButton(root, text='Find by phone 2', command=lookup)
    search.grid(row=7, column=2)
    app.update(phone_fields=fields, encode=encode, populate=populate, term=term,
               search=search, matches=matches)
