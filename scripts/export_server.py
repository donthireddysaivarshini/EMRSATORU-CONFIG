"""export_server.py - point-and-click UI for the Excel exports.

A tiny local web page so nobody has to type a command. Same exporter as
scripts/export_emr.py (identical output), just driven from a browser:

    python scripts/export_server.py --url "https://medic:PASSWORD@HOST:10443/medic"

then open http://127.0.0.1:8095

  * "All participants"        -> all-workbook
  * pick a camp               -> camp-workbook=<id>
  * pick a participant        -> participant-report=<id>

Stdlib only (plus openpyxl/requests, already required by export_emr).
Read-only: only GET requests are made against CouchDB.

The CouchDB URL (with its password) stays on the server side - it is never
sent to the browser.

Login: every request must carry the browser's CHT login cookie (AuthSession)
belonging to a CHT admin. The cookie is checked against CouchDB's /_session
on every request, WITHOUT the service password, so only a real logged-in
admin gets through. No/expired cookie -> sent to the CHT login page; logged in
but not an admin -> 403; CouchDB unreachable -> 503 (never let through).
--no-login exists only for running on your own machine and refuses to start
unless bound to localhost.
"""

import argparse
import hashlib
import html
import io
import json
import os
import sys
import tempfile
import urllib.parse
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests

from emr_common import EmrDb, classify_contacts, is_emr_report
import export_emr
import forms_panel
import satoru_theme
import scale_meta

XLSX_MIME = ('application/vnd.openxmlformats-officedocument'
             '.spreadsheetml.sheet')

PAGE = """<!doctype html>
<html><head>{head}</head><body>{topbar}<div class="wrap">
<h1>Excel exports</h1>
<div class="sub">Connected to <code>{host}</code> &middot; {ncamps} camps, {nparts} participants, {nreports} assessments</div>

<div class="card">
  <h2>Everyone</h2>
  <p>All participants across every camp. One sheet per scale, plus a Camp column.</p>
  <form action="export" method="get">
    <input type="hidden" name="scope" value="all-workbook">
    <div class="date-group">
      <label>Registration Date From: <input type="date" name="from_date"></label>
      <label>To: <input type="date" name="to_date"></label>
    </div>
    <button type="submit">Download all participants</button>
  </form>
</div>

<div class="card">
  <h2>One camp</h2>
  <p>Participants sheet plus one sheet per scale completed in that camp.</p>
  <form action="export" method="get">
    <div class="row" style="margin-bottom:8px">
      <select name="scope">{camp_options}</select>
    </div>
    <div class="date-group">
      <label>Registration Date From: <input type="date" name="from_date"></label>
      <label>To: <input type="date" name="to_date"></label>
    </div>
    <button type="submit">Download camp workbook</button>
  </form>
</div>

<div class="card">
  <h2>One participant</h2>
  <p>Report-style workbook: a sectioned sheet per completed assessment.</p>
  <form action="export" method="get" class="row">
    <select name="scope">{part_options}</select>
    <button type="submit">Download participant report</button>
  </form>
</div>
</div></body></html>"""


ADMIN_ROLES = frozenset({'_admin', 'admin'})
LOCAL_HOSTS = ('127.0.0.1', 'localhost', '::1')


class SessionCheckError(Exception):
    """CouchDB could not tell us who the user is. Always fail closed."""


def session_url(couch_url):
    """http://user:pw@haproxy:5984/medic -> http://haproxy:5984/_session
    (credentials dropped on purpose: with them, everyone is 'the service')."""
    parts = urllib.parse.urlsplit(couch_url)
    host = parts.hostname or ''
    if ':' in host:
        host = f'[{host}]'
    netloc = f'{host}:{parts.port}' if parts.port else host
    return urllib.parse.urlunsplit((parts.scheme, netloc, '/_session', '', ''))


def auth_cookie(cookie_header):
    """The AuthSession value from a Cookie header, or None."""
    if not cookie_header:
        return None
    jar = SimpleCookie()
    try:
        jar.load(cookie_header)
    except CookieError:
        return None
    morsel = jar.get('AuthSession')
    return morsel.value if morsel and morsel.value else None


