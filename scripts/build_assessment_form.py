"""build_assessment_form.py - Generate revised assessment_visit.xml
matching all requirements from Patient Assessment Visit Form specification:
1. Assessment conducted for (Patient, Attendant, Other) with conditional fields
2. Consent details (Written/Verbal, Yes/No, optional Image/PDF upload)
3. Removed redundant Q11 & Q12 (Patient Name & relation, patient phone number)
4. Assessment date, administered by, uploaded by (Office Admin / Project Staff)
5. Dynamic Multi-Select Scales: independent score and interpretation for every selected scale
6. Professional diagnosis / clinical impression (optional)
7. Follow-up date (optional)
8. Notes (optional text) + conditional Notes Image/PDF upload
9. Assessed by (auto-populated, editable), Reviewed by (optional, editable)
10. Quality control: removed entered_in_cht, auto-populated Participant Kobo/CHT ID (readonly)
11. Assessment sheet upload: single conditional workflow (Image front & back vs PDF)
12. Removed duplicate completed-scale upload questions
"""

import html
import os
import xml.etree.ElementTree as ET

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(REPO_DIR, 'forms', 'app')

SCALES = [
    ('moca', 'MOCA (Integrated)', 'MOCA (Integrated)'),
    ('cog5', 'CoG5 - Memory Screening Battery', 'CoG-5'),
    ('ad8', 'AD8 Dementia Screening Interview', 'AD8'),
    ('ddst', 'Denver Developmental Screening Test II (DDST-II)', 'DDST-II'),
    ('dst', 'Developmental Screening Test (DST)', 'DST'),
    ('easi', 'Everyday Abilities Scale for India (EASI)', 'EASI'),
    ('gds15', 'Geriatric Depression Scale (GDS-15)', 'GDS-15'),
    ('mse', 'Mental State Examination (MSE)', 'MSE'),
    ('phq9', 'PHQ-9 Depression Screening', 'PHQ-9'),
    ('vsms', 'Vineland Social Maturity Scale (VSMS)', 'VSMS'),
    ('vineland_v2', 'Vineland Social Maturity Scale (VSMS) v2', 'VSMS v2'),
    ('stage1', 'Stage 1 - Memory Screening', 'Stage 1'),
    ('stage2', 'Stage 2 - Memory Assessment', 'Stage 2'),
    ('other', 'Other Assessment Scale', 'Other Scale'),
]

RELATIONS = [
    ('spouse', 'Spouse (Husband / Wife)'),
    ('child', 'Son / Daughter'),
    ('parent', 'Father / Mother'),
    ('sibling', 'Brother / Sister'),
    ('other', 'Other relative / Caregiver'),
]


