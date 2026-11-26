"""pull_all_live_forms.py - Extract all live forms (App Forms + Contact Forms) from CouchDB into this repo.

Safe for preserving changes made via the /exports/forms/ panel or manual CouchDB updates.
Fetches both .xml and .xlsx (from history or doc attachments).

Usage on Ubuntu server:
    # Option 1: Automatic CouchDB URL discovery from Docker
    python3 scripts/pull_all_live_forms.py

    # Option 2: Explicit URL
    python3 scripts/pull_all_live_forms.py --url "http://admin:password@localhost:5984/medic"
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

import requests

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_FORMS_DIR = os.path.join(REPO_DIR, 'forms', 'app')
CONTACT_FORMS_DIR = os.path.join(REPO_DIR, 'forms', 'contact')
BACKUP_DIR = os.path.join(os.path.expanduser('~'), f'live_forms_backup_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}')


def auto_detect_couch_url():
    """Try environment variables, docker exec, or standard defaults."""
    env_url = os.environ.get('COUCH_URL')
    if env_url:
        return env_url

    # Try inspecting compose-api-1 container
    try:
        cmd = ['docker', 'exec', 'compose-api-1', 'printenv', 'COUCH_URL']
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        if res.returncode == 0 and res.stdout.strip():
            url = res.stdout.strip()
            # If internal hostname 'couchdb' is used, replace with localhost:5984 when run from host
            url = url.replace('@couchdb:5984', '@localhost:5984')
            return url
    except Exception:
        pass

    # Try docker inspect on couchdb
    try:
        cmd = ['docker', 'exec', 'compose-couchdb-1', 'printenv', 'COUCHDB_PASSWORD']
        p_res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        cmd_u = ['docker', 'exec', 'compose-couchdb-1', 'printenv', 'COUCHDB_USER']
        u_res = subprocess.run(cmd_u, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
        user = u_res.stdout.strip() or 'medic'
        pwd = p_res.stdout.strip()
        if pwd:
            return f'http://{user}:{pwd}@localhost:5984/medic'
    except Exception:
        pass

    # Common fallbacks
    return 'http://medic:password@localhost:5984/medic'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', help='CouchDB medic database URL (e.g. http://medic:password@localhost:5984/medic)')
    parser.add_argument('--backup-only', action='store_true', help='Only backup to ~/live_forms_backup_* without modifying repo')
    args = parser.parse_args()

    couch_url = args.url or auto_detect_couch_url()
    couch_url = couch_url.rstrip('/')
    base_url = couch_url.rsplit('/', 1)[0]
    history_db_url = f'{base_url}/satoru-forms-history'

    print(f'=== Pulling Live Forms from CouchDB ===')
    print(f'Target DB: {couch_url.split("@")[-1] if "@" in couch_url else couch_url}')
    print(f'Backup destination: {BACKUP_DIR}\n')

    os.makedirs(os.path.join(BACKUP_DIR, 'app'), exist_ok=True)
    os.makedirs(os.path.join(BACKUP_DIR, 'contact'), exist_ok=True)

    session = requests.Session()

    # 1. Fetch all docs with startkey 'form:'
    resp = session.get(f'{couch_url}/_all_docs', params={
        'startkey': json.dumps('form:'),
        'endkey': json.dumps('form:\ufff0'),
        'include_docs': 'true'
    }, timeout=60)

    if resp.status_code != 200:
        print(f'ERROR: Failed to query CouchDB: HTTP {resp.status_code}\n{resp.text}')
        sys.exit(1)

    rows = resp.json().get('rows', [])
    print(f'Found {len(rows)} form documents in CouchDB.\n')

    stats = {'app_updated': 0, 'contact_updated': 0, 'app_saved': 0, 'contact_saved': 0}

    for row in rows:
        doc = row.get('doc')
        if not doc:
            continue
        doc_id = doc.get('_id', '')
        attachments = doc.get('_attachments', {})
        if 'xml' not in attachments:
            continue

        xml_resp = session.get(f'{couch_url}/{doc_id}/xml', timeout=60)
        if xml_resp.status_code != 200:
            print(f'WARNING: Could not download xml for {doc_id}')
            continue
        xml_bytes = xml_resp.content

        # Determine type: contact or app
        if doc_id.startswith('form:contact:'):
            # e.g. form:contact:participant:create -> participant-create
            parts = doc_id.split(':')
            name = '-'.join(parts[2:]) # e.g. participant-create
            target_xml_path = os.path.join(CONTACT_FORMS_DIR, f'{name}.xml')
            backup_xml_path = os.path.join(BACKUP_DIR, 'contact', f'{name}.xml')
            form_type = 'contact'
        else:
            internal_id = doc.get('internalId') or doc_id.replace('form:', '')
            name = internal_id
            target_xml_path = os.path.join(APP_FORMS_DIR, f'{name}.xml')
            backup_xml_path = os.path.join(BACKUP_DIR, 'app', f'{name}.xml')
            form_type = 'app'

        # Always save to backup directory
        with open(backup_xml_path, 'wb') as f:
            f.write(xml_bytes)

        # Check if modified vs repo
        changed = False
        if not args.backup_only:
            current_xml = open(target_xml_path, 'rb').read() if os.path.exists(target_xml_path) else None
            if current_xml != xml_bytes:
                with open(target_xml_path, 'wb') as f:
                    f.write(xml_bytes)
                changed = True
                print(f'[UPDATED {form_type.upper()}] {name}.xml')
                if form_type == 'app':
                    stats['app_updated'] += 1
                else:
                    stats['contact_updated'] += 1
            else:
                print(f'[UNCHANGED {form_type.upper()}] {name}.xml')

        # Try to fetch xlsx if present in history db or doc
        xlsx_bytes = None
        if 'new.xlsx' in attachments:
            xlsx_resp = session.get(f'{couch_url}/{doc_id}/new.xlsx', timeout=60)
            if xlsx_resp.status_code == 200:
                xlsx_bytes = xlsx_resp.content

        # Or search satoru-forms-history
        if not xlsx_bytes and form_type == 'app':
            try:
                hist_resp = session.get(f'{history_db_url}/_all_docs', params={
                    'startkey': json.dumps(f'{name}:'),
                    'endkey': json.dumps(f'{name}:\ufff0'),
                    'include_docs': 'true'
                }, timeout=10)
                if hist_resp.status_code == 200:
                    hist_rows = hist_resp.json().get('rows', [])
                    # sort newest first
                    for h_row in reversed(hist_rows):
                        h_doc = h_row.get('doc', {})
                        if h_doc.get('status') == 'published' and 'new.xlsx' in h_doc.get('_attachments', {}):
                            xlsx_dl = session.get(f'{history_db_url}/{h_doc["_id"]}/new.xlsx', timeout=30)
                            if xlsx_dl.status_code == 200:
                                xlsx_bytes = xlsx_dl.content
                                break
            except Exception:
                pass

        if xlsx_bytes:
            target_xlsx_path = os.path.join(CONTACT_FORMS_DIR if form_type == 'contact' else APP_FORMS_DIR, f'{name}.xlsx')
            backup_xlsx_path = os.path.join(BACKUP_DIR, form_type, f'{name}.xlsx')
            with open(backup_xlsx_path, 'wb') as f:
                f.write(xlsx_bytes)
            if not args.backup_only:
                with open(target_xlsx_path, 'wb') as f:
                    f.write(xlsx_bytes)
                print(f'   -> saved {name}.xlsx (from panel history)')

    print('\n================ SUMMARY ================')
    print(f'Full backup saved to: {BACKUP_DIR}')
    if not args.backup_only:
        print(f'App forms updated in repo: {stats["app_updated"]}')
        print(f'Contact forms updated in repo: {stats["contact_updated"]}')
        print('\nNext steps on server:')
        print('  git status')
        print('  git diff forms/')
    print('=========================================\n')


if __name__ == '__main__':
    main()
