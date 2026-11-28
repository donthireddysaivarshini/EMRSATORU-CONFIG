"""standardize_child_scales.py - Standardize Child / Developmental Scales:
ddst, dst, vsms, vineland, vineland_v2.
"""
import os
import re
import xml.etree.ElementTree as ET

FORMS_DIR = 'forms/app'

COMMON_INSTANCES = """
      <instance id="conducted_for_list">
        <root>
          <item>
            <name>patient</name>
            <label>Patient</label>
          </item>
          <item>
            <name>attendant</name>
            <label>Attendant</label>
          </item>
          <item>
            <name>other</name>
            <label>Other</label>
          </item>
        </root>
      </instance>
      <instance id="relation_list">
        <root>
          <item><name>father</name><label>Father</label></item>
          <item><name>mother</name><label>Mother</label></item>
          <item><name>spouse</name><label>Spouse</label></item>
          <item><name>child</name><label>Child (Son/Daughter)</label></item>
          <item><name>sibling</name><label>Sibling (Brother/Sister)</label></item>
          <item><name>other</name><label>Other Relative / Friend</label></item>
        </root>
      </instance>
      <instance id="upload_format_list">
        <root>
          <item>
            <name>image</name>
            <label>Image</label>
          </item>
          <item>
            <name>pdf</name>
            <label>PDF</label>
          </item>
        </root>
      </instance>
      <instance id="start_action_list">
        <root>
          <item>
            <name>start</name>
            <label>Start Assessment Now</label>
          </item>
        </root>
      </instance>
      <instance id="end_action_list">
        <root>
          <item>
            <name>end</name>
            <label>End Assessment Now</label>
          </item>
        </root>
      </instance>
"""

CONSENT_YES_NO_INSTANCE = """
      <instance id="consent_yes_no">
        <root>
          <item>
            <name>yes</name>
            <label>Yes</label>
          </item>
          <item>
            <name>no</name>
            <label>No</label>
          </item>
        </root>
      </instance>
"""

