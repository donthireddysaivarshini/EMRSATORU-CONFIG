"""Tiny stand-in for CHT's CouchDB, for testing the exports service + form
builder locally when the real CHT stack is not running.

Serves the app forms in <forms_dir> (*.xml + <name>-media/ images) as
form:<id> docs, an empty report count view and an in-memory history db.
Accepts PUTs in memory (nothing is written to disk).

usage: python scripts/fake_couch.py forms/app [port]   (see form-builder/README.md)
"""
import json
import mimetypes
import os
import re
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FORMS = sys.argv[1]
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 5999
MEMORY = {}  # (db, id) -> doc


def title_of(xml):
    m = re.search(r'<h:title>([^<]*)</h:title>', xml)
    return m.group(1) if m else ''


def form_doc(form_id):
    path = os.path.join(FORMS, f'{form_id}.xml')
    if not os.path.isfile(path):
        return None
    with open(path, encoding='utf-8') as f:
        xml = f.read()
    atts = {'xml': {'content_type': 'application/xml', 'length': len(xml)}}
    media = os.path.join(FORMS, f'{form_id}-media')
    for root, _, files in os.walk(media):
        for name in files:
            atts[name] = {'content_type': mimetypes.guess_type(name)[0] or 'application/octet-stream'}
    return {'_id': f'form:{form_id}', '_rev': '1-fake', 'type': 'form', 'internalId': form_id,
            'title': title_of(xml) or form_id, '_attachments': atts}


def attachment(form_id, name):
    if name == 'xml':
        with open(os.path.join(FORMS, f'{form_id}.xml'), 'rb') as f:
            return f.read()
    for root, _, files in os.walk(os.path.join(FORMS, f'{form_id}-media')):
        if name in files:
            with open(os.path.join(root, name), 'rb') as f:
                return f.read()
    return None


class H(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        sys.stderr.write('  couch %s\n' % (fmt % args))

    def send(self, status, body, ctype='application/json'):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def do_HEAD(self):
        self.send(200, b'{}')

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        parts = [urllib.parse.unquote(p) for p in u.path.strip('/').split('/')]
        if parts == ['medic', '_all_docs']:
            ids = sorted(n[:-4] for n in os.listdir(FORMS) if n.endswith('.xml'))
            rows = [{'id': f'form:{i}', 'key': f'form:{i}', 'doc': form_doc(i)} for i in ids]
            return self.send(200, {'rows': rows})
        if parts[:2] == ['medic', '_design']:
            return self.send(200, {'rows': []})
        if parts[0] == 'satoru-forms-history' and parts[1:] == ['_all_docs']:
            rows = [{'id': k[1], 'doc': v} for k, v in MEMORY.items() if k[0] == 'satoru-forms-history']
            return self.send(200, {'rows': rows})
        if len(parts) == 2 and parts[0] == 'medic' and parts[1].startswith('form:'):
            doc = MEMORY.get(('medic', parts[1])) or form_doc(parts[1][5:])
            return self.send(200, doc) if doc else self.send(404, {'error': 'not_found'})
        if len(parts) == 3 and parts[0] == 'medic' and parts[1].startswith('form:'):
            data = attachment(parts[1][5:], parts[2])
            if data is None:
                return self.send(404, {'error': 'not_found'})
            return self.send(200, data, mimetypes.guess_type(parts[2])[0] or 'application/xml')
        if len(parts) == 2:
            doc = MEMORY.get((parts[0], parts[1]))
            return self.send(200, doc) if doc else self.send(404, {'error': 'not_found'})
        return self.send(404, {'error': 'not_found'})

    def do_PUT(self):
        parts = [urllib.parse.unquote(p) for p in urllib.parse.urlparse(self.path).path.strip('/').split('/')]
        length = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(length) if length else b''
        if len(parts) == 2:
            try:
                MEMORY[(parts[0], parts[1])] = json.loads(body or b'{}')
            except ValueError:
                pass
        return self.send(201, {'ok': True, 'id': parts[-1], 'rev': '2-fake'})


print(f'fake CouchDB on http://127.0.0.1:{PORT} serving {FORMS}')
ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