def lookup_session(couch_url, token, timeout=10):
    """(name, roles) for a CHT login cookie; (None, []) if not logged in.
    Raises SessionCheckError when CouchDB can't answer."""
    try:
        resp = requests.get(session_url(couch_url),
                            headers={'Cookie': f'AuthSession={token}',
                                     'Accept': 'application/json'},
                            timeout=timeout, verify=False, allow_redirects=False)
    except requests.RequestException as exc:
        raise SessionCheckError(str(exc)) from exc
    if resp.status_code in (400, 401, 403):       # malformed / bad cookie
        return None, []
    if resp.status_code != 200:
        raise SessionCheckError(f'/_session returned HTTP {resp.status_code}')
    try:
        ctx = resp.json().get('userCtx') or {}
    except ValueError as exc:
        raise SessionCheckError('/_session did not return JSON') from exc
    name = ctx.get('name')
    roles = ctx.get('roles') if isinstance(ctx.get('roles'), list) else []
    if not isinstance(name, str) or not name:   # expired cookie -> name null
        return None, []
    return name, roles


def authorize(cookie_header, check):
    """Decide one request. check(token) -> (name, roles).
    Returns ('ok', name) | ('login', None) | ('forbidden', name) | ('error', msg)."""
    token = auth_cookie(cookie_header)
    if not token:
        return 'login', None
    try:
        name, roles = check(token)
    except SessionCheckError as exc:
        return 'error', str(exc)
    except Exception as exc:                      # noqa: BLE001 - fail closed
        return 'error', f'session check failed: {exc}'
    if not name:
        return 'login', None
    if not ADMIN_ROLES.intersection(roles):
        return 'forbidden', name
    return 'ok', name


def login_redirect(request_path):
    """CHT's login page sends the user back to `redirect` after login."""
    return '/medic/login?redirect=' + urllib.parse.quote(request_path, safe='/')


def _options(pairs, prefix):
    if not pairs:
        return '<option value="">(none found)</option>'
    return ''.join(
        f'<option value="{html.escape(prefix + i)}">{html.escape(label)}</option>'
        for i, label in pairs)


def _snapshot(db):
    """Camps and participants for the dropdowns (one read)."""
    docs = db.fetch_all_docs()
    camps, participants = classify_contacts(docs)
    reports = [d for d in docs if is_emr_report(d)]
    staff = export_emr.report_submitter_ids(reports)

    camp_pairs = sorted(
        ((cid, c.get('name') or cid) for cid, c in camps.items()),
        key=lambda p: p[1].lower())
    part_pairs = sorted(
        ((pid, ' — '.join(x for x in (p.get('cr_no'), p.get('name')) if x) or pid)
         for pid, p in participants.items() if pid not in staff),
        key=lambda p: p[1].lower())
    return camp_pairs, part_pairs, len(reports)


LIVE_FORMS_DIR = os.path.join(tempfile.gettempdir(), 'satoru-live-forms')
_live_forms_hash = None


def sync_live_forms(couch):
    """Exports read the scale forms as they are live in CouchDB (the forms
    panel can publish new versions), not the copies baked into the image.
    Call while holding scale_meta.LOCK."""
    global _live_forms_hash
    contents = {}
    for form, info in scale_meta.SCALES.items():
        fname = info['file']
        try:
            contents[fname] = couch.get_attachment(f'form:{form}', 'xml')
        except Exception:
            local_path = os.path.join(scale_meta.FORMS_DIR, fname)
            if os.path.isfile(local_path):
                try:
                    with open(local_path, 'rb') as f:
                        contents[fname] = f.read()
                except Exception:
                    pass
    if not contents:
        return
    digest = hashlib.sha256(b''.join(contents[k] for k in sorted(contents))).hexdigest()
    if digest != _live_forms_hash:
        os.makedirs(LIVE_FORMS_DIR, exist_ok=True)
        for name, data in contents.items():
            with open(os.path.join(LIVE_FORMS_DIR, name), 'wb') as f:
                f.write(data)
        scale_meta.set_forms_dir(LIVE_FORMS_DIR)
        scale_meta._cache.clear()
        _live_forms_hash = digest


