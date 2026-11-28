"""apply_ayan_changes_xml.py - put Ayan's form changes onto Varshini's
standardized forms (Nov 2026). Her forms are now edited as XML directly
(scripts/standardize_*_scales.py, build_participant_forms.py), so these
changes are made in the XML too; the .xlsx files are no longer the source.

    python scripts/apply_ayan_changes_xml.py        # repo forms

1. Patient Unique ID on the six NIMS scales (ad8, cog5, easi, gds15, mse,
   phq9). Her registration form makes `patient_unique_id` on the participant;
   each scale now reads it (inputs/contact/patient_unique_id), shows it under
   the CR number in "Patient details & consent", and saves it in the report as
   `patient_unique_id` (helper `nims_uid` is hidden on the report). A
   participant without an ID gets a reminder to complete the registration.

2. 0.5 answer on VSMS (vsms, vineland_v2) and DST: "0.5 - Can do it if given
   the opportunity", worth half of a Yes / Pass.
     VSMS: item score W -> W/2; band score = (Yes + 0.5 x half) x multiplier;
           raw score = Yes + 0.5 x half
     DST:  earned months = (Pass + 0.5 x half) x months per item
   Yes / Pass counts stay plain counts; band_N_half_count / total_half_items
   count the half answers.

3. VSMS item 27 reads "Plays with other children".

0. Upload rules written as \\'image\\' by the standardize scripts are fixed;
   with the backslashes the form does not open at all in CHT.

5. Pre-filled boxes (patient name, CR, age, staff name, dates) used
   setvalue on odk-instance-first-load, which CHT never fires; they now use
   calculate="if(. = '', value, .)", the pattern the repo's tests require.

4. Child scales (dst, vsms, vineland, vineland_v2, ddst): show the patient
   details / consent / timing / Image-or-PDF questions that
   standardize_child_scales.py added but never put on screen, and bring back
   the child's date of birth question (contacts do not store a date of birth;
   estimating it from age in whole years breaks DQ / SQ).

Idempotent: a form that already has a change is skipped.
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'forms', 'app')
UID_FORMS = ['ad8', 'cog5', 'easi', 'gds15', 'mse', 'phq9']
VSMS_FORMS = ['vsms', 'vineland_v2']   # `vineland` (v1) scores by a whole-number lookup table
DST_FORMS = ['dst']
HALF = 'half'
HALF_LABEL = '0.5 - Can do it if given the opportunity'


def once(text, old, new, what):
    n = text.count(old)
    if n != 1:
        raise SystemExit(f'{what}: expected exactly one match, found {n}')
    return text.replace(old, new)


def add_binds(text, binds):
    """New binds go on their own lines just before </model>."""
    i = text.rfind('</model>')
    if i < 0:
        raise SystemExit('no </model>')
    i = text.rfind('\n', 0, i) + 1
    return text[:i] + ''.join(f'      {b}\n' for b in binds) + text[i:]


# --- 1. Patient Unique ID -------------------------------------------------
def add_uid(text, form):
    if '/data/nims_uid' in text:
        return text, None
    text = once(text, '<cr_no/>\n            </contact>',
                '<cr_no/>\n              <patient_unique_id/>\n            </contact>', f'{form} contact inputs')
    text = once(text, '<screened_by_name/>', '<screened_by_name/>\n          <nims_uid/>\n          <patient_unique_id/>',
                f'{form} screened_by_name')
    text = once(text, '<patient_cr_confirm/>',
                '<patient_cr_confirm/>\n            <display_patient_unique_id/>\n            <missing_patient_unique_id/>',
                f'{form} g_patient instance')
    text = add_binds(text, [
        '<bind nodeset="/data/inputs/contact/patient_unique_id" type="string"/>',
        '<bind nodeset="/data/nims_uid" type="string" calculate="normalize-space(../inputs/contact/patient_unique_id)"/>',
        '<bind nodeset="/data/patient_unique_id" type="string" calculate=" /data/nims_uid "/>',
        '<bind nodeset="/data/g_patient/display_patient_unique_id" readonly="true()" type="string" relevant=" /data/nims_uid  != \'\'"/>',
        '<bind nodeset="/data/g_patient/missing_patient_unique_id" readonly="true()" type="string" relevant=" /data/nims_uid  = \'\'"/>',
    ])
    body = text.index('<h:body')
    m = re.compile(r'(<input ref="/data/g_patient/patient_cr_confirm">.*?</input>\n)', re.S).search(text, body)
    if not m:
        raise SystemExit(f'{form}: no patient_cr_confirm question')
    notes = (
        '      <input ref="/data/g_patient/display_patient_unique_id">\n'
        '        <label>**Patient Unique ID:** <output value=" /data/nims_uid "/></label>\n'
        '      </input>\n'
        '      <input ref="/data/g_patient/missing_patient_unique_id">\n'
        "        <label>**Patient Unique ID not set yet.** Open the participant, choose Edit and fill in "
        "year of birth, place of birth and mother's name.</label>\n"
        '      </input>\n')
    text = text[:m.end()] + notes + text[m.end():]
    return text, 'Patient Unique ID shown and saved'


# --- 2. half credit -------------------------------------------------------
def add_choice(text, list_id, after_name):
    m = re.search(r'<instance id="%s">\s*<root>(.*?)</root>' % list_id, text, re.S)
    if not m:
        raise SystemExit(f'no {list_id} instance')
    if f'<name>{HALF}</name>' in m.group(1):
        return text, False
    item = re.search(r'(\s*)<item>\s*<name>%s</name>.*?</item>' % after_name, m.group(1), re.S)
    pos = m.start(1) + item.end()
    indent = item.group(1)
    new = f'{indent}<item>{indent}  <name>{HALF}</name>{indent}  <label>{HALF_LABEL}</label>{indent}</item>'
    return text[:pos] + new + text[pos:], True


def add_half(text, form, full, count):
    text, added = add_choice(text, f'{"vsms" if full == "yes" else "dst"}_response', full)
    if not added:
        return text, None
    bands = sorted(int(b) for b in re.findall(r'<bind nodeset="/data/band_(\d+)_%s"' % count, text))
    if not bands:
        raise SystemExit(f'{form}: no band_N_{count} binds')
    new_binds = []
    for b in bands:
        m = re.search(r'<bind nodeset="/data/band_%d_%s" type="string" calculate="([^"]*)"/>' % (b, count), text)
        calc = m.group(1)
        test = "= '%s', 1, 0)" % full
        if test not in calc:
            raise SystemExit(f'{form}: unexpected band_{b}_{count}')
        new_binds.append('<bind nodeset="/data/band_%d_half_count" type="string" calculate="%s"/>'
                         % (b, calc.replace(test, "= '%s', 1, 0)" % HALF)))
        text = once(text, f'<band_{b}_{count}/>', f'<band_{b}_{count}/>\n          <band_{b}_half_count/>',
                    f'{form} band_{b} node')
    total = '<total_%s_items/>' % ('yes' if full == 'yes' else 'passed')
    text = once(text, total, total + '\n          <total_half_items/>', f'{form} total node')
    new_binds.append('<bind nodeset="/data/total_half_items" type="string" calculate="%s"/>'
                     % '  + '.join(' /data/band_%d_half_count ' % b for b in bands))

    def sub(pattern, repl, expect):
        nonlocal text
        text, n = re.subn(pattern, repl, text)
        if n != expect:
            raise SystemExit(f'{form}: {pattern} matched {n}, expected {expect}')

    if full == 'yes':
        n_items = len(re.findall(r'<bind nodeset="/data/item_\d+_score"', text))
        sub(r'calculate="if\( (/data/[a-z0-9_]+/item_\d+)  = \'yes\', ([\d.]+), 0\)"',
            lambda m: 'calculate="if( %s  = \'yes\', %s, if( %s  = \'%s\', %s div 2, 0))"'
                      % (m.group(1), m.group(2), m.group(1), HALF, m.group(2)), n_items)
        sub(r'calculate="round\( /data/band_(\d+)_yes_count  \*',
            lambda m: 'calculate="round(( /data/band_%s_yes_count  + 0.5 *  /data/band_%s_half_count ) *'
                      % (m.group(1), m.group(1)), len(bands))
        sub(r'<bind nodeset="/data/raw_score" type="string" calculate=" /data/total_yes_items "/>',
            '<bind nodeset="/data/raw_score" type="string" calculate=" /data/total_yes_items  + 0.5 *  /data/total_half_items "/>', 1)
    else:
        sub(r'calculate=" /data/band_(\d+)_passed_count  \*',
            lambda m: 'calculate="( /data/band_%s_passed_count  + 0.5 *  /data/band_%s_half_count ) *'
                      % (m.group(1), m.group(1)), len(bands))
    text = add_binds(text, new_binds)
    return text, f'0.5 answer added ({len(bands)} bands)'


def fix_q27(text, form):
    old, new = '<label>27. Plays with own hands</label>', '<label>27. Plays with other children</label>'
    if new in text:
        return text, None
    return once(text, old, new, f'{form} item 27'), 'item 27 relabelled'


# --- 4. child scales: finish standardize_child_scales.py ---------------------
CHILD_FORMS = ['dst', 'vsms', 'vineland', 'vineland_v2', 'ddst']
DOB_HINT = 'Contacts do not store date of birth, so it is captured here.'


def her_blocks():
    """The question blocks standardize_child_scales.py meant to insert, read
    from that script so the text stays exactly hers."""
    import ast
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'standardize_child_scales.py'),
               encoding='utf-8').read()
    out = {}
    for n in ast.walk(ast.parse(src)):
        if (isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)
                and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id in ('new_patient_body', 'timing_end_body', 'new_supporting_docs')):
            out[n.targets[0].id] = n.value.value
    assert len(out) == 3, sorted(out)
    return out


def fix_child_scale(text, form):
    """standardize_child_scales.py added the patient/consent, timing and upload
    questions to the model but looked for `<group appearance="field-list"
    ref=...>` headers that these forms do not have, so the questions never
    reached the screen; and it replaced the child's date of birth question with
    an estimate from the registered age in whole years (a 23-month-old
    registered as age 1 would be scored as 12 months). This inserts her blocks
    where she meant them and restores the date of birth question."""
    done = []
    g = 'g_meta' if form == 'ddst' else 'g_child'
    blocks = her_blocks()
    body = text.index('<h:body')
    if 'ref="/data/g_patient">' not in text[body:]:
        anchor = '    <group ref="/data/g_meta">' if form == 'ddst' else '    <group ref="/data/g_intro">'
        text = once(text, anchor, blocks['new_patient_body'] + '\n' + anchor, f'{form} first group')
        done.append('patient details, consent and start time shown')
    body = text.index('<h:body')
    if 'ref="/data/g_timing_end">' not in text[body:]:
        m = re.compile(r'    <group ref="/data/g_supporting_docs">.*?\n    </group>\n', re.S).search(text, body)
        if not m:
            raise SystemExit(f'{form}: no supporting docs group')
        text = text[:m.start()] + blocks['timing_end_body'] + '\n' + blocks['new_supporting_docs'] + '\n' + text[m.end():]
        done.append('end time and Image/PDF upload shown')
    if f'<input ref="/data/{g}/child_dob">' not in text[text.index('<h:body'):]:
        if form == 'ddst':
            bind = (f'<bind nodeset="/data/g_meta/child_dob" type="date" required="true()" '
                    f'constraint=". &lt;=  /data/g_meta/test_date " '
                    f'jr:constraintMsg="Date of birth must be on or before the test date."/>')
        else:
            bind = (f'<bind nodeset="/data/g_child/child_dob" type="date" required="true()" '
                    f'constraint=". &lt;=  /data/g_child/assessment_date  and  /data/g_child/assessment_date  - . &lt;= 5479" '
                    f'jr:constraintMsg="Date of birth must be on or before the assessment date, and the child must be '
                    f'15 years or younger on that date."/>')
        text, n = re.subn(r'<bind nodeset="/data/%s/child_dob"[^>]*/>' % g, bind, text)
        if n != 1:
            raise SystemExit(f'{form}: child_dob bind matched {n}')
        dob_q = (f'      <input ref="/data/{g}/child_dob">\n        <label>Child date of birth</label>\n'
                 f'        <hint>{DOB_HINT}</hint>\n      </input>\n')
        warn = f'      <input ref="/data/{g}/dob_warning">'
        body = text.index('<h:body')
        i = text.index(warn, body)
        text = text[:i] + dob_q + text[i:]
        done.append('child date of birth question restored')
    return text, '; '.join(done) or None


def fix_escaped_quotes(text, form):
    """standardize_*_scales.py wrote the upload rules as ../upload_format =
    \\'image\\' (a literal backslash before each quote). CHT cannot evaluate
    that, so the whole form fails with "Error rendering form"."""
    bad = "\\'"
    if bad not in text:
        return text, None
    lines = [l for l in text.splitlines() if bad in l]
    if not all('upload_format' in l for l in lines):
        raise SystemExit(f'{form}: unexpected backslash quotes outside the upload rules')
    return text.replace(bad, "'"), f'fixed {len(lines)} upload rules that stopped the form opening'


def fix_first_load(text, form):
    """CHT opens every form with a pre-filled instance, so setvalue on
    odk-instance-first-load never fires and the name / CR / age / staff boxes
    stay empty (tests/forms/static.spec.js). Use the repo's pattern instead: a
    calculate that fills the box only while it is empty."""
    sets = re.findall(r'[ \t]*<setvalue ref="([^"]+)" value="([^"]*)" event="odk-instance-first-load"/>\n?', text)
    if not sets:
        return text, None
    for ref, value in sets:
        # the value may read a contact field the form never loaded (vsms and
        # vineland_v2 had no inputs/contact/age); load it
        for field in re.findall(r'/data/inputs/contact/([a-z_]+)', value):
            if not re.search(r'<contact>.*?<%s/>.*?</contact>' % field, text, re.S):
                text = once(text, '            </contact>', f'              <{field}/>\n            </contact>',
                            f'{form} contact inputs')
                text = add_binds(text, [f'<bind nodeset="/data/inputs/contact/{field}" type="string"/>'])
        m = re.search(r'<bind nodeset="%s"([^>]*)/>' % re.escape(ref), text)
        if not m:
            raise SystemExit(f'{form}: no bind for {ref}')
        if ' calculate="' not in m.group(1):
            text = text.replace(m.group(0), '<bind nodeset="%s"%s calculate="if(. = \'\', %s, .)"/>'
                                % (ref, m.group(1), value.strip()), 1)
    text = re.sub(r'[ \t]*<setvalue ref="[^"]+" value="[^"]*" event="odk-instance-first-load"/>\n?', '', text)
    return text, f'{len(sets)} pre-filled boxes made to work in CHT'


def update(form):
    path = os.path.join(ROOT, f'{form}.xml')
    text = open(path, encoding='utf-8').read()
    done = []
    steps = [lambda t: fix_escaped_quotes(t, form), lambda t: fix_first_load(t, form)]
    if form in CHILD_FORMS:
        steps.append(lambda t: fix_child_scale(t, form))
    if form in UID_FORMS:
        steps.append(lambda t: add_uid(t, form))
    if form in VSMS_FORMS:
        steps += [lambda t: add_half(t, form, 'yes', 'yes_count'), lambda t: fix_q27(t, form)]
    if form in DST_FORMS:
        steps.append(lambda t: add_half(t, form, 'pass', 'passed_count'))
    for step in steps:
        text, msg = step(text)
        if msg:
            done.append(msg)
    if done:
        open(path, 'w', encoding='utf-8').write(text)
    print(f'{form}: ' + ('; '.join(done) if done else 'nothing to change'))


if __name__ == '__main__':
    every = sorted(f[:-4] for f in os.listdir(ROOT) if f.endswith('.xml'))
    for form in sys.argv[1:] or every:
        update(form)
