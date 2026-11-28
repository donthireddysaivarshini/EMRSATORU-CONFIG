"""audit_scales.py - Comprehensive audit of all individual assessment scale forms.
"""
import os
import glob
import xml.etree.ElementTree as ET
import json

SCALE_FILES = [
    'ad8', 'cog5', 'ddst', 'dst', 'easi', 'gds15',
    'moca', 'moca_assessment', 'moca_b', 'moca_telugu',
    'mse', 'phq9', 'vineland', 'vineland_v2', 'vsms'
]

FORMS_DIR = 'forms/app'

audit_results = {}

for sk in SCALE_FILES:
    xml_path = os.path.join(FORMS_DIR, f'{sk}.xml')
    prop_path = os.path.join(FORMS_DIR, f'{sk}.properties.json')
    
    if not os.path.exists(xml_path):
        continue
        
    tree = ET.parse(xml_path)
    root = tree.getroot()
    
    # Title
    title = ''
    for el in root.iter():
        if el.tag.endswith('title') and el.text:
            title = el.text.strip()
            break
            
    # Form ID & model instance tags
    form_id = sk
    primary_instance_tag = ''
    model = None
    for el in root.iter():
        if el.tag.endswith('model'):
            model = el
            break
            
    instance_nodes = []
    if model is not None:
        for inst in model:
            if inst.tag.endswith('instance') and not inst.attrib.get('id'):
                for ch in inst:
                    primary_instance_tag = ch.tag.split('}')[-1]
                    form_id = ch.attrib.get('id') or primary_instance_tag
                    for desc in ch.iter():
                        instance_nodes.append(desc.tag.split('}')[-1])
                    break
                break

    # Translations
    translations = []
    if model is not None:
        for itext in model.iter():
            if itext.tag.endswith('itext'):
                for tr in itext:
                    if tr.tag.endswith('translation'):
                        translations.append(tr.attrib.get('lang', ''))

    # Binds
    binds = {}
    for el in root.iter():
        if el.tag.endswith('bind'):
            ns = el.attrib.get('nodeset', '')
            binds[ns] = {
                'type': el.attrib.get('type', ''),
                'required': el.attrib.get('required', ''),
                'calculate': el.attrib.get('calculate', ''),
                'relevant': el.attrib.get('relevant', ''),
                'constraint': el.attrib.get('constraint', ''),
            }

    # Controls in body
    controls = []
    body = None
    for el in root.iter():
        if el.tag.endswith('body'):
            body = el
            break
    if body is not None:
        for q in body.iter():
            tag = q.tag.split('}')[-1]
            if tag in ('input', 'select1', 'select', 'upload', 'trigger'):
                ref = q.attrib.get('ref', '')
                label_text = ''
                hint_text = ''
                for ch in q:
                    ctag = ch.tag.split('}')[-1]
                    if ctag == 'label':
                        label_text = ''.join(ch.itertext()).strip()
                    elif ctag == 'hint':
                        hint_text = ''.join(ch.itertext()).strip()
                controls.append({
                    'tag': tag,
                    'ref': ref,
                    'label': label_text,
                    'hint': hint_text,
                    'bind': binds.get(ref, {})
                })

    # Properties.json context
    context = {}
    if os.path.exists(prop_path):
        with open(prop_path, 'r', encoding='utf-8') as pf:
            try:
                context = json.load(pf).get('context', {})
            except Exception:
                pass

    audit_results[sk] = {
        'file': f'{sk}.xml',
        'form_id': form_id,
        'title': title,
        'primary_instance_tag': primary_instance_tag,
        'translations': translations,
        'context': context,
        'total_controls': len(controls),
        'total_binds': len(binds),
        'controls': controls,
        'instance_nodes': instance_nodes
    }

print(f"Audited {len(audit_results)} forms successfully.")

# Print summary table
for sk, data in audit_results.items():
    print(f"\n========================================================")
    print(f"SCALE: {sk} | Form ID: {data['form_id']} | Title: {data['title']}")
    print(f"Translations: {data['translations']} | Context: {data['context']}")
    print(f"Controls count: {data['total_controls']} | Binds count: {data['total_binds']}")
    
    # 1. Question order (first 5 and last 5)
    print("--- First 5 Body Controls ---")
    for c in data['controls'][:5]:
        print(f"  [{c['tag']}] {c['ref']} -> \"{c['label'][:50]}\" (Req: {c['bind'].get('required')})")
        
    print("--- Last 5 Body Controls ---")
    for c in data['controls'][-5:]:
        print(f"  [{c['tag']}] {c['ref']} -> \"{c['label'][:50]}\" (Req: {c['bind'].get('required')})")
        
    # Check specific fields:
    print("--- Specific Field Analysis ---")
    dob_fields = [c for c in data['controls'] if any(k in c['ref'].lower() for k in ['dob', 'date_of_birth', 'birth'])]
    age_fields = [c for c in data['controls'] if 'age' in c['ref'].lower() and not any(k in c['ref'].lower() for k in ['band', 'message', 'social_age', 'developmental_age'])]
    consent_fields = [c for c in data['controls'] if 'consent' in c['ref'].lower()]
    upload_fields = [c for c in data['controls'] if any(k in c['ref'].lower() for k in ['upload', 'file', 'image', 'photo', 'pdf'])]
    admin_fields = [c for c in data['controls'] if any(k in c['ref'].lower() for k in ['admin', 'staff', 'examiner', 'assessed_by'])]
    
    print(f"  DOB fields: {[c['ref'] for c in dob_fields]}")
    print(f"  Age fields: {[c['ref'] for c in age_fields]}")
    print(f"  Consent fields: {[c['ref'] for c in consent_fields]}")
    print(f"  Upload fields: {[c['ref'] for c in upload_fields]}")
    print(f"  Admin fields: {[c['ref'] for c in admin_fields]}")
