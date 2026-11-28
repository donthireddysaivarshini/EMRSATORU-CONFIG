"""deploy_check.py - before / after snapshot of a live CHT, for deploys.

    CHT_URL=https://localhost:10443 CHT_USER=medic CHT_PASS=... \
      python3 scripts/deploy_check.py snapshot before.json
    ... deploy ...
    python3 scripts/deploy_check.py compare before.json

`compare` fails (exit 1) unless:
  - every database has at least as many documents as before
  - no document was deleted from medic
  - the only medic documents added or changed are forms (form:*), settings,
    messages-en and service-worker-meta (CHT rewrites that on restart)
Only the Python standard library is used, so it runs on the server as is.
"""
import base64
import json
import os
import ssl
import sys
import urllib.parse
import urllib.request

ALLOWED = ('settings', 'messages-en', 'service-worker-meta')
DBS = ['medic', 'medic-sentinel', '_users', 'medic-users-meta']


def call(path):
    base = os.environ['CHT_URL'].rstrip('/')
    auth = base64.b64encode(f"{os.environ['CHT_USER']}:{os.environ['CHT_PASS']}".encode()).decode()
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE   # self-signed local certificate
    req = urllib.request.Request(base + path, headers={'Authorization': 'Basic ' + auth})
    with urllib.request.urlopen(req, context=ctx, timeout=120) as r:
        return json.loads(r.read())


def snapshot():
    counts = {db: call(f'/{urllib.parse.quote(db, safe="")}/_all_docs?limit=0')['total_rows'] for db in DBS}
    revs = {r['id']: r['value']['rev'] for r in call('/medic/_all_docs')['rows']}
    return {'counts': counts, 'revs': revs}


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('snapshot', 'compare'):
        raise SystemExit(__doc__)
    if sys.argv[1] == 'snapshot':
        snap = snapshot()
        json.dump(snap, open(sys.argv[2], 'w'))
        print('saved', sys.argv[2], snap['counts'])
        return
    before, now = json.load(open(sys.argv[2])), snapshot()
    ok = True
    for db in DBS:
        b, n = before['counts'][db], now['counts'][db]
        flag = 'OK ' if n >= b else 'BAD'
        ok &= n >= b
        print(f'{flag} {db}: {b} -> {n}')
    gone = sorted(set(before['revs']) - set(now['revs']))
    changed = sorted(k for k in now['revs'] if before['revs'].get(k) != now['revs'][k])
    other = [k for k in changed if not (k.startswith('form:') or k in ALLOWED)]
    print(f'changed or added in medic: {len(changed)}')
    for k in changed:
        print('   ', k)
    if gone:
        ok = False
        print('BAD deleted from medic:', gone)
    if other:
        # new reports / participants saved by staff while deploying also show here
        ok = False
        print('CHECK not a form/settings document (if staff were using the app, these may be their new records):', other)
    print('RESULT:', 'PASS' if ok else 'STOP - look at the lines above')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
