"""validate_form_builder.py - checks the visual form builder's server side.

    python scripts/validate_form_builder.py

Offline: runs the real exports HTTP handler with a fake login check and a
fake CouchDB, and checks the /builder/ static files and the read-only
/forms/api/ endpoints the builder uses. Needs no CHT instance.
"""
import json
import os
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_server as es  # noqa: E402

FAILS = []


def check(name, cond, extra=''):
    print(('  ok   ' if cond else '  FAIL ') + name + (f'  [{extra}]' if extra and not cond else ''))
    if not cond:
        FAILS.append(name)


SESSIONS = {'admintok': ('medic', ['_admin']), 'chwtok': ('chw1', ['chw'])}

LIVE = {
    'form:phq9': {'_id': 'form:phq9', 'internalId': 'phq9', 'title': [{'locale': 'en', 'content': 'PHQ-9'}],
                  '_attachments': {'xml': {'content_type': 'application/xml'},
                                   'cube.png': {'content_type': 'image/png'}}},
    'form:old': {'_id': 'form:old', 'internalId': 'old', 'title': 'Old form', 'satoru_archived': {},
                 '_attachments': {'xml': {}}},
}
FILES = {('form:phq9', 'xml'): b'<h:html>phq9</h:html>', ('form:phq9', 'cube.png'): b'\x89PNG'}


class FakeCouch:
    def app_forms(self):
        return list(LIVE.values())

    def report_counts(self):
        return {'phq9': 7}

    def get_doc(self, doc_id, db=None, **params):
        return LIVE.get(doc_id)

    def get_attachment(self, doc_id, name):
        return FILES[(doc_id, name)]


def serve(builder_dir):
    def fake(token):
        return SESSIONS.get(token, (None, []))
    handler = es.make_handler('http://medic:secret@haproxy:5984/medic', '/exports',
                              require_login=True, check=fake, live_forms=False)
    srv = HTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def get(srv, path, cookie='AuthSession=admintok'):
    req = urllib.request.Request(f'http://127.0.0.1:{srv.server_port}{path}')
    if cookie:
        req.add_header('Cookie', cookie)
    try:
        r = urllib.request.build_opener(NoRedirect).open(req, timeout=10)
        return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        dist = os.path.join(tmp, 'dist')
        os.makedirs(os.path.join(dist, 'assets'))
        with open(os.path.join(dist, 'index.html'), 'w') as f:
            f.write('<!doctype html><title>Satoru Form Builder</title>')
        with open(os.path.join(dist, 'assets', 'app.js'), 'w') as f:
            f.write('console.log(1)')
        with open(os.path.join(tmp, 'secret.txt'), 'w') as f:
            f.write('outside the builder')

        es.BUILDER_DIR = dist
        srv = serve(dist)

        print('builder static files')
        status, headers, body = get(srv, '/exports/builder/')
        check('index served to an admin', status == 200 and b'Satoru Form Builder' in body, status)
        check('index is text/html', headers.get('Content-Type', '').startswith('text/html'))
        status, headers, _ = get(srv, '/exports/builder/assets/app.js')
        check('asset served with JS type', status == 200 and headers.get('Content-Type', '').startswith('text/javascript'))
        check('never cached (patient-data rule)', headers.get('Cache-Control') == 'no-store')
        check('never framed', headers.get('X-Frame-Options') == 'DENY')
        status, headers, _ = get(srv, '/exports/builder')
        check('bare /builder redirects to /builder/', status == 303 and headers.get('Location') == '/exports/builder/')
        status, _, _ = get(srv, '/exports/builder/missing.js')
        check('missing file -> 404', status == 404)
        for attempt in ('/exports/builder/../secret.txt', '/exports/builder/%2e%2e/secret.txt',
                        '/exports/builder/assets/../../secret.txt'):
            status, _, body = get(srv, attempt)
            check(f'no path traversal: {attempt}', status == 404 and b'outside' not in body, status)
        status, headers, _ = get(srv, '/exports/builder/', cookie=None)
        check('not logged in -> CHT login', status == 302 and '/medic/login' in headers.get('Location', ''))
        status, _, _ = get(srv, '/exports/builder/', cookie='AuthSession=chwtok')
        check('non-admin -> 403', status == 403)

        print('read-only API')
        fake = FakeCouch()
        panel_cells = [c for c in (srv.RequestHandlerClass._forms_api.__closure__ or [])
                       if isinstance(c.cell_contents, es.forms_panel.Panel)]
        check('handler uses one forms panel', len(panel_cells) == 1)
        panel_cells[0].cell_contents.couch = fake

        status, _, body = get(srv, '/exports/forms/api/session')
        data = json.loads(body)
        check('session: user + csrf', status == 200 and data['user'] == 'medic' and len(data['csrf']) > 20, body)
        check('csrf matches the forms panel token',
              data['csrf'] == panel_cells[0].cell_contents.csrf('admintok'))

        status, _, body = get(srv, '/exports/forms/api/forms')
        forms = json.loads(body)['forms'] if status == 200 else []
        ids = [f['id'] for f in forms]
        check('lists live forms', ids == ['old', 'phq9'], body)
        phq = next((f for f in forms if f['id'] == 'phq9'), {})
        check('title, report count, media', phq.get('title') == 'PHQ-9' and phq.get('reports') == 7
              and phq.get('media') == ['cube.png'], phq)
        check('archived flag', next((f for f in forms if f['id'] == 'old'), {}).get('archived') is True)

        status, headers, body = get(srv, '/exports/forms/api/form?id=phq9')
        check('form XML', status == 200 and body == b'<h:html>phq9</h:html>'
              and headers.get('Content-Type', '').startswith('application/xml'), status)
        status, _, body = get(srv, '/exports/forms/api/form?id=nope')
        check('unknown form -> 400 JSON', status == 400 and 'not found' in json.loads(body)['error'])
        status, _, _ = get(srv, '/exports/forms/api/form?id=../../_users')
        check('bad form id refused', status == 400)
        status, headers, body = get(srv, '/exports/forms/api/form-media?id=phq9&name=cube.png')
        check('form media', status == 200 and body == b'\x89PNG' and headers.get('Content-Type') == 'image/png')
        status, _, _ = get(srv, '/exports/forms/api/form-media?id=phq9&name=xml')
        check('form XML not readable as media', status == 400)
        status, headers, _ = get(srv, '/exports/forms/api/forms', cookie=None)
        check('API needs login', status == 302)
        status, _, _ = get(srv, '/exports/forms/api/forms', cookie='AuthSession=chwtok')
        check('API refuses non-admins', status == 403)
        srv.shutdown()

    print('review: formulas compared by meaning')
    sf = es.forms_panel.same_formula
    check('relative vs absolute path is the same', sf('/data/patient_uuid', '../inputs/contact/_id', '/data/inputs/contact/_id'))
    check('spacing around paths is the same', sf('/data/g/x', "if(. = '',  /data/n , .)", "if(. = '', /data/n , .)"))
    check('a changed cut-off is a change', not sf('/data/a', 'number(/data/q)<90', 'number(/data/q)<80'))
    check('spaces inside text are a change', not sf('/data/a', "if(x = 'a b', 1, 0)", "if(x = 'ab', 1, 0)"))
    check('../ resolves from the field', sf('/data/g/a', '../b', '/data/g/b') and not sf('/data/g/a', '../b', '/data/b'))

    print('\nALL PASSED' if not FAILS else f'\n{len(FAILS)} FAILED: {FAILS}')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