def generate_form():
    scale_items = '\n'.join([f'          <item><name>{s[0]}</name><label>{html.escape(s[1])}</label></item>' for s in SCALES])
    relation_items = '\n'.join([f'          <item><name>{r[0]}</name><label>{html.escape(r[1])}</label></item>' for r in RELATIONS])

    # Model instances for scales
    model_scale_data = []
    for code, full_name, short in SCALES:
        if code == 'other':
            model_scale_data.append(f"""            <other>
              <other_name/>
              <other_score/>
              <other_interpretation/>
            </other>""")
        else:
            model_scale_data.append(f"""            <{code}>
              <{code}_score/>
              <{code}_interpretation/>
            </{code}>""")
    model_scale_xml = '\n'.join(model_scale_data)

    # Binds for scales
    binds_scale = []
    for code, full_name, short in SCALES:
        if code == 'other':
            binds_scale.append(f"""      <bind nodeset="/data/g_assessment/scales/other/other_name" type="string" relevant="selected(/data/g_assessment/scale_used, 'other')" required="selected(/data/g_assessment/scale_used, 'other')"/>
      <bind nodeset="/data/g_assessment/scales/other/other_score" type="string" relevant="selected(/data/g_assessment/scale_used, 'other')" required="selected(/data/g_assessment/scale_used, 'other')"/>
      <bind nodeset="/data/g_assessment/scales/other/other_interpretation" type="string" relevant="selected(/data/g_assessment/scale_used, 'other')" required="selected(/data/g_assessment/scale_used, 'other')"/>""")
        else:
            binds_scale.append(f"""      <bind nodeset="/data/g_assessment/scales/{code}/{code}_score" type="string" relevant="selected(/data/g_assessment/scale_used, '{code}')" required="selected(/data/g_assessment/scale_used, '{code}')"/>
      <bind nodeset="/data/g_assessment/scales/{code}/{code}_interpretation" type="string" relevant="selected(/data/g_assessment/scale_used, '{code}')" required="selected(/data/g_assessment/scale_used, '{code}')"/>""")
    binds_scale_xml = '\n'.join(binds_scale)

    # Body UI for scales
    body_scale = []
    for code, full_name, short in SCALES:
        if code == 'other':
            body_scale.append(f"""        <group ref="/data/g_assessment/scales/other" appearance="field-list">
          <label>Other Scale Details</label>
          <input ref="/data/g_assessment/scales/other/other_name">
            <label>Scale Name*</label>
          </input>
          <input ref="/data/g_assessment/scales/other/other_score">
            <label>Score / Result*</label>
          </input>
          <input ref="/data/g_assessment/scales/other/other_interpretation">
            <label>Interpretation*</label>
          </input>
        </group>""")
        else:
            body_scale.append(f"""        <group ref="/data/g_assessment/scales/{code}" appearance="field-list">
          <label>{html.escape(full_name)}</label>
          <input ref="/data/g_assessment/scales/{code}/{code}_score">
            <label>{html.escape(short)} Score / Result*</label>
          </input>
          <input ref="/data/g_assessment/scales/{code}/{code}_interpretation">
            <label>{html.escape(short)} Interpretation*</label>
          </input>
        </group>""")
    body_scale_xml = '\n'.join(body_scale)

    return f"""<?xml version="1.0"?>
<h:html xmlns="http://www.w3.org/2002/xforms" xmlns:h="http://www.w3.org/1999/xhtml" xmlns:ev="http://www.w3.org/2001/xml-events" xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:jr="http://openrosa.org/javarosa" xmlns:orx="http://openrosa.org/xforms" xmlns:odk="http://www.opendatakit.org/xforms">
  <h:head>
    <h:title>Assessment Visit</h:title>
    <model odk:xforms-version="1.0.0">
      <instance>
        <data id="assessment_visit" version="2026-11-28 00-00" prefix="J1!assessment_visit!" delimiter="#">
          <inputs>
            <meta>
              <location>
                <lat/>
                <long/>
                <error/>
                <message/>
              </location>
            </meta>
            <source/>
            <source_id/>
            <user>
              <contact_id/>
              <name/>
            </user>
            <contact>
              <_id/>
              <patient_id/>
              <name/>
              <age/>
              <gender/>
              <phone/>
              <education_level/>
              <cr_no/>
            </contact>
          </inputs>
          <patient_id/>
          <patient_uuid/>
          <patient_name/>
          <patient_sex/>
          <patient_age/>
          <patient_phone/>
          <patient_education/>
          <patient_cr_no/>
          <g_patient>
            <assessment_conducted_for>patient</assessment_conducted_for>
            <attendant_name/>
            <attendant_relation/>
            <attendant_phone/>
            <other_person_name/>
            <patient_name_confirm/>
            <patient_cr_confirm/>
          </g_patient>
          <g_consent>
            <consent_mode>written</consent_mode>
            <consent_given>yes</consent_given>
            <consent_doc type="binary"/>
          </g_consent>
          <g_assessment>
            <assessment_datetime/>
            <administered_by/>
            <uploaded_by>project_staff</uploaded_by>
            <scale_used/>
            <scales>
{model_scale_xml}
            </scales>
          </g_assessment>
          <g_clinical>
            <clinical_impression/>
          </g_clinical>
          <g_followup>
            <next_visit_date/>
            <notes/>
            <notes_upload_format>none</notes_upload_format>
            <notes_image type="binary"/>
            <notes_pdf type="binary"/>
            <assessed_by/>
            <reviewed_by/>
          </g_followup>
          <g_office>
            <qc_checked_by/>
            <record_id/>
            <record_id_display/>
            <qc_check_date/>
          </g_office>
          <g_assessment_sheets>
            <assessment_sheet_format>image</assessment_sheet_format>
            <assessment_pdf type="binary"/>
            <assessment_image_front type="binary"/>
            <assessment_image_back type="binary"/>
            <upload_caption/>
          </g_assessment_sheets>
          <meta tag="hidden">
            <instanceID/>
          </meta>
        </data>
      </instance>
      <instance id="contact-summary"/>
      <instance id="user-contact-summary"/>

      <!-- Dropdown Instances -->
      <instance id="assessment_for_list">
        <root>
          <item><name>patient</name><label>Patient</label></item>
          <item><name>attendant</name><label>Attendant</label></item>
          <item><name>other</name><label>Other</label></item>
        </root>
      </instance>

      <instance id="relation_list">
        <root>
{relation_items}
        </root>
      </instance>

      <instance id="consent_mode_list">
        <root>
          <item><name>written</name><label>Written</label></item>
          <item><name>verbal</name><label>Verbal</label></item>
        </root>
      </instance>

      <instance id="yes_no">
        <root>
          <item><name>yes</name><label>Yes</label></item>
          <item><name>no</name><label>No</label></item>
        </root>
      </instance>

      <instance id="uploaded_by_list">
        <root>
          <item><name>office_admin</name><label>Office Administration</label></item>
          <item><name>project_staff</name><label>Project Staff</label></item>
        </root>
      </instance>

      <instance id="scale_list">
        <root>
{scale_items}
        </root>
      </instance>

      <instance id="notes_format_list">
        <root>
          <item><name>none</name><label>No document upload</label></item>
          <item><name>image</name><label>Image</label></item>
          <item><name>pdf</name><label>PDF</label></item>
        </root>
      </instance>

      <instance id="sheet_format_list">
        <root>
          <item><name>image</name><label>Upload Photos (Front and Back)</label></item>
          <item><name>pdf</name><label>Upload PDF Document</label></item>
        </root>
      </instance>

      <!-- Auto-populate Contact Linkage -->
      <bind nodeset="/data/inputs" relevant="false()"/>
      <bind nodeset="/data/patient_id" type="string" calculate="if(string(/data/inputs/contact/patient_id) != '', /data/inputs/contact/patient_id, /data/inputs/contact/_id)"/>
      <bind nodeset="/data/patient_uuid" type="string" calculate=" /data/inputs/contact/_id "/>
      <bind nodeset="/data/patient_name" type="string" calculate=" /data/inputs/contact/name "/>
      <bind nodeset="/data/patient_sex" type="string" calculate=" /data/inputs/contact/gender "/>
      <bind nodeset="/data/patient_age" type="string" calculate=" /data/inputs/contact/age "/>
      <bind nodeset="/data/patient_phone" type="string" calculate=" /data/inputs/contact/phone "/>
      <bind nodeset="/data/patient_education" type="string" calculate=" /data/inputs/contact/education_level "/>
      <bind nodeset="/data/patient_cr_no" type="string" calculate=" /data/inputs/contact/cr_no "/>

      <!-- 1. Patient / Attendant / Other Details -->
      <bind nodeset="/data/g_patient/assessment_conducted_for" type="string" required="true()"/>
      <bind nodeset="/data/g_patient/attendant_name" type="string" relevant="/data/g_patient/assessment_conducted_for = 'attendant'" required="/data/g_patient/assessment_conducted_for = 'attendant'"/>
      <bind nodeset="/data/g_patient/attendant_relation" type="string" relevant="/data/g_patient/assessment_conducted_for = 'attendant'" required="/data/g_patient/assessment_conducted_for = 'attendant'"/>
      <bind nodeset="/data/g_patient/attendant_phone" type="string" relevant="/data/g_patient/assessment_conducted_for = 'attendant'" required="/data/g_patient/assessment_conducted_for = 'attendant'" constraint="regex(., '^[0-9]{{10}}$')" jr:constraintMsg="Enter a valid 10-digit mobile number."/>
      <bind nodeset="/data/g_patient/other_person_name" type="string" relevant="/data/g_patient/assessment_conducted_for = 'other'" required="/data/g_patient/assessment_conducted_for = 'other'"/>
      <bind nodeset="/data/g_patient/patient_name_confirm" type="string" relevant="/data/g_patient/assessment_conducted_for = 'patient' or /data/g_patient/assessment_conducted_for = 'attendant'" required="/data/g_patient/assessment_conducted_for = 'patient' or /data/g_patient/assessment_conducted_for = 'attendant'"/>
      <setvalue ref="/data/g_patient/patient_name_confirm" value=" /data/inputs/contact/name " event="odk-instance-first-load"/>
      <bind nodeset="/data/g_patient/patient_cr_confirm" type="string" relevant="/data/g_patient/assessment_conducted_for = 'patient'" required="/data/g_patient/assessment_conducted_for = 'patient'"/>
      <setvalue ref="/data/g_patient/patient_cr_confirm" value=" /data/inputs/contact/cr_no " event="odk-instance-first-load"/>

      <!-- 2. Consent Details -->
      <bind nodeset="/data/g_consent/consent_mode" type="string" required="true()"/>
      <bind nodeset="/data/g_consent/consent_given" type="string" required="true()"/>
      <bind nodeset="/data/g_consent/consent_doc" type="binary" required="false()"/>

      <!-- 3. Assessment Date & Staff Details -->
      <bind nodeset="/data/g_assessment/assessment_datetime" type="dateTime" required="true()"/>
      <setvalue ref="/data/g_assessment/assessment_datetime" value="now()" event="odk-instance-first-load"/>
      <bind nodeset="/data/g_assessment/administered_by" type="string" required="true()"/>
      <bind nodeset="/data/g_assessment/uploaded_by" type="string" required="true()"/>

      <!-- 4. Assessment Scales Multi-Select -->
      <bind nodeset="/data/g_assessment/scale_used" type="string" required="true()"/>
{binds_scale_xml}

      <!-- 5. Clinical Diagnosis & Follow-up -->
      <bind nodeset="/data/g_clinical/clinical_impression" type="string" required="false()"/>
      <bind nodeset="/data/g_followup/next_visit_date" type="date" required="false()"/>

      <!-- 6. Notes & Attachments -->
      <bind nodeset="/data/g_followup/notes" type="string" required="false()"/>
      <bind nodeset="/data/g_followup/notes_upload_format" type="string" required="false()"/>
      <bind nodeset="/data/g_followup/notes_image" type="binary" relevant="/data/g_followup/notes_upload_format = 'image'" required="/data/g_followup/notes_upload_format = 'image'"/>
      <bind nodeset="/data/g_followup/notes_pdf" type="binary" relevant="/data/g_followup/notes_upload_format = 'pdf'" required="/data/g_followup/notes_upload_format = 'pdf'"/>

      <!-- 7. Staff Names (Assessed by / Reviewed by) -->
      <bind nodeset="/data/g_followup/assessed_by" type="string" required="true()"/>
      <setvalue ref="/data/g_followup/assessed_by" value=" /data/inputs/user/name " event="odk-instance-first-load"/>
      <bind nodeset="/data/g_followup/reviewed_by" type="string" required="false()"/>
      <setvalue ref="/data/g_followup/reviewed_by" value=" /data/inputs/user/name " event="odk-instance-first-load"/>

      <!-- 8. Quality Control -->
      <bind nodeset="/data/g_office/qc_checked_by" type="string" required="false()"/>
      <bind nodeset="/data/g_office/record_id" type="string" calculate="if(string( /data/inputs/contact/patient_id ) != '', /data/inputs/contact/patient_id , /data/inputs/contact/_id )"/>
      <bind nodeset="/data/g_office/record_id_display" type="string" readonly="true()"/>
      <bind nodeset="/data/g_office/qc_check_date" type="date" required="false()"/>

      <!-- 9. Assessment Sheet Upload -->
      <bind nodeset="/data/g_assessment_sheets/assessment_sheet_format" type="string" required="true()"/>
      <bind nodeset="/data/g_assessment_sheets/assessment_pdf" type="binary" relevant="/data/g_assessment_sheets/assessment_sheet_format = 'pdf'" required="/data/g_assessment_sheets/assessment_sheet_format = 'pdf'"/>
      <bind nodeset="/data/g_assessment_sheets/assessment_image_front" type="binary" relevant="/data/g_assessment_sheets/assessment_sheet_format = 'image'" required="/data/g_assessment_sheets/assessment_sheet_format = 'image'"/>
      <bind nodeset="/data/g_assessment_sheets/assessment_image_back" type="binary" relevant="/data/g_assessment_sheets/assessment_sheet_format = 'image'" required="/data/g_assessment_sheets/assessment_sheet_format = 'image'"/>
      <bind nodeset="/data/g_assessment_sheets/upload_caption" type="string" required="false()"/>

      <bind nodeset="/data/meta/instanceID" type="string" readonly="true()" jr:preload="uid"/>
    </model>
  </h:head>
  <h:body>
    <group appearance="field-list" ref="/data/inputs">
      <label>NO_LABEL</label>
      <group ref="/data/inputs/user">
        <label>NO_LABEL</label>
        <input ref="/data/inputs/user/contact_id"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/user/name"><label>NO_LABEL</label></input>
      </group>
      <group ref="/data/inputs/contact">
        <label>NO_LABEL</label>
        <input ref="/data/inputs/contact/_id"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/contact/patient_id"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/contact/name"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/contact/age"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/contact/gender"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/contact/phone"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/contact/education_level"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/contact/cr_no"><label>NO_LABEL</label></input>
      </group>
    </group>

    <!-- 1. Patient / Attendant / Other Details -->
    <group appearance="field-list" ref="/data/g_patient">
      <label>Patient &amp; Respondent Details</label>

      <select1 ref="/data/g_patient/assessment_conducted_for">
        <label>Assessment is being conducted for*</label>
        <itemset nodeset="instance('assessment_for_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <input ref="/data/g_patient/attendant_name">
        <label>Attendant Name*</label>
      </input>
      <select1 ref="/data/g_patient/attendant_relation">
        <label>Attendant Relation to Patient*</label>
        <itemset nodeset="instance('relation_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/g_patient/attendant_phone">
        <label>Attendant Phone Number (10 digits)*</label>
      </input>

      <input ref="/data/g_patient/other_person_name">
        <label>Person Name*</label>
      </input>

      <input ref="/data/g_patient/patient_name_confirm">
        <label>Patient Name*</label>
        <hint>Automatically retrieved from Patient Registration. Edit if needed.</hint>
      </input>

      <input ref="/data/g_patient/patient_cr_confirm">
        <label>CR (Case Record) No.</label>
        <hint>Mandatory when assessment is for Patient; optional for Attendant or Other.</hint>
      </input>
    </group>

    <!-- 2. Consent Details -->
    <group appearance="field-list" ref="/data/g_consent">
      <label>Consent</label>
      <select1 ref="/data/g_consent/consent_mode">
        <label>Type of consent obtained*</label>
        <itemset nodeset="instance('consent_mode_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <select1 ref="/data/g_consent/consent_given">
        <label>Consent given for screening*</label>
        <hint>Explain purpose, confidentiality, and the right to stop at any time.</hint>
        <itemset nodeset="instance('yes_no')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <upload ref="/data/g_consent/consent_doc" mediatype="image/*,application/pdf">
        <label>Consent form / document (upload optional)</label>
        <hint>Upload photo or PDF of signed consent form (optional).</hint>
      </upload>
    </group>

    <!-- 3. Assessment Date & Staff Details -->
    <group appearance="field-list" ref="/data/g_assessment">
      <label>Assessment</label>
      <input ref="/data/g_assessment/assessment_datetime">
        <label>Date &amp; time of assessment*</label>
      </input>
      <input ref="/data/g_assessment/administered_by">
        <label>Administered by (staff name/s)*</label>
      </input>
      <select1 ref="/data/g_assessment/uploaded_by">
        <label>Uploaded by*</label>
        <itemset nodeset="instance('uploaded_by_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <select ref="/data/g_assessment/scale_used">
        <label>Assessment scale(s) used*</label>
        <hint>Select all scales administered in this visit.</hint>
        <itemset nodeset="instance('scale_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select>

      <group ref="/data/g_assessment/scales">
        <label>Scale Results &amp; Interpretation</label>
{body_scale_xml}
      </group>
    </group>

    <!-- 4. Clinical Diagnosis & Impression -->
    <group appearance="field-list" ref="/data/g_clinical">
      <label>Clinical Impression</label>
      <input ref="/data/g_clinical/clinical_impression" appearance="multiline">
        <label>Professional Diagnosis / Clinical Impression</label>
        <hint>Optional post-assessment clinical impression.</hint>
      </input>
    </group>

    <!-- 5. Follow-up & Notes -->
    <group appearance="field-list" ref="/data/g_followup">
      <label>Follow-up &amp; Notes</label>
      <input ref="/data/g_followup/next_visit_date">
        <label>Follow-up / next visit date</label>
      </input>
      <input ref="/data/g_followup/notes" appearance="multiline">
        <label>Notes</label>
        <hint>Type your clinical notes here, or attach a document below.</hint>
      </input>
      <select1 ref="/data/g_followup/notes_upload_format">
        <label>Are you uploading notes as an Image or PDF?</label>
        <itemset nodeset="instance('notes_format_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <upload ref="/data/g_followup/notes_image" mediatype="image/*" orx:max-pixels="1024">
        <label>Upload Notes Image*</label>
        <hint>Upload a clear photo of clinical notes. Accepts JPG, JPEG, PNG.</hint>
      </upload>
      <upload ref="/data/g_followup/notes_pdf" mediatype="application/pdf">
        <label>Upload Notes PDF*</label>
        <hint>Upload clinical notes as PDF document.</hint>
      </upload>
      <input ref="/data/g_followup/assessed_by">
        <label>Assessed by (staff - name &amp; signature)*</label>
      </input>
      <input ref="/data/g_followup/reviewed_by">
        <label>Reviewed by (staff - name &amp; signature)</label>
      </input>
    </group>

    <!-- 6. Quality Control -->
    <group appearance="field-list" ref="/data/g_office">
      <label>For office use only (Quality Control)</label>
      <input ref="/data/g_office/record_id_display">
        <label> **Participant Kobo / CHT ID:** <output value=" /data/g_office/record_id "/></label>
      </input>
      <input ref="/data/g_office/qc_checked_by">
        <label>Quality control - checked by (name)</label>
      </input>
      <input ref="/data/g_office/qc_check_date">
        <label>Quality control checking date</label>
      </input>
    </group>

    <!-- 7. Assessment Sheet Upload -->
    <group appearance="field-list" ref="/data/g_assessment_sheets">
      <label>Assessment Sheet Upload</label>
      <select1 ref="/data/g_assessment_sheets/assessment_sheet_format">
        <label>Are you uploading the Assessment Sheet as Photos or PDF?*</label>
        <itemset nodeset="instance('sheet_format_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <upload ref="/data/g_assessment_sheets/assessment_image_front" mediatype="image/*" orx:max-pixels="1024">
        <label>Upload Assessment Sheet Front Side (Photo)*</label>
        <hint>Upload clear photo of the front page. Accepts JPG, JPEG, PNG. (&lt; 30MB)</hint>
      </upload>
      <upload ref="/data/g_assessment_sheets/assessment_image_back" mediatype="image/*" orx:max-pixels="1024">
        <label>Upload Assessment Sheet Back Side (Photo)*</label>
        <hint>Upload clear photo of the back page. Accepts JPG, JPEG, PNG. (&lt; 30MB)</hint>
      </upload>

      <upload ref="/data/g_assessment_sheets/assessment_pdf" mediatype="application/pdf">
        <label>Upload Assessment Sheet (PDF)*</label>
        <hint>Upload completed assessment sheet as PDF. Accepts PDF. (&lt; 30MB)</hint>
      </upload>

      <input ref="/data/g_assessment_sheets/upload_caption">
        <label>Attachment Caption / Description (Optional)</label>
      </input>
    </group>

  </h:body>
</h:html>
"""


def main():
    xml_content = generate_form()
    out_path = os.path.join(APP_DIR, 'assessment_visit.xml')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(xml_content)
    print(f'Wrote {out_path} ({len(xml_content)} bytes)')

    # Verify XML well-formedness
    ET.fromstring(xml_content)
    print('  assessment_visit.xml XML is well-formed!')


if __name__ == '__main__':
    main()
