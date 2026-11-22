"""add_patient_unique_id.py - add the NIMS Patient Unique ID.

    python scripts/add_patient_unique_id.py            # repo forms
    python scripts/add_patient_unique_id.py a.xlsx ... # only these files

The ID is 3 letters of the patient's name, 3 of the place of birth, 3 of the
mother's name and the 4-digit year of birth, in capitals:

    Kamala Devi, born Hyderabad 1956, mother Lakshmi  ->  KAMHYDLAK1956

Only letters count (spaces, dots and initials' punctuation are skipped), so
"K. Ramesh" gives KRA. A part shorter than 3 letters is padded with X. Names
typed in a non-Latin script have no A-Z letters and give XXX for that part.
The ID stays empty until all four answers are filled in.

Where it is made:
  participant-create / participant-edit  - asks year of birth, place of birth
      and mother's name, computes `patient_unique_id` and saves it on the
      participant. Correcting a spelling on the edit form corrects the ID.
  NIMS scale forms (cog5, mse, phq9, ad8, easi, gds15) - read the ID from the
      participant, show it, and save it in every report. A participant
      registered before this change shows a reminder to complete their
      registration instead.

Idempotent: a form that already has the fields is skipped. Afterwards convert
as usual (cht --skip-dependency-check convert-contact-forms convert-app-forms).
"""
import os
import sys

import openpyxl

LOWER = 'abcdefghijklmnopqrstuvwxyz'
UPPER = LOWER.upper()
CONTACT_FORMS = ['forms/contact/participant-create.xlsx', 'forms/contact/participant-edit.xlsx']
SCALE_FORMS = [f'forms/app/{n}.xlsx' for n in ('cog5', 'mse', 'phq9', 'ad8', 'easi', 'gds15')]


def three_letters(ref):
    """XPath: first 3 A-Z letters of ref in capitals, padded with X."""
    letters = f"translate({ref}, translate({ref}, '{LOWER}{UPPER}', ''), '')"
    return f"substr(concat(translate({letters}, '{LOWER}', '{UPPER}'), 'XXX'), 0, 3)"


# helpers live outside the participant group, so they are not saved on the contact
CONTACT_HELPERS = [
    # patient name by path: the create form also has a `name` under inputs/user
    ('uid_name', three_letters('../participant/name')),
    ('uid_birthplace', three_letters('${place_of_birth}')),
    ('uid_mother', three_letters('${mother_name}')),
]
CONTACT_ID_CALC = (
    "if(normalize-space(../name) != '' and normalize-space(${place_of_birth}) != '' "
    "and normalize-space(${mother_name}) != '' and string(${year_of_birth}) != '', "
    "concat(${uid_name}, ${uid_birthplace}, ${uid_mother}, string(${year_of_birth})), '')"
)
YEAR_CONSTRAINT = (
    ". >= 1890 and . <= number(format-date(today(), '%Y')) and "
    "(string(${age}) = '' or string(${registration_date}) = '' or "
    "(number(format-date(${registration_date}, '%Y')) - . - ${age} >= -1 and "
    "number(format-date(${registration_date}, '%Y')) - . - ${age} <= 1))"
)
CONTACT_QUESTIONS = [
    {'type': 'integer', 'name': 'year_of_birth', 'label': 'Year of birth', 'required': 'yes',
     'hint': 'Four digits, e.g. 1956. If not known exactly, the year that matches the age.',
     'constraint': YEAR_CONSTRAINT,
     'constraint_message': 'Enter a 4-digit year that matches the age (within 1 year).'},
    {'type': 'string', 'name': 'place_of_birth', 'label': 'Place of birth (village / town)', 'required': 'yes'},
    {'type': 'string', 'name': 'mother_name', 'label': "Mother's name", 'required': 'yes'},
    {'type': 'calculate', 'name': 'patient_unique_id', 'calculation': CONTACT_ID_CALC},
    {'type': 'note', 'name': 'patient_unique_id_note',
     'label': '**Patient Unique ID:** ${patient_unique_id}', 'relevant': "${patient_unique_id} != ''"},
]

