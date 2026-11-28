"""sync_to_local_couch.py - Directly upload all forms, properties and settings to local CouchDB.
"""
import os
import glob
import json
import base64
import time
import requests
import urllib3
import re
import html

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

COUCH_URL = 'https://medic:password@localhost:10443/medic'
REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_FORMS_DIR = os.path.join(REPO_DIR, 'forms', 'app')
CONTACT_FORMS_DIR = os.path.join(REPO_DIR, 'forms', 'contact')
SETTINGS_FILE = os.path.join(REPO_DIR, 'app_settings.json')

session = requests.Session()
session.verify = False

def get_doc(doc_id):
    r = session.get(f'{COUCH_URL}/{doc_id}')
    if r.status_code == 200:
        return r.json()
    return None

def put_doc(doc):
    doc_id = doc['_id']
    r = session.put(f'{COUCH_URL}/{doc_id}', json=doc)
    if r.status_code in (200, 201):
        return r.json()
    raise RuntimeError(f"Failed to put {doc_id}: {r.status_code} {r.text}")

def upload_app_forms():
    print("=== Uploading App Forms to Local CouchDB ===")
    xml_files = glob.glob(os.path.join(APP_FORMS_DIR, '*.xml'))
    for path in sorted(xml_files):
        fname = os.path.basename(path)
        form_id = fname[:-4]
        prop_path = os.path.join(APP_FORMS_DIR, f'{form_id}.properties.json')
        
        with open(path, 'rb') as f:
            xml_bytes = f.read()
            
        props = {}
        if os.path.exists(prop_path):
            with open(prop_path, 'r', encoding='utf-8') as pf:
                try:
                    props = json.load(pf)
                except Exception:
                    pass
                    
        existing = get_doc(f'form:{form_id}')
        doc = {
            '_id': f'form:{form_id}',
            'type': 'form',
            'internalId': form_id,
            'xmlVersion': {'time': int(time.time() * 1000)},
            '_attachments': {
                'xml': {
                    'content_type': 'application/xml',
                    'data': base64.b64encode(xml_bytes).decode('ascii')
                }
            }
        }
        if existing:
            doc['_rev'] = existing['_rev']
            # preserve existing attachments if any (like images)
            for k, v in existing.get('_attachments', {}).items():
                if k != 'xml':
                    doc['_attachments'][k] = v
                    
        doc.update(props)
        if 'title' not in doc or not doc['title']:
            m = re.search(rb'<h:title>([^<]*)</h:title>', xml_bytes)
            doc['title'] = html.unescape(m.group(1).decode('utf-8')) if m else form_id
            
        put_doc(doc)
        print(f"  [OK] form:{form_id} -> {doc.get('title')}")

def upload_contact_forms():
    print("\n=== Uploading Contact Forms to Local CouchDB ===")
    xml_files = glob.glob(os.path.join(CONTACT_FORMS_DIR, '*.xml'))
    for path in sorted(xml_files):
        fname = os.path.basename(path)
        form_id = fname[:-4]
        
        with open(path, 'rb') as f:
            xml_bytes = f.read()
            
        doc_ids = [f'form:contact:{form_id}']
        if '-' in form_id:
            parts = form_id.split('-')
            doc_ids.append(f'form:contact:{parts[0]}:{parts[1]}')
            
        for doc_id in doc_ids:
            existing = get_doc(doc_id)
            doc = {
                '_id': doc_id,
                'type': 'form',
                'internalId': form_id,
                'xmlVersion': {'time': int(time.time() * 1000)},
                '_attachments': {
                    'xml': {
                        'content_type': 'application/xml',
                        'data': base64.b64encode(xml_bytes).decode('ascii')
                    }
                }
            }
            if existing:
                doc['_rev'] = existing['_rev']
                
            put_doc(doc)
            print(f"  [OK] {doc_id}")

def update_user_roles():
    print("\n=== Updating User Roles in _users DB ===")
    users_url = 'https://medic:password@localhost:10443/_users'
    r = session.get(f'{users_url}/org.couchdb.user:medic')
    if r.status_code == 200:
        u = r.json()
        roles = list(set(u.get('roles', []) + ['admin', 'supervisor', 'intern', 'mm-online']))
        u['roles'] = roles
        r2 = session.put(f'{users_url}/org.couchdb.user:medic', json=u)
        if r2.status_code in (200, 201):
            print(f"  [OK] User medic roles updated: {roles}")
        else:
            print(f"  [WARNING] Could not update user medic roles: {r2.status_code} {r2.text}")

def upload_settings():
    print("\n=== Updating Settings in Local CouchDB ===")
    if not os.path.exists(SETTINGS_FILE):
        print("  [SKIP] app_settings.json not found")
        return
        
    with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
        settings_data = json.load(f)
        
    existing = get_doc('settings')
    if existing:
        settings_data['_rev'] = existing['_rev']
    settings_data['_id'] = 'settings'
    put_doc(settings_data)
    print("  [OK] settings updated successfully")

if __name__ == '__main__':
    upload_settings()
    upload_contact_forms()
    upload_app_forms()
    update_user_roles()
    
    # Load sample data
    try:
        import load_sample_data
        print("\n=== Loading Sample Data (NIMS Camp, Other Camp, Participants) ===")
        docs = load_sample_data.build_docs()
        # post via _bulk_docs
        r = session.post(f'{COUCH_URL}/_bulk_docs', json={'docs': docs})
        if r.status_code in (200, 201):
            print(f"  [OK] Successfully loaded {len(docs)} sample documents (Camps & Participants)!")
        else:
            print(f"  [WARNING] Could not load sample docs: {r.status_code} {r.text}")
    except Exception as e:
        print(f"  [WARNING] Error loading sample data: {e}")
        
    print("\n[SUCCESS] Local CouchDB fully updated! You can now open https://localhost:10443 and test.")