def same_origin(headers):
    """POSTs must come from our own pages (Origin/Referer host = Host)."""
    host = (headers.get('Host') or '').split(':')[0].lower()
    source = headers.get('Origin') or headers.get('Referer')
    if not host or not source:
        return False
    return (urllib.parse.urlsplit(source).hostname or '').lower() == host


BUILDER_DIR = os.environ.get('FORM_BUILDER_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'form-builder', 'dist'))
BUILDER_TYPES = {
    '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
    '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.svg': 'image/svg+xml',
    '.png': 'image/png', '.ico': 'image/x-icon', '.woff': 'font/woff', '.woff2': 'font/woff2',
    '.ttf': 'font/ttf', '.wasm': 'application/wasm', '.txt': 'text/plain', '.map': 'application/json',
}


def builder_file(rel_path):
    """(content_type, bytes) for a file of the built form builder, or None.
    Never serves anything outside BUILDER_DIR."""
    root = os.path.realpath(BUILDER_DIR)
    rel = rel_path.lstrip('/') or 'index.html'
    full = os.path.realpath(os.path.join(root, rel))
    if not (full == root or full.startswith(root + os.sep)) or not os.path.isfile(full):
        return None
    with open(full, 'rb') as f:
        data = f.read()
    return BUILDER_TYPES.get(os.path.splitext(full)[1].lower(), 'application/octet-stream'), data


def make_handler(url, base_path='', require_login=True, check=None, live_forms=True):
    check = check or (lambda token: lookup_session(url, token))
    panel = forms_panel.Panel(url)

    class Handler(BaseHTTPRequestHandler):
        user = None

        def log_message(self, fmt, *args):
            sys.stderr.write('  %s\n' % (fmt % args))

        def end_headers(self):
            # patient data: never cache, never sniff, never frame
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            # same-origin, not no-referrer: with no-referrer browsers send
            # "Origin: null" on form posts and the same-site check rejects them
            self.send_header('Referrer-Policy', 'same-origin')
            super().end_headers()

        def _allowed(self):
            if not require_login:
                self.user = '(no-login mode)'
                return True
            decision, detail = authorize(self.headers.get('Cookie'), check)
            if decision == 'ok':
                self.user = detail
                return True
            if decision == 'login':
                self.send_response(302)
                self.send_header('Location', login_redirect(self.path))
                self.send_header('Content-Length', '0')
                self.end_headers()
            elif decision == 'forbidden':
                sys.stderr.write(f'  DENIED user={detail} path={self.path}\n')
                self._fail('Only CHT administrators can download exports.',
                           status=403)
            else:
                sys.stderr.write(f'  LOGIN CHECK FAILED: {detail}\n')
                self._fail('Could not check your login right now. '
                           'Try again in a minute.', status=503)
            return False

        def _db(self):
            return EmrDb(url, verify=False)

        def _route(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            # strip the reverse-proxy prefix, if any
            if base_path and path.startswith(base_path):
                path = path[len(base_path):] or '/'
            return parsed, path

        def _send(self, status, content_type, body, filename=None):
            data = body.encode('utf-8') if isinstance(body, str) else body
            self.send_response(status)
            self.send_header('Content-Type', content_type + ('; charset=utf-8' if content_type.startswith('text/') else ''))
            if filename:
                self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _redirect(self, location):
            self.send_response(303)
            self.send_header('Location', location)
            self.send_header('Content-Length', '0')
            self.end_headers()

        def _forms_get(self, parsed, path):
            if path == '/forms':
                return self._redirect(f'{base_path}/forms/')
            try:
                out = panel.handle_get(path[len('/forms'):], urllib.parse.parse_qs(parsed.query),
                                       auth_cookie(self.headers.get('Cookie')))
            except forms_panel.PanelError as exc:
                return self._fail(str(exc), status=400)
            except Exception as exc:                      # noqa: BLE001
                sys.stderr.write(f'  FORMS PAGE FAILED: {exc!r}\n')
                return self._fail('The forms page failed. Ask the admin to check the exports log.')
            self._send(*out)

        def _forms_api(self, parsed, path):
            try:
                out = panel.handle_api_get(path[len('/forms'):], urllib.parse.parse_qs(parsed.query),
                                           auth_cookie(self.headers.get('Cookie')), self.user)
            except forms_panel.PanelError as exc:
                return self._send(400, 'application/json', json.dumps({'error': str(exc)}))
            except Exception as exc:                      # noqa: BLE001
                sys.stderr.write(f'  FORMS API FAILED: {exc!r}\n')
                return self._send(500, 'application/json', json.dumps({'error': 'The server could not read CHT. Try again.'}))
            self._send(*out)

        def do_POST(self):
            if not self._allowed():
                return
            parsed, path = self._route()
            if not path.startswith('/forms/'):
                return self.send_error(405)
            if not same_origin(self.headers):
                return self._fail('Request blocked: it did not come from this site.', status=403)
            try:
                length = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                length = -1
            if length < 0 or length > forms_panel.MAX_UPLOAD_BYTES:
                return self._fail('The upload is too big (limit 15 MB).', status=413)
            body = self.rfile.read(length)
            sys.stderr.write(f'  FORMS user={self.user} action={path}\n')
            try:
                status, location = panel.handle_post(
                    path[len('/forms'):], self.headers.get('Content-Type') or '', body,
                    auth_cookie(self.headers.get('Cookie')), self.user)
            except forms_panel.PanelError as exc:
                sys.stderr.write(f'  FORMS REFUSED user={self.user}: {exc}\n')
                return self._fail(str(exc), status=400)
            except Exception as exc:                      # noqa: BLE001
                sys.stderr.write(f'  FORMS FAILED user={self.user}: {exc!r}\n')
                return self._fail('Something went wrong. Nothing was published unless the history page says so. '
                                  'Ask the admin to check the exports log.')
            if status == 303:
                sys.stderr.write(f'  FORMS DONE user={self.user} -> {location}\n')
                return self._redirect(location)
            self.send_error(status)

        def do_GET(self):
            if not self._allowed():
                return
            parsed, path = self._route()
            if path.startswith('/forms/api/'):
                return self._forms_api(parsed, path)
            if path == '/forms' or path.startswith('/forms/'):
                return self._forms_get(parsed, path)
            if path == '/builder':
                return self._redirect(f'{base_path}/builder/')
            if path.startswith('/builder/'):
                found = builder_file(path[len('/builder'):])
                if found is None:
                    return self.send_error(404)
                return self._send(200, *found)
            if path in ('/', ''):
                return self._page()
            if path == '/export':
                qs = urllib.parse.parse_qs(parsed.query)
                scope = (qs.get('scope') or [''])[0]
                from_date = (qs.get('from_date') or [None])[0]
                to_date = (qs.get('to_date') or [None])[0]
                if from_date:
                    from_date = from_date.strip() or None
                if to_date:
                    to_date = to_date.strip() or None
                return self._export(scope, from_date=from_date, to_date=to_date)
            if path.startswith('/attachment/'):
                parts = path[len('/attachment/'):].split('/', 1)
                if len(parts) == 2:
                    doc_id, filename = parts
                    filename = urllib.parse.unquote(filename)
                    return self._attachment(doc_id, filename)
            self.send_error(404)

        def _attachment(self, doc_id, filename):
            try:
                db = self._db()
                ext = os.path.splitext(filename)[1].lower()
                ct_map = {
                    '.pdf': 'application/pdf',
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.png': 'image/png',
                    '.gif': 'image/gif',
                    '.txt': 'text/plain',
                }
                content_type = ct_map.get(ext, 'application/octet-stream')
                data = db.fetch_attachment(doc_id, filename)
                if not data:
                    self.send_error(404, "Attachment not found")
                    return
                self.send_response(200)
                self.send_header('Content-Type', content_type)
                self.send_header('Content-Disposition', f'inline; filename="{os.path.basename(filename)}"')
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'public, max-age=86400')
                self.end_headers()
                self.wfile.write(data)
            except Exception as exc:
                sys.stderr.write(f'  ATTACHMENT FAILED doc={doc_id} file={filename}: {exc}\n')
                self.send_error(500, f"Error retrieving attachment: {exc}")

        def _page(self):
            try:
                with scale_meta.LOCK:
                    if live_forms:
                        sync_live_forms(panel.couch)
                    camps, parts, nreports = _snapshot(self._db())
            except Exception as exc:                      # noqa: BLE001
                sys.stderr.write(f'  PAGE FAILED: {exc}\n')
                return self._fail('Could not read the database. Try again.')
            host = urllib.parse.urlsplit(url).hostname or url
            body = PAGE.format(
                head=satoru_theme.page_head('Satoru EMR exports'),
                topbar=satoru_theme.header('exports', ''),
                host=html.escape(host), ncamps=len(camps),
                nparts=len(parts), nreports=nreports,
                camp_options=_options(camps, 'camp-workbook='),
                part_options=_options(parts, 'participant-report='),
            ).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _export(self, scope, from_date=None, to_date=None):
            if not scope:
                return self._fail('No export selected.')
            sys.stderr.write(f'  EXPORT user={self.user} scope={scope} from={from_date} to={to_date}\n')
            try:
                with scale_meta.LOCK:
                    if live_forms:
                        sync_live_forms(panel.couch)
                    db = self._db()
                    wb = export_emr.build_workbook(scope, db, from_date=from_date, to_date=to_date)
                    name = export_emr.default_output_name(scope, wb, db, from_date=from_date, to_date=to_date)
                buf = io.BytesIO()
                wb.save(buf)
            except SystemExit as exc:                     # build_workbook's own errors
                return self._fail(str(exc))
            except Exception as exc:                      # noqa: BLE001
                import traceback
                traceback.print_exc()
                sys.stderr.write(f'  EXPORT FAILED scope={scope}: {exc}\n')
                return self._fail(f'Export failed: {exc}. Ask the admin to check '
                                  'the exports log.')
            data = buf.getvalue()
            self.send_response(200)
            self.send_header('Content-Type', XLSX_MIME)
            self.send_header('Content-Disposition',
                             f'attachment; filename="{name}"')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            sys.stderr.write(f'  -> sent {name} ({len(data):,} bytes) '
                             f'to user={self.user}\n')

        def _fail(self, message, status=500):
            root = f'{base_path}/'
            body = (f'<!doctype html><html><head>{satoru_theme.page_head("Satoru EMR")}</head><body>'
                    f'{satoru_theme.header("", root)}<div class="wrap">'
                    f'<div class="banner bad">{html.escape(message)}</div>'
                    f'<p><a href="javascript:history.back()">Go back</a> &middot; <a href=".">Start again</a></p>'
                    f'</div></body></html>').encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--url', required=True,
                    help='CouchDB medic URL with credentials')
    ap.add_argument('--port', type=int, default=8095)
    ap.add_argument('--host', default='127.0.0.1',
                    help='bind address (default localhost only)')
    ap.add_argument('--base-path', default='',
                    help='path prefix when served behind a reverse proxy, '
                         'e.g. /exports')
    ap.add_argument('--no-login', action='store_true',
                    help='skip the CHT admin login check (localhost only)')
    args = ap.parse_args()
    if args.no_login and args.host not in LOCAL_HOSTS:
        ap.error('--no-login is only allowed with --host 127.0.0.1')

    base_path = '/' + args.base_path.strip('/') if args.base_path.strip('/') else ''
    server = ThreadingHTTPServer((args.host, args.port),
                        make_handler(args.url, base_path,
                                     require_login=not args.no_login))
    print(f'Satoru EMR exports  ->  http://{args.host}:{args.port}')
    print('Ctrl+C to stop.')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nstopped')


if __name__ == '__main__':
    main()