# Scale forms: `nims_uid` is read from the participant; `patient_unique_id` is
# the copy saved in the report (never referenced with ${} - the contact input
# of the same name would make that ambiguous).
SCALE_CALCS = [
    {'type': 'calculate', 'name': 'nims_uid', 'calculation': 'normalize-space(../inputs/contact/patient_unique_id)'},
    {'type': 'calculate', 'name': 'patient_unique_id', 'calculation': '${nims_uid}'},
]
SCALE_NOTES = [
    {'type': 'note', 'name': 'display_patient_unique_id',
     'label': '**Patient Unique ID:** ${nims_uid}', 'relevant': "${nims_uid} != ''"},
    {'type': 'note', 'name': 'missing_patient_unique_id',
     'label': '**Patient Unique ID not set yet.** Open the participant, choose Edit and fill in '
              "year of birth, place of birth and mother's name.",
     'relevant': "${nims_uid} = ''"},
]


class Sheet:
    def __init__(self, path):
        self.path = path
        self.wb = openpyxl.load_workbook(path)
        self.ws = self.wb['survey']
        self.header = [c.value for c in self.ws[1]]

    def col(self, key):
        if key not in self.header:
            self.header.append(key)
            self.ws.cell(1, len(self.header), key)
        return self.header.index(key) + 1

    def row_of(self, name, after=1):
        c = self.col('name')
        for r in range(after + 1, self.ws.max_row + 1):
            if self.ws.cell(r, c).value == name:
                return r
        raise SystemExit(f'{self.path}: expected a "{name}" row')

    def has(self, name):
        c = self.col('name')
        return any(self.ws.cell(r, c).value == name for r in range(2, self.ws.max_row + 1))

    def insert(self, row, rows):
        for i, values in enumerate(rows):
            self.ws.insert_rows(row + i)
            for key, value in values.items():
                self.ws.cell(row + i, self.col(key), value)

    def end_of_group(self, start):
        """Row of the `end group` closing the group that begins at `start`."""
        t = self.col('type')
        depth = 0
        for r in range(start, self.ws.max_row + 1):
            kind = (self.ws.cell(r, t).value or '').strip()
            if kind.startswith('begin'):
                depth += 1
            elif kind.startswith('end'):
                depth -= 1
                if depth == 0:
                    return r
        raise SystemExit(f'{self.path}: unclosed group at row {start}')

    def save(self):
        self.wb.save(self.path)


def add_contact(path):
    s = Sheet(path)
    if s.has('patient_unique_id'):
        print(f'{path}: already has patient_unique_id, skipped')
        return
    group = s.row_of('participant')
    # after "age" so the year can be checked against it
    s.insert(s.row_of('age', group) + 1, CONTACT_QUESTIONS)
    s.insert(s.end_of_group(group) + 1,
             [{'type': 'calculate', 'name': n, 'calculation': c} for n, c in CONTACT_HELPERS])
    s.save()
    print(f'{path}: added year of birth, place of birth, mother\'s name and patient_unique_id')


def add_scale(path):
    s = Sheet(path)
    if s.has('patient_unique_id'):
        print(f'{path}: already has patient_unique_id, skipped')
        return
    contact = s.row_of('contact')
    note_at = s.row_of('patient_name_display') + 1
    # bottom-up so earlier row numbers stay valid
    s.insert(note_at, SCALE_NOTES)
    s.insert(s.row_of('screened_by_name') + 1, SCALE_CALCS)
    s.insert(s.end_of_group(contact), [{'type': 'hidden', 'name': 'patient_unique_id'}])
    s.save()
    print(f'{path}: added patient_unique_id')


if __name__ == '__main__':
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    targets = sys.argv[1:] or [os.path.join(root, p) for p in CONTACT_FORMS + SCALE_FORMS]
    for p in targets:
        (add_contact if '/contact/' in p.replace(os.sep, '/') else add_scale)(p)