def standardize_child_scale(scale_key):
    path = os.path.join(FORMS_DIR, f'{scale_key}.xml')
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Update contact inputs to include cr_no if missing
    if '<cr_no/>' not in content:
        content = content.replace('</contact>', '  <cr_no/>\n            </contact>')

    # 2. Add g_patient, g_timing_start to data model instance
    g_patient_data = """          <g_patient>
            <conducted_for/>
            <patient_name_confirm/>
            <patient_cr_confirm/>
            <attendant_name/>
            <attendant_relation/>
            <attendant_phone/>
            <other_person_name/>
            <consent_confirmed/>
            <assessment_date/>
            <patient_age/>
            <administered_by/>
          </g_patient>
          <g_timing_start>
            <action_start/>
            <assessment_start_time/>
            <start_time_display/>
          </g_timing_start>\n"""

    target_group = '<g_meta>' if scale_key == 'ddst' else '<g_intro>'
    content = content.replace(target_group, g_patient_data + '          ' + target_group)

    g_timing_end_data = """          <g_timing_end>
            <action_end/>
            <assessment_end_time/>
            <end_time_display/>
            <assessment_duration_seconds/>
            <assessment_duration_display/>
          </g_timing_end>\n"""
    content = content.replace('<g_supporting_docs>', g_timing_end_data + '          <g_supporting_docs>')
    content = content.replace('<g_supporting_docs>\n', '<g_supporting_docs>\n            <upload_format/>\n')

    # 3. Add instances
    instances_to_add = COMMON_INSTANCES + CONSENT_YES_NO_INSTANCE
    # Find first instance after contact-summary
    content = re.sub(r'(<instance id="[^"]+">\s*<root>)', instances_to_add + r'\1', content, count=1)

    # 4. Add binds
    dob_target = '/data/g_meta/child_dob' if scale_key == 'ddst' else '/data/g_child/child_dob'
    date_target = '/data/g_meta/test_date' if scale_key == 'ddst' else '/data/g_child/assessment_date'

    common_binds = f"""      <!-- Standardized Patient Details & Identification -->
      <bind nodeset="/data/inputs/contact/cr_no" type="string"/>
      <bind nodeset="/data/g_patient/conducted_for" type="string" required="true()"/>
      <bind nodeset="/data/g_patient/patient_name_confirm" type="string" relevant="../conducted_for = 'patient' or ../conducted_for = 'attendant'" required="../conducted_for = 'patient' or ../conducted_for = 'attendant'"/>
      <setvalue ref="/data/g_patient/patient_name_confirm" value=" /data/inputs/contact/name " event="odk-instance-first-load"/>
      
      <bind nodeset="/data/g_patient/patient_cr_confirm" type="string" relevant="../conducted_for = 'patient'" required="../conducted_for = 'patient'"/>
      <setvalue ref="/data/g_patient/patient_cr_confirm" value=" /data/inputs/contact/cr_no " event="odk-instance-first-load"/>

      <bind nodeset="/data/g_patient/attendant_name" type="string" relevant="../conducted_for = 'attendant'" required="../conducted_for = 'attendant'"/>
      <bind nodeset="/data/g_patient/attendant_relation" type="string" relevant="../conducted_for = 'attendant'" required="../conducted_for = 'attendant'"/>
      <bind nodeset="/data/g_patient/attendant_phone" type="string" relevant="../conducted_for = 'attendant'" required="../conducted_for = 'attendant'" constraint="regex(., '^[0-9]{{10}}$')" jr:constraintMsg="Enter a valid 10-digit mobile number."/>

      <bind nodeset="/data/g_patient/other_person_name" type="string" relevant="../conducted_for = 'other'" required="../conducted_for = 'other'"/>

      <bind nodeset="/data/g_patient/consent_confirmed" type="string" required="true()"/>
      <bind nodeset="/data/g_patient/assessment_date" type="date" required="true()" calculate="if(. = '', today(), .)" constraint=". &lt;= today()" jr:constraintMsg="Date of assessment cannot be in the future."/>
      
      <!-- Optional Age: retrieved from contact, editable, optional -->
      <bind nodeset="/data/g_patient/patient_age" type="int" required="false()"/>
      <setvalue ref="/data/g_patient/patient_age" value=" /data/inputs/contact/age " event="odk-instance-first-load"/>

      <!-- Administered By / Clinical Staff Name -->
      <bind nodeset="/data/g_patient/administered_by" type="string" required="true()"/>
      <setvalue ref="/data/g_patient/administered_by" value=" /data/inputs/user/name " event="odk-instance-first-load"/>

      <!-- Backward Compatibility & Sync for date_target -->
      <bind nodeset="{date_target}" type="date" calculate="/data/g_patient/assessment_date"/>

      <!-- Safe DOB calculation to protect CA and DQ/SQ scoring -->
      <bind nodeset="{dob_target}" type="date" calculate="if(/data/inputs/contact/date_of_birth != '', /data/inputs/contact/date_of_birth, if(/data/g_patient/patient_age != '', date(decimal-date-time(today()) - (/data/g_patient/patient_age * 365.25)), ''))"/>

      <!-- Start Timestamp Trigger -->
      <bind nodeset="/data/g_timing_start/action_start" type="string" required="true()"/>
      <bind nodeset="/data/g_timing_start/assessment_start_time" type="dateTime" calculate="if(/data/g_timing_start/action_start = 'start' and . = '', now(), .)" readonly="true()"/>
      <bind nodeset="/data/g_timing_start/start_time_display" readonly="true()" type="string" relevant="/data/g_timing_start/assessment_start_time != ''"/>

      <!-- End Timestamp Trigger & Duration -->
      <bind nodeset="/data/g_timing_end/action_end" type="string" required="true()"/>
      <bind nodeset="/data/g_timing_end/assessment_end_time" type="dateTime" calculate="if(/data/g_timing_end/action_end = 'end' and . = '', now(), .)" constraint=". &gt;= /data/g_timing_start/assessment_start_time" jr:constraintMsg="Assessment end time cannot be earlier than start time." readonly="true()"/>
      <bind nodeset="/data/g_timing_end/end_time_display" readonly="true()" type="string" relevant="/data/g_timing_end/assessment_end_time != ''"/>
      <bind nodeset="/data/g_timing_end/assessment_duration_seconds" type="int" calculate="if(/data/g_timing_end/assessment_end_time != '' and /data/g_timing_start/assessment_start_time != '', round((decimal-date-time(/data/g_timing_end/assessment_end_time) - decimal-date-time(/data/g_timing_start/assessment_start_time)) * 86400), '')"/>
      <bind nodeset="/data/g_timing_end/assessment_duration_display" readonly="true()" type="string" relevant="/data/g_timing_end/assessment_end_time != ''"/>

      <!-- Supporting Docs / Upload Format -->
      <bind nodeset="/data/g_supporting_docs/upload_format" type="string" required="false()"/>
"""

    # Remove old date_target and dob_target binds
    content = re.sub(rf'\s*<bind nodeset="{re.escape(date_target)}"[^>]*/>', '', content)
    content = re.sub(rf'\s*<bind nodeset="{re.escape(dob_target)}"[^>]*/>', '', content)

    # Insert common binds
    content = re.sub(r'(<bind nodeset="/data/patient_name"[^>]*/>)', r'\1\n' + common_binds, content)

    # Update upload binds to be conditional
    content = re.sub(r'<bind nodeset="/data/g_supporting_docs/upload_scale_image"[^>]*/>',
                     r'<bind nodeset="/data/g_supporting_docs/upload_scale_image" type="binary" relevant="../upload_format = \'image\'" required="../upload_format = \'image\'"/>', content)
    content = re.sub(r'<bind nodeset="/data/g_supporting_docs/upload_scale_pdf"[^>]*/>',
                     r'<bind nodeset="/data/g_supporting_docs/upload_scale_pdf" type="binary" relevant="../upload_format = \'pdf\'" required="../upload_format = \'pdf\'"/>', content)

    # 5. Body updates
    new_patient_body = """    <group appearance="field-list" ref="/data/g_patient">
      <label>Patient details &amp; consent</label>
      <select1 ref="/data/g_patient/conducted_for">
        <label>Assessment is being conducted for*</label>
        <itemset nodeset="instance('conducted_for_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/g_patient/patient_name_confirm">
        <label>Patient Name*</label>
        <hint>Automatically retrieved from Patient Registration. Edit if needed.</hint>
      </input>
      <input ref="/data/g_patient/patient_cr_confirm">
        <label>CR (Case Record) No.*</label>
        <hint>Mandatory when assessment is for Patient; optional for Attendant or Other.</hint>
      </input>
      <input ref="/data/g_patient/attendant_name">
        <label>Attendant Name*</label>
      </input>
      <select1 ref="/data/g_patient/attendant_relation">
        <label>Attendant Relation*</label>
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
      <select1 ref="/data/g_patient/consent_confirmed">
        <label>Did the patient (or guardian) provide informed consent for this assessment?*</label>
        <itemset nodeset="instance('consent_yes_no')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/g_patient/assessment_date">
        <label>Date of assessment*</label>
      </input>
      <input ref="/data/g_patient/patient_age">
        <label>Age (years)</label>
        <hint>Optional. Age of the patient.</hint>
      </input>
      <input ref="/data/g_patient/administered_by">
        <label>Clinical Staff Name*</label>
        <hint>Authenticated staff administering this assessment.</hint>
      </input>
    </group>

    <group appearance="field-list" ref="/data/g_timing_start">
      <label>Assessment Timing - Start</label>
      <select1 appearance="horizontal-compact" ref="/data/g_timing_start/action_start">
        <label>Start Assessment*</label>
        <itemset nodeset="instance('start_action_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/g_timing_start/start_time_display">
        <label>⏱️ **Assessment Start Time Recorded:** <output value=" /data/g_timing_start/assessment_start_time "/></label>
      </input>
    </group>"""

    # Insert new patient & timing start body right before the first clinical group
    insert_before = '<group appearance="field-list" ref="/data/g_meta">' if scale_key == 'ddst' else '<group appearance="field-list" ref="/data/g_intro">'
    content = content.replace(insert_before, new_patient_body + '\n    ' + insert_before)

    # Remove visible test_date/assessment_date and child_dob inputs from body
    content = re.sub(rf'\s*<input ref="{re.escape(date_target)}">[\s\S]*?</input>', '', content)
    content = re.sub(rf'\s*<input ref="{re.escape(dob_target)}">[\s\S]*?</input>', '', content)

    timing_end_body = """    <group appearance="field-list" ref="/data/g_timing_end">
      <label>Assessment Timing - End &amp; Duration</label>
      <select1 appearance="horizontal-compact" ref="/data/g_timing_end/action_end">
        <label>End Assessment*</label>
        <itemset nodeset="instance('end_action_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/g_timing_end/end_time_display">
        <label>⏱️ **Assessment End Time Recorded:** <output value=" /data/g_timing_end/assessment_end_time "/></label>
      </input>
      <input ref="/data/g_timing_end/assessment_duration_display">
        <label>⌛ **Total Duration:** <output value="concat(int(/data/g_timing_end/assessment_duration_seconds div 60), ' min ', int(/data/g_timing_end/assessment_duration_seconds mod 60), ' sec')"/></label>
      </input>
    </group>"""

    new_supporting_docs = """    <group appearance="field-list" ref="/data/g_supporting_docs">
      <label>Supporting Documents / Scale Upload</label>
      <select1 appearance="horizontal-compact" ref="/data/g_supporting_docs/upload_format">
        <label>Are you uploading an Image or PDF?</label>
        <hint>Optional. Select the format of the completed assessment sheet if you wish to upload.</hint>
        <itemset nodeset="instance('upload_format_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <upload ref="/data/g_supporting_docs/upload_scale_image" mediatype="image/*">
        <label>Upload completed scale / assessment sheet (image)*</label>
        <hint>Upload clear photos of the completed paper scale, consent form, or supporting assessment document. Accepts JPG, JPEG, PNG.</hint>
      </upload>
      <upload ref="/data/g_supporting_docs/upload_scale_pdf" mediatype="application/*">
        <label>Upload completed scale / assessment sheet (PDF)*</label>
        <hint>Upload a PDF of the completed paper scale if not already uploaded as image. Accepts PDF.</hint>
      </upload>
      <input ref="/data/g_supporting_docs/upload_caption">
        <label>Attachment caption / description (optional)</label>
      </input>
    </group>"""

    content = re.sub(r'\s*<group appearance="field-list" ref="/data/g_supporting_docs">[\s\S]*?</group>', '\n' + timing_end_body + '\n' + new_supporting_docs, content, count=1)

    # 6. Terminology update
    content = content.replace('<label>Select participant</label>', '<label>Select patient</label>')
    content = content.replace('<label>Participant</label>', '<label>Patient</label>')

    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

    ET.parse(path)
    print(f"  [SUCCESS] {scale_key}.xml standardized and XML well-formed!")

for sk in ['ddst', 'dst', 'vsms', 'vineland', 'vineland_v2']:
    print(f"Standardizing {sk}...")
    standardize_child_scale(sk)

print("\nAll 5 child/developmental scale forms successfully standardized!")
