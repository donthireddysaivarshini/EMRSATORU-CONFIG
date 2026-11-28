"""Report display + labels for the Nov 2026 form changes: Varshini's
"Are you uploading an Image or PDF?" question on the scales and the 0.5 answer
on VSMS / DST (scripts/apply_ayan_changes_xml.py).

Changes only `report_display` entries and adds English translation keys; it
never regenerates report_display (gen_report_config.py would drop entries for
forms published from the panel, such as vsms and vineland_v2).

    python scripts/patch_report_display_2026_11.py                  # repo files
    CHT_URL=.. CHT_USER=.. CHT_PASS=.. \
      python scripts/patch_report_display_2026_11.py --live [--apply] # live CHT
"""
import base64
import json
import os
import re
import ssl
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..')

# forms with g_supporting_docs/upload_format
UPLOAD_FORMS = ['ad8', 'cog5', 'ddst', 'dst', 'easi', 'gds15', 'moca', 'moca_assessment',
                'moca_b', 'moca_telugu', 'mse', 'phq9', 'vineland', 'vineland_v2', 'vsms']
HALF_FORMS = {'dst': 'pass', 'vsms': 'yes', 'vineland_v2': 'yes'}
HALF_LABEL = '0.5 - Can do it if given the opportunity'
DST_BANDS = 18
VSMS_BANDS = 13


def translations():
    t = {}
    for f in UPLOAD_FORMS:
        t[f'report.{f}.g_supporting_docs.upload_format'] = 'Are you uploading an Image or PDF?'
    for f in HALF_FORMS:
        t[f'report.{f}.total_half_items'] = 'Total 0.5 items (can do if given the opportunity)'
    for b in range(1, DST_BANDS + 1):
        t[f'report.dst.band_{b}_half_count'] = f'Band {b} 0.5 count'
    for f in ('vsms', 'vineland_v2'):
        for b in range(1, VSMS_BANDS + 1):
            t[f'report.{f}.band_{b}_half_count'] = f'Band {b} 0.5 count'
    return t


def patch(rd):
    """Patch a report_display dict in place; returns the forms that changed."""
    before = json.dumps(rd, sort_keys=True)
    changed = set()
    for f in UPLOAD_FORMS:
        e = rd.get(f)
        if not e:
            continue
        cm = e.setdefault('choice_map', {})
        want = {'image': 'Image', 'pdf': 'PDF'}
        if cm.get('g_supporting_docs.upload_format') != want:
            cm['g_supporting_docs.upload_format'] = want
            changed.add(f)
    for f, full in HALF_FORMS.items():
        e = rd.get(f)
        if not e:
            continue
        for key, m in e.get('choice_map', {}).items():
            if full in m and 'not_assessed' in m and m.get('half') != HALF_LABEL:
                # keep answer order: full, half, then the rest
                items = list(m.items())
                i = [k for k, _ in items].index(full) + 1
                items = [kv for kv in items if kv[0] != 'half']
                items.insert(i, ('half', HALF_LABEL))
                m.clear()
                m.update(items)
                changed.add(f)
        res = e.get('result_fields') or []
        anchor = 'total_passed_items' if full == 'pass' else 'total_yes_items'
        if anchor in res and 'total_half_items' not in res:
            res.insert(res.index(anchor) + 1, 'total_half_items')
            changed.add(f)
        if f == 'dst':
            hide = e.setdefault('hide_fields', [])
            for b in range(1, DST_BANDS + 1):
                if f'band_{b}_half_count' not in hide:
                    hide.append(f'band_{b}_half_count')
                    changed.add(f)
            hide.sort()
    assert changed or json.dumps(rd, sort_keys=True) == before
    return sorted(changed)


def add_properties(path, keys):
    text = open(path, encoding='utf-8').read()
    have = set(re.findall(r'^([^#=\s][^=]*?)\s*=', text, re.M))
    new = {k: v for k, v in keys.items() if k not in have}
    if new:
        if not text.endswith('\n'):
            text += '\n'
        text += ''.join(f'{k} = {v}\n' for k, v in sorted(new.items()))
        open(path, 'w', encoding='utf-8').write(text)
    return sorted(new)


def repo_mode():
    for rel in ('app_settings.json', 'app_settings/base_settings.json'):
        p = os.path.join(REPO, rel)
        s = json.load(open(p, encoding='utf-8'))
        print(rel, 'report_display changed for:', patch(s['report_display']) or 'none')
        with open(p, 'w', encoding='utf-8') as fh:
            json.dump(s, fh, indent=2, ensure_ascii=False)
            fh.write('\n')
    added = add_properties(os.path.join(REPO, 'translations', 'messages-en.properties'), translations())
    print('translation keys added:', len(added))


def live_mode(apply):
    base = os.environ['CHT_URL'].rstrip('/')
    auth = 'Basic ' + base64.b64encode(f"{os.environ['CHT_USER']}:{os.environ['CHT_PASS']}".encode()).decode()
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE   # self-signed cert, local network / ssh tunnel only

    def call(method, path, body=None):
        req = urllib.request.Request(base + path, method=method,
                                     data=None if body is None else json.dumps(body).encode(),
                                     headers={'Authorization': auth, 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
            return json.loads(r.read() or b'null')

    live = call('GET', '/api/v1/settings')
    new = json.loads(json.dumps(live))
    forms = patch(new['report_display'])
    changed = [k for k in new if new[k] != live.get(k)]
    assert set(changed) <= {'report_display'}, changed
    for f in new['report_display']:
        if f not in forms:
            assert new['report_display'][f] == live['report_display'][f], f
    print('report_display changed for:', forms or 'none')
    tdoc = call('GET', '/medic/messages-en')
    add = {k: v for k, v in translations().items() if tdoc.get('custom', {}).get(k) != v}
    print('translation keys to add:', len(add))
    if not apply:
        print('dry run - nothing written')
        return
    if changed:
        print('settings:', call('PUT', '/api/v1/settings?replace=true', new))
    if add:
        tdoc.setdefault('custom', {}).update(add)
        print('translations:', call('PUT', '/medic/messages-en', tdoc))
    after = call('GET', '/api/v1/settings')
    assert {k: v for k, v in after.items() if k != 'report_display'} == \
        {k: v for k, v in live.items() if k != 'report_display'}
    assert after['report_display'] == new['report_display']
    print('verified: only report_display changed')


if __name__ == '__main__':
    if '--live' in sys.argv:
        live_mode('--apply' in sys.argv)
    else:
        repo_mode()
