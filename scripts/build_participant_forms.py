"""build_participant_forms.py - Generate revised participant-create.xml and participant-edit.xml
according to Patient Registration Form - Revised Requirements (Version 1).
"""

import html
import os
import xml.etree.ElementTree as ET

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTACT_DIR = os.path.join(REPO_DIR, 'forms', 'contact')

# -------------------------------------------------------------
# Dropdown Options
# -------------------------------------------------------------
GENDERS = [
    ('male', 'Male'),
    ('female', 'Female'),
    ('other', 'Other'),
]

ASSESSMENT_FOR = [
    ('patient', 'Patient'),
    ('attendant', 'Attendant'),
    ('other', 'Other'),
]

RELATIONS = [
    ('spouse', 'Spouse (Husband / Wife)'),
    ('child', 'Son / Daughter'),
    ('parent', 'Father / Mother'),
    ('sibling', 'Brother / Sister'),
    ('other', 'Other relative / Caregiver'),
]

HOSPITALS = [
    ('nims', 'NIMS (Nizam\'s Institute of Medical Sciences)'),
    ('other', 'Other Hospital (specify)'),
]

WARDS_DEPTS = [
    ('neurology', 'Neurology'),
    ('movement_disorder', 'Movement Disorder Clinic'),
    ('pediatric_neurology', 'Pediatric Neurology'),
    ('clinical_immunology_rheumatology', 'Clinical Immunology & Rheumatology'),
    ('psychiatry', 'Psychiatry'),
    ('ctvs', 'Cardiovascular & Thoracic Surgery (CTVS)'),
    ('gastroenterology', 'Gastroenterology'),
    ('other', 'Other (specify)'),
]

EDUCATION_LEVELS = [
    ('not_studied', 'Not studied in school'),
    ('elementary_middle', 'Elementary - middle school'),
    ('upto_high_school', 'Upto High School'),
    ('completed_high_school', 'Completed High School'),
    ('intermediate_puc', 'S.S.L.C. / PUC (Intermediate)'),
    ('vocational_technical', 'Vocational / Technical'),
    ('graduate', 'Graduate - Degree'),
    ('post_graduate', 'Post Graduate'),
    ('phd', 'PhD'),
    ('other', 'Others'),
]

CURRENT_STATUSES = [
    ('working', 'Working'),
    ('student', 'Student'),
    ('homemaker', 'Homemaker'),
    ('unemployed', 'Unemployed'),
    ('retired', 'Retired'),
    ('other', 'Other'),
]

OCCUPATIONS = [
    ('formally_employed', 'Formally Employed (Govt / Pvt / MNC)'),
    ('informally_employed', 'Informally Employed (Casual labour / Daily wage)'),
    ('self_employed', 'Self-Employed (Agriculture, Small business, etc.)'),
    ('other', 'Other (specify)'),
]

COUNTRY_CODES = [
    ('+91', '+91 (India)'),
    ('+1', '+1 (USA / Canada)'),
    ('+44', '+44 (UK)'),
    ('+971', '+971 (UAE)'),
    ('+966', '+966 (Saudi Arabia)'),
    ('other', 'Other country code'),
]

DOCTORS = [
    ('dr_suryaprabha', 'Dr. Suryaprabha'),
    ('dr_sireesha', 'Dr. Sireesha'),
    ('dr_phani_shankar', 'Dr. Phani Shankar'),
    ('dr_phanindra_suchanda', 'Dr. Phanindra / Dr. Suchanda Bhattacharyya'),
    ('dr_amaresh_rao', 'Dr. Amaresh Rao Malempati'),
    ('dr_liza_rajashekar', 'Dr. Liza Rajashekar'),
    ('dr_hari_krishna', 'Dr. Hari Krishna'),
    ('dr_asma', 'Dr. Asma'),
    ('dr_harika', 'Dr. Harika'),
    ('dr_shreya', 'Dr. Shreya'),
    ('dr_priyanka', 'Dr. Priyanka'),
    ('dr_reeshma', 'Dr. Reeshma'),
    ('dr_soha', 'Dr. Soha'),
    ('dr_suneel_kumar', 'Dr. Suneel Kumar'),
    ('dr_dileep', 'Dr. Dileep'),
    ('dr_padmaja', 'Dr. Padmaja'),
    ('dr_prakruta', 'Dr. Prakruta'),
    ('opd', 'OPD / Walk-in'),
    ('other', 'Other Doctor (specify)'),
]

HEALTH_COMPLAINTS = [
    ('parkinsons_tremors', 'Parkinson\'s / Movement Disorder / Tremors'),
    ('dbs_evaluation', 'DBS Evaluation / Pre-DBS Clearance'),
    ('memory_complaints', 'Memory Complaints / Forgetfulness / Cognitive Decline'),
    ('stroke_ischemia', 'Stroke / Ischemia / Post-Stroke Follow-up'),
    ('seizures_fits', 'Seizures / Fits / Epilepsy'),
    ('developmental_delay', 'Developmental Delay / GDD / Delayed Milestones'),
    ('speech_language', 'Speech & Language Disturbances / Aphasia / Dysarthria'),
    ('behavioral_psychiatric', 'Behavioral Changes / Psychiatric Symptoms / Hallucinations'),
    ('tbi_head_injury', 'Traumatic Brain Injury (TBI) / Head Injury'),
    ('sleep_disturbances', 'Sleep Disturbances / Insomnia / Sleep Apnea'),
    ('headache_migraine', 'Headache / Migraine / Facial Pain'),
    ('neuropathy_numbness', 'Neuropathy / Numbness / Tingling / Weakness'),
    ('falls_balance', 'Frequent Falls / Balance Issues / Giddiness'),
    ('academic_iq', 'Academic / IQ / Learning Difficulties'),
    ('other', 'Other Clinical Complaint (specify)'),
]

STATES = [
    ('telangana', 'Telangana'),
    ('andhra_pradesh', 'Andhra Pradesh'),
    ('other', 'Other State'),
]

DISTRICTS = [
    # Telangana (33)
    ('adilabad', 'Adilabad', 'telangana'),
    ('bhadradri_kothagudem', 'Bhadradri Kothagudem', 'telangana'),
    ('hanumakonda', 'Hanumakonda', 'telangana'),
    ('hyderabad', 'Hyderabad', 'telangana'),
    ('jagtial', 'Jagtial', 'telangana'),
    ('jangaon', 'Jangaon', 'telangana'),
    ('jayashankar_bhupalpally', 'Jayashankar Bhupalpally', 'telangana'),
    ('jogulamba_gadwal', 'Jogulamba Gadwal', 'telangana'),
    ('kamareddy', 'Kamareddy', 'telangana'),
    ('karimnagar', 'Karimnagar', 'telangana'),
    ('khammam', 'Khammam', 'telangana'),
    ('kumuram_bheem', 'Kumuram Bheem Asifabad', 'telangana'),
    ('mahabubabad', 'Mahabubabad', 'telangana'),
    ('mahabubnagar', 'Mahabubnagar', 'telangana'),
    ('mancherial', 'Mancherial', 'telangana'),
    ('medak', 'Medak', 'telangana'),
    ('medchal_malkajgiri', 'Medchal-Malkajgiri', 'telangana'),
    ('mulugu', 'Mulugu', 'telangana'),
    ('nagarkurnool', 'Nagarkurnool', 'telangana'),
    ('nalgonda', 'Nalgonda', 'telangana'),
    ('narayanpet', 'Narayanpet', 'telangana'),
    ('nirmal', 'Nirmal', 'telangana'),
    ('nizamabad', 'Nizamabad', 'telangana'),
    ('peddapalli', 'Peddapalli', 'telangana'),
    ('rajanna_sircilla', 'Rajanna Sircilla', 'telangana'),
    ('rangareddy', 'Rangareddy', 'telangana'),
    ('sangareddy', 'Sangareddy', 'telangana'),
    ('siddipet', 'Siddipet', 'telangana'),
    ('suryapet', 'Suryapet', 'telangana'),
    ('vikarabad', 'Vikarabad', 'telangana'),
    ('wanaparthy', 'Wanaparthy', 'telangana'),
    ('warangal', 'Warangal', 'telangana'),
    ('yadadri_bhuvanagiri', 'Yadadri Bhuvanagiri', 'telangana'),
    # Andhra Pradesh (26)
    ('alluri_sitharama_raju', 'Alluri Sitharama Raju', 'andhra_pradesh'),
    ('anakapalli', 'Anakapalli', 'andhra_pradesh'),
    ('ananthapuramu', 'Ananthapuramu', 'andhra_pradesh'),
    ('annamayya', 'Annamayya', 'andhra_pradesh'),
    ('bapatla', 'Bapatla', 'andhra_pradesh'),
    ('chittoor', 'Chittoor', 'andhra_pradesh'),
    ('dr_br_ambedkar_konaseema', 'Dr. B.R. Ambedkar Konaseema', 'andhra_pradesh'),
    ('east_godavari', 'East Godavari', 'andhra_pradesh'),
    ('eluru', 'Eluru', 'andhra_pradesh'),
    ('guntur', 'Guntur', 'andhra_pradesh'),
    ('kakinada', 'Kakinada', 'andhra_pradesh'),
    ('krishna', 'Krishna', 'andhra_pradesh'),
    ('kurnool', 'Kurnool', 'andhra_pradesh'),
    ('nandyal', 'Nandyal', 'andhra_pradesh'),
    ('ntr', 'NTR (Vijayawada)', 'andhra_pradesh'),
    ('palnadu', 'Palnadu', 'andhra_pradesh'),
    ('parvathipuram_manyam', 'Parvathipuram Manyam', 'andhra_pradesh'),
    ('prakasam', 'Prakasam', 'andhra_pradesh'),
    ('spsr_nellore', 'SPSR Nellore', 'andhra_pradesh'),
    ('sri_sathya_sai', 'Sri Sathya Sai', 'andhra_pradesh'),
    ('srikakulam', 'Srikakulam', 'andhra_pradesh'),
    ('tirupati', 'Tirupati', 'andhra_pradesh'),
    ('visakhapatnam', 'Visakhapatnam', 'andhra_pradesh'),
    ('vizianagaram', 'Vizianagaram', 'andhra_pradesh'),
    ('west_godavari', 'West Godavari', 'andhra_pradesh'),
    ('ysr_kadapa', 'YSR Kadapa', 'andhra_pradesh'),
    # Other fallback
    ('other', 'Other District (specify)', 'other'),
    ('other_tg', 'Other District in Telangana', 'telangana'),
    ('other_ap', 'Other District in AP', 'andhra_pradesh'),
]


def make_instances():
    xml = []
    def add_list(list_id, items, has_state=False):
        xml.append(f'      <instance id="{list_id}">\\n        <root>')
        for item in items:
            if has_state:
                k, v, s = item
                xml.append(f'          <item><name>{k}</name><label>{html.escape(v)}</label><state>{s}</state></item>')
            else:
                k, v = item
                xml.append(f'          <item><name>{k}</name><label>{html.escape(v)}</label></item>')
        xml.append('        </root>\\n      </instance>')

    add_list("yes_no_recall", [("unable_to_recall", "Unable to recall / Unable to answer")])
    add_list("patient_source_list", [("nims", "NIMS"), ("organization", "Organization"), ("other", "Other")])
    add_list("yes_no_list", [("yes", "Yes"), ("no", "No")])
    add_list("gender_list", GENDERS)
    add_list("marital_status_list", [
        ("married", "Married"),
        ("never_married", "Never married"),
        ("widowed", "Widowed (spouse has died)"),
        ("separated", "Separated (living apart, no legal divorce)"),
        ("deserted", "Deserted (spouse left / abandoned)"),
        ("divorced", "Divorced (legal)"),
    ])
    add_list("assessment_for_list", ASSESSMENT_FOR)
    add_list("relation_list", RELATIONS)
    add_list("hospital_list", HOSPITALS)
    add_list("ward_dept_list", WARDS_DEPTS)
    add_list("education_list", EDUCATION_LEVELS)
    add_list("current_status_list", CURRENT_STATUSES)
    add_list("occupation_list", OCCUPATIONS)
    add_list("country_code_list", COUNTRY_CODES)
    add_list("doctor_list", DOCTORS)
    add_list("complaint_list", HEALTH_COMPLAINTS)
    add_list("state_list", STATES)
    add_list("district_list", DISTRICTS, has_state=True)

    return '\n'.join(xml)


def generate_create_form():
    instances = make_instances()

    return f"""<?xml version="1.0"?>
<h:html xmlns="http://www.w3.org/2002/xforms" xmlns:h="http://www.w3.org/1999/xhtml" xmlns:ev="http://www.w3.org/2001/xml-events" xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:jr="http://openrosa.org/javarosa" xmlns:orx="http://openrosa.org/xforms" xmlns:odk="http://www.opendatakit.org/xforms">
  <h:head>
    <h:title>New Participant</h:title>
    <model odk:xforms-version="1.0.0">
      <instance>
        <data id="contact:participant:create" version="2026-11-28 00-00" prefix="J1!contact:participant:create!" delimiter="#">
          <inputs>
            <meta>
              <location>
                <lat/>
                <long/>
                <error/>
                <message/>
              </location>
            </meta>
            <user>
              <contact_id/>
              <facility_id/>
              <name/>
            </user>
          </inputs>
          <participant>
            <parent>PARENT</parent>
            <type>participant</type>
            <registration_date/>
            <ward_dept_no/>
            <ward_dept_no_other/>
            <hospital_name/>
            <hospital_name_other/>
            <assessment_conducted_for>patient</assessment_conducted_for>
            <attendant_name/>
            <attendant_relation/>
            <attendant_phone/>
            <other_person_name/>
            <name/>
            <cr_no/>
            <aadhaar_last4/>
            <age/>
            <year_of_birth/>
            <place_of_birth/>
            <mother_name_unknown/>
            <mother_name/>
            <surname/>
            <marital_status/>
            <spouse_name/>
            <patient_unique_id/>
            <patient_unique_id_note/>
            <gender/>
            <education_level/>
            <current_status/>
            <current_status_other/>
            <occupation/>
            <occupation_other/>
            <phone_country_code>+91</phone_country_code>
            <phone_number/>
            <phone/>
            <state>telangana</state>
            <state_other/>
            <district/>
            <district_other/>
            <city_village/>
            <address/>
            <referral_department/>
            <referral_department_other/>
            <referred_by/>
            <referred_by_other/>
            <referral_complaint/>
            <referral_complaint_other/>
            <notes/>
            <patient_source/>
            <has_op_record/>
            <op_record_front/>
            <op_record_back/>
          </participant>
          <uid_name/>
          <uid_birthplace/>
          <uid_mother/>
          <uid_year/>
          <meta tag="hidden">
            <instanceID/>
          </meta>
        </data>
      </instance>
{instances}
      <bind nodeset="/data/inputs" relevant="false()"/>
      <bind nodeset="/data/inputs/user/contact_id" type="string"/>
      <bind nodeset="/data/inputs/user/facility_id" type="string"/>
      <bind nodeset="/data/inputs/user/name" type="string"/>
      <bind nodeset="/data/participant/parent" type="string"/>
      <bind nodeset="/data/participant/type" type="string"/>
      <bind nodeset="/data/participant/registration_date" type="date" required="true()"/>
      <setvalue ref="/data/participant/registration_date" value="today()" event="odk-instance-first-load"/>

      <bind nodeset="/data/participant/ward_dept_no" type="string" required="true()"/>
      <bind nodeset="/data/participant/ward_dept_no_other" type="string" relevant="/data/participant/ward_dept_no = 'other'" required="/data/participant/ward_dept_no = 'other'"/>

      <bind nodeset="/data/participant/hospital_name" type="string" required="true()"/>
      <bind nodeset="/data/participant/hospital_name_other" type="string" relevant="/data/participant/hospital_name = 'other'" required="/data/participant/hospital_name = 'other'"/>

      <bind nodeset="/data/participant/assessment_conducted_for" type="string" required="true()"/>
      <bind nodeset="/data/participant/attendant_name" type="string" relevant="/data/participant/assessment_conducted_for = 'attendant'" required="/data/participant/assessment_conducted_for = 'attendant'"/>
      <bind nodeset="/data/participant/attendant_relation" type="string" relevant="/data/participant/assessment_conducted_for = 'attendant'" required="/data/participant/assessment_conducted_for = 'attendant'"/>
      <bind nodeset="/data/participant/attendant_phone" type="string" relevant="/data/participant/assessment_conducted_for = 'attendant'" required="/data/participant/assessment_conducted_for = 'attendant'" constraint="regex(., '^[0-9]{{10}}$')" jr:constraintMsg="Enter a valid 10-digit mobile number."/>
      <bind nodeset="/data/participant/other_person_name" type="string" relevant="/data/participant/assessment_conducted_for = 'other'" required="/data/participant/assessment_conducted_for = 'other'"/>

      <bind nodeset="/data/participant/name" type="string" required="true()"/>
      <bind nodeset="/data/participant/cr_no" type="string" required="/data/participant/assessment_conducted_for = 'patient'"/>

      <bind nodeset="/data/participant/aadhaar_last4" type="string" required="true()" constraint="regex(., '^[0-9]{{4}}$')" jr:constraintMsg="Aadhaar must be exactly the last 4 digits."/>
      <bind nodeset="/data/participant/age" type="int" required="true()" constraint=". &gt;= 0 and . &lt;= 130" jr:constraintMsg="Age must be between 0 and 130."/>
      <bind nodeset="/data/participant/year_of_birth" type="int" required="false()" constraint=". &gt;= 1890 and . &lt;= number(format-date(today(), '%Y'))" jr:constraintMsg="Enter a valid 4-digit year."/>
      <bind nodeset="/data/participant/place_of_birth" type="string" required="true()"/>
      <bind nodeset="/data/participant/mother_name_unknown" type="string" required="false()"/>
      <bind nodeset="/data/participant/mother_name" type="string" relevant="not(selected(/data/participant/mother_name_unknown, 'unable_to_recall'))" required="false()"/>
      <bind nodeset="/data/participant/surname" type="string" required="true()"/>
      <bind nodeset="/data/participant/marital_status" type="string" required="true()"/>
      <bind nodeset="/data/participant/spouse_name" type="string" relevant="/data/participant/marital_status != '' and /data/participant/marital_status != 'never_married'" required="/data/participant/marital_status != '' and /data/participant/marital_status != 'never_married'"/>

      <!-- Unique ID calculation -->
      <bind nodeset="/data/uid_name" type="string" calculate="substr(concat(translate(translate(../participant/name, translate(../participant/name, 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', ''), ''), 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'XXX'), 0, 3)"/>
      <bind nodeset="/data/uid_birthplace" type="string" calculate="substr(concat(translate(translate( /data/participant/place_of_birth , translate( /data/participant/place_of_birth , 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', ''), ''), 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'XXX'), 0, 3)"/>
      <bind nodeset="/data/uid_mother" type="string" calculate="substr(concat(translate(translate( /data/participant/mother_name , translate( /data/participant/mother_name , 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', ''), ''), 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'XXX'), 0, 3)"/>
      <bind nodeset="/data/uid_year" type="string" calculate="if(string( /data/participant/year_of_birth ) != '', string( /data/participant/year_of_birth ), string(number(format-date(today(), '%Y')) - number( /data/participant/age )))"/>
      <bind nodeset="/data/participant/patient_unique_id" type="string" calculate="if(. = '', concat('SAT-', substring(translate(uuid(), '-', ''), 1, 10)), .)"/>
      <bind nodeset="/data/participant/patient_unique_id_note" readonly="true()" type="string" relevant="false()"/>

      <bind nodeset="/data/participant/gender" type="string" required="true()"/>
      <bind nodeset="/data/participant/education_level" type="string" required="true()"/>
      <bind nodeset="/data/participant/current_status" type="string" required="true()"/>
      <bind nodeset="/data/participant/current_status_other" type="string" relevant="/data/participant/current_status = 'other'" required="/data/participant/current_status = 'other'"/>
      <bind nodeset="/data/participant/occupation" type="string" relevant="/data/participant/current_status = 'working'" required="/data/participant/current_status = 'working'"/>
      <bind nodeset="/data/participant/occupation_other" type="string" relevant="/data/participant/current_status = 'working' and /data/participant/occupation = 'other'" required="/data/participant/current_status = 'working' and /data/participant/occupation = 'other'"/>

      <bind nodeset="/data/participant/phone_country_code" type="string" required="true()"/>
      <bind nodeset="/data/participant/phone_number" type="string" required="true()" constraint="regex(., '^[0-9]{{10}}$')" jr:constraintMsg="Enter a valid 10-digit mobile number."/>
      <bind nodeset="/data/participant/phone" type="string" calculate="concat( /data/participant/phone_country_code , ' ', /data/participant/phone_number )"/>

      <bind nodeset="/data/participant/state" type="string" required="true()"/>
      <bind nodeset="/data/participant/state_other" type="string" relevant="/data/participant/state = 'other'" required="/data/participant/state = 'other'"/>
      <bind nodeset="/data/participant/district" type="string" required="true()"/>
      <bind nodeset="/data/participant/district_other" type="string" relevant="/data/participant/district = 'other' or /data/participant/district = 'other_tg' or /data/participant/district = 'other_ap'" required="/data/participant/district = 'other' or /data/participant/district = 'other_tg' or /data/participant/district = 'other_ap'"/>
      <bind nodeset="/data/participant/city_village" type="string" required="true()"/>
      <bind nodeset="/data/participant/address" type="string" calculate="concat( /data/participant/city_village , ', ', if( /data/participant/district = 'other' or /data/participant/district = 'other_tg' or /data/participant/district = 'other_ap', /data/participant/district_other , /data/participant/district ), ', ', if( /data/participant/state = 'other', /data/participant/state_other , /data/participant/state ))"/>

      <bind nodeset="/data/participant/referral_department" type="string" required="true()"/>
      <bind nodeset="/data/participant/referral_department_other" type="string" relevant="/data/participant/referral_department = 'other'" required="/data/participant/referral_department = 'other'"/>

      <bind nodeset="/data/participant/referred_by" type="string" required="true()"/>
      <bind nodeset="/data/participant/referred_by_other" type="string" relevant="selected(/data/participant/referred_by, 'other')" required="selected(/data/participant/referred_by, 'other')"/>

      <bind nodeset="/data/participant/referral_complaint" type="string" required="true()"/>
      <bind nodeset="/data/participant/referral_complaint_other" type="string" relevant="selected(/data/participant/referral_complaint, 'other')" required="selected(/data/participant/referral_complaint, 'other')"/>

      <bind nodeset="/data/participant/notes" type="string"/>
      <bind nodeset="/data/participant/patient_source" type="string" required="true()"/>
      <bind nodeset="/data/participant/has_op_record" type="string" relevant="/data/participant/patient_source = 'other'" required="/data/participant/patient_source = 'other'"/>
      <bind nodeset="/data/participant/op_record_front" type="binary" relevant="/data/participant/patient_source = 'nims' or (/data/participant/patient_source = 'other' and /data/participant/has_op_record = 'yes')" required="/data/participant/patient_source = 'nims' or (/data/participant/patient_source = 'other' and /data/participant/has_op_record = 'yes')"/>
      <bind nodeset="/data/participant/op_record_back" type="binary" relevant="/data/participant/patient_source = 'nims' or (/data/participant/patient_source = 'other' and /data/participant/has_op_record = 'yes')" required="/data/participant/patient_source = 'nims' or (/data/participant/patient_source = 'other' and /data/participant/has_op_record = 'yes')"/>

      <bind nodeset="/data/meta/instanceID" type="string" readonly="true()" jr:preload="uid"/>
    </model>
  </h:head>
  <h:body>
    <group appearance="field-list" ref="/data/inputs">
      <label>NO_LABEL</label>
      <group ref="/data/inputs/user">
        <label>NO_LABEL</label>
        <input ref="/data/inputs/user/contact_id"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/user/facility_id"><label>NO_LABEL</label></input>
        <input ref="/data/inputs/user/name"><label>NO_LABEL</label></input>
      </group>
    </group>

    <group appearance="field-list" ref="/data/participant">
      <label>Patient Registration</label>

      <!-- 1. Date -->
      <input ref="/data/participant/registration_date">
        <label>Date</label>
      </input>

      <!-- 2. Ward / Dept No -->
      <select1 ref="/data/participant/ward_dept_no" appearance="minimal">
        <label>Ward / Dept No</label>
        <itemset nodeset="instance('ward_dept_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/ward_dept_no_other">
        <label>Specify Ward / Department No</label>
      </input>

      <!-- 3. Hospital Name -->
      <select1 ref="/data/participant/hospital_name">
        <label>Hospital Name</label>
        <itemset nodeset="instance('hospital_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/hospital_name_other">
        <label>Specify Hospital Name</label>
      </input>

      <!-- 4. Assessment conducted for -->
      <select1 ref="/data/participant/assessment_conducted_for" appearance="minimal">
        <label>Assessment conducted for</label>
        <itemset nodeset="instance('assessment_for_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <!-- 5. Conditional: Attendant / Other -->
      <input ref="/data/participant/attendant_name">
        <label>Attendant Name</label>
      </input>
      <select1 ref="/data/participant/attendant_relation">
        <label>Attendant Relation to Patient</label>
        <itemset nodeset="instance('relation_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/attendant_phone">
        <label>Attendant Phone Number (10 digits)</label>
      </input>

      <input ref="/data/participant/other_person_name">
        <label>Specified Person Name</label>
      </input>

      <!-- Patient Name -->
      <input ref="/data/participant/name">
        <label>Patient Name</label>
      </input>

      <!-- 6. CR No -->
      <input ref="/data/participant/cr_no">
        <label>CR (Case Record) No.</label>
        <hint>Check for an existing participant with this CR No. before creating a new one to avoid duplicates. Mandatory if assessment is for patient.</hint>
      </input>

      <!-- 7. Aadhaar -->
      <input ref="/data/participant/aadhaar_last4">
        <label>Aadhaar (last 4 digits)</label>
        <hint>Enter exactly the last 4 digits of Aadhaar number.</hint>
      </input>

      <!-- 8. Age -->
      <input ref="/data/participant/age">
        <label>Age (in completed years)</label>
      </input>

      <!-- 9. Year of birth -->
      <input ref="/data/participant/year_of_birth">
        <label>Year of birth (Optional)</label>
        <hint>Four digits, e.g. 1956. If not known, leave blank.</hint>
      </input>

      <!-- 10. Place of birth -->
      <input ref="/data/participant/place_of_birth">
        <label>Place of birth (village / town)</label>
      </input>

      <!-- 11. Mother's / Father's name -->
      <select ref="/data/participant/mother_name_unknown">
        <label>Mother's / Father's name</label>
        <itemset nodeset="instance('yes_no_recall')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select>
      <input ref="/data/participant/mother_name">
        <label>Enter Mother's / Father's name</label>
      </input>

      <!-- Surname (conditional label by gender) -->
      <input ref="/data/participant/surname">
        <label>Surname<output value="if(/data/participant/gender = 'female', ' before marriage', '')"/></label>
      </input>

      <!-- Marital Status -->
      <select1 ref="/data/participant/marital_status" appearance="minimal">
        <label>What is your current marital status?</label>
        <itemset nodeset="instance('marital_status_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <!-- Spouse Name (hidden if never_married) -->
      <input ref="/data/participant/spouse_name">
        <label>Spouse Name</label>
      </input>

      <!-- Unique ID Note -->
      <input ref="/data/participant/patient_unique_id_note">
        <label> Patient Unique ID: <output value=" /data/participant/patient_unique_id "/></label>
      </input>

      <!-- 12. Sex -->
      <select1 ref="/data/participant/gender">
        <label>Sex</label>
        <itemset nodeset="instance('gender_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <!-- 13. Education -->
      <select1 ref="/data/participant/education_level" appearance="minimal">
        <label>Education (Highest level completed)</label>
        <itemset nodeset="instance('education_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <!-- 14. Current Status -->
      <select1 ref="/data/participant/current_status" appearance="minimal">
        <label>Current Status</label>
        <itemset nodeset="instance('current_status_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/current_status_other">
        <label>Specify Current Status</label>
      </input>

      <!-- 15. Occupation -->
      <select1 ref="/data/participant/occupation" appearance="minimal">
        <label>Occupation</label>
        <itemset nodeset="instance('occupation_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/occupation_other">
        <label>Specify Occupation</label>
      </input>

      <!-- 16. Phone Number -->
      <group appearance="field-list" ref="/data/participant/phone_row">
        <select1 ref="/data/participant/phone_country_code" appearance="minimal w2">
          <label>Country Code</label>
          <itemset nodeset="instance('country_code_list')/root/item">
            <value ref="name"/>
            <label ref="label"/>
          </itemset>
        </select1>
        <input ref="/data/participant/phone_number" appearance="w4">
          <label>10-digit Mobile Number</label>
          <hint>Enter 10-digit mobile number without country code or spaces.</hint>
        </input>
      </group>

      <!-- 17. Address -->
      <select1 ref="/data/participant/state" appearance="minimal">
        <label>State</label>
        <itemset nodeset="instance('state_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/state_other">
        <label>Specify State</label>
      </input>

      <select1 ref="/data/participant/district" appearance="minimal">
        <label>District</label>
        <itemset nodeset="instance('district_list')/root/item[state=/data/participant/state or (state='other' and /data/participant/state='other')]">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/district_other">
        <label>Specify District</label>
      </input>

      <input ref="/data/participant/city_village">
        <label>City / Town / Village</label>
      </input>

      <!-- 18. Department (referral) -->
      <select1 ref="/data/participant/referral_department" appearance="minimal">
        <label>Department (referral)</label>
        <itemset nodeset="instance('ward_dept_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/referral_department_other">
        <label>Specify Department</label>
      </input>

      <!-- 19. Referred by (doctor name) -->
      <select ref="/data/participant/referred_by">
        <label>Referred by (doctor name)</label>
        <itemset nodeset="instance('doctor_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select>
      <input ref="/data/participant/referred_by_other">
        <label>Specify Doctor Name</label>
      </input>

      <!-- 20. Health complaint -->
      <select ref="/data/participant/referral_complaint">
        <label>Health complaint &amp; reason for referral</label>
        <hint>Select all that apply.</hint>
        <itemset nodeset="instance('complaint_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select>
      <input ref="/data/participant/referral_complaint_other">
        <label>Specify Other Health Complaint</label>
      </input>

      <!-- 21. Notes -->
      <input ref="/data/participant/notes" appearance="multiline">
        <label>Notes (Optional)</label>
      </input>

      <!-- 22. Patient Source & Outpatient Record Uploads -->
      <select1 ref="/data/participant/patient_source" appearance="minimal">
        <label>Patient from</label>
        <itemset nodeset="instance('patient_source_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <select1 ref="/data/participant/has_op_record" appearance="horizontal-compact">
        <label>Do you have an outpatient record?</label>
        <itemset nodeset="instance('yes_no_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <upload ref="/data/participant/op_record_front" mediatype="image/*" orx:max-pixels="1024">
        <label>Outpatient Record - Front side (photo/scan)</label>
        <hint>Upload a clear photo of the front page of the outpatient record. Accepts JPG, JPEG, PNG.</hint>
      </upload>
      <upload ref="/data/participant/op_record_back" mediatype="image/*" orx:max-pixels="1024">
        <label>Outpatient Record - Back side (photo/scan)</label>
        <hint>Upload a clear photo of the back page of the outpatient record. Accepts JPG, JPEG, PNG.</hint>
      </upload>

    </group>
  </h:body>
</h:html>
"""


def generate_edit_form():
    instances = make_instances()

    return f"""<?xml version="1.0"?>
<h:html xmlns="http://www.w3.org/2002/xforms" xmlns:h="http://www.w3.org/1999/xhtml" xmlns:ev="http://www.w3.org/2001/xml-events" xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:jr="http://openrosa.org/javarosa" xmlns:orx="http://openrosa.org/xforms" xmlns:odk="http://www.opendatakit.org/xforms">
  <h:head>
    <h:title>Edit Participant</h:title>
    <model odk:xforms-version="1.0.0">
      <instance>
        <data id="contact:participant:edit" version="2026-11-28 00-00" prefix="J1!contact:participant:edit!" delimiter="#">
          <participant>
            <registration_date/>
            <ward_dept_no/>
            <ward_dept_no_other/>
            <hospital_name/>
            <hospital_name_other/>
            <assessment_conducted_for/>
            <attendant_name/>
            <attendant_relation/>
            <attendant_phone/>
            <other_person_name/>
            <name/>
            <cr_no/>
            <aadhaar_last4/>
            <age/>
            <year_of_birth/>
            <place_of_birth/>
            <mother_name_unknown/>
            <mother_name/>
            <surname/>
            <marital_status/>
            <spouse_name/>
            <patient_unique_id/>
            <patient_unique_id_note/>
            <gender/>
            <education_level/>
            <current_status/>
            <current_status_other/>
            <occupation/>
            <occupation_other/>
            <phone_country_code/>
            <phone_number/>
            <phone/>
            <state/>
            <state_other/>
            <district/>
            <district_other/>
            <city_village/>
            <address/>
            <referral_department/>
            <referral_department_other/>
            <referred_by/>
            <referred_by_other/>
            <referral_complaint/>
            <referral_complaint_other/>
            <notes/>
            <patient_source/>
            <has_op_record/>
            <op_record_front/>
            <op_record_back/>
          </participant>
          <uid_name/>
          <uid_birthplace/>
          <uid_mother/>
          <uid_year/>
          <meta tag="hidden">
            <instanceID/>
          </meta>
        </data>
      </instance>
{instances}
      <bind nodeset="/data/participant/registration_date" type="date" required="true()"/>

      <bind nodeset="/data/participant/ward_dept_no" type="string" required="true()"/>
      <bind nodeset="/data/participant/ward_dept_no_other" type="string" relevant="/data/participant/ward_dept_no = 'other'" required="/data/participant/ward_dept_no = 'other'"/>

      <bind nodeset="/data/participant/hospital_name" type="string" required="true()"/>
      <bind nodeset="/data/participant/hospital_name_other" type="string" relevant="/data/participant/hospital_name = 'other'" required="/data/participant/hospital_name = 'other'"/>

      <bind nodeset="/data/participant/assessment_conducted_for" type="string" required="true()"/>
      <bind nodeset="/data/participant/attendant_name" type="string" relevant="/data/participant/assessment_conducted_for = 'attendant'" required="/data/participant/assessment_conducted_for = 'attendant'"/>
      <bind nodeset="/data/participant/attendant_relation" type="string" relevant="/data/participant/assessment_conducted_for = 'attendant'" required="/data/participant/assessment_conducted_for = 'attendant'"/>
      <bind nodeset="/data/participant/attendant_phone" type="string" relevant="/data/participant/assessment_conducted_for = 'attendant'" required="/data/participant/assessment_conducted_for = 'attendant'" constraint="regex(., '^[0-9]{{10}}$')" jr:constraintMsg="Enter a valid 10-digit mobile number."/>
      <bind nodeset="/data/participant/other_person_name" type="string" relevant="/data/participant/assessment_conducted_for = 'other'" required="/data/participant/assessment_conducted_for = 'other'"/>

      <bind nodeset="/data/participant/name" type="string" required="true()"/>
      <bind nodeset="/data/participant/cr_no" type="string" required="/data/participant/assessment_conducted_for = 'patient'"/>

      <bind nodeset="/data/participant/aadhaar_last4" type="string" required="true()" constraint="regex(., '^[0-9]{{4}}$')" jr:constraintMsg="Aadhaar must be exactly the last 4 digits."/>
      <bind nodeset="/data/participant/age" type="int" required="true()" constraint=". &gt;= 0 and . &lt;= 130" jr:constraintMsg="Age must be between 0 and 130."/>
      <bind nodeset="/data/participant/year_of_birth" type="int" required="false()" constraint=". &gt;= 1890 and . &lt;= number(format-date(today(), '%Y'))" jr:constraintMsg="Enter a valid 4-digit year."/>
      <bind nodeset="/data/participant/place_of_birth" type="string" required="true()"/>
      <bind nodeset="/data/participant/mother_name_unknown" type="string" required="false()"/>
      <bind nodeset="/data/participant/mother_name" type="string" relevant="not(selected(/data/participant/mother_name_unknown, 'unable_to_recall'))" required="false()"/>
      <bind nodeset="/data/participant/surname" type="string" required="true()"/>
      <bind nodeset="/data/participant/marital_status" type="string" required="true()"/>
      <bind nodeset="/data/participant/spouse_name" type="string" relevant="/data/participant/marital_status != '' and /data/participant/marital_status != 'never_married'" required="/data/participant/marital_status != '' and /data/participant/marital_status != 'never_married'"/>

      <!-- Unique ID calculation -->
      <bind nodeset="/data/uid_name" type="string" calculate="substr(concat(translate(translate(../participant/name, translate(../participant/name, 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', ''), ''), 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'XXX'), 0, 3)"/>
      <bind nodeset="/data/uid_birthplace" type="string" calculate="substr(concat(translate(translate( /data/participant/place_of_birth , translate( /data/participant/place_of_birth , 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', ''), ''), 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'XXX'), 0, 3)"/>
      <bind nodeset="/data/uid_mother" type="string" calculate="substr(concat(translate(translate( /data/participant/mother_name , translate( /data/participant/mother_name , 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ', ''), ''), 'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'), 'XXX'), 0, 3)"/>
      <bind nodeset="/data/uid_year" type="string" calculate="if(string( /data/participant/year_of_birth ) != '', string( /data/participant/year_of_birth ), string(number(format-date(today(), '%Y')) - number( /data/participant/age )))"/>
      <bind nodeset="/data/participant/patient_unique_id" type="string" calculate="if(. = '', concat('SAT-', substring(translate(uuid(), '-', ''), 1, 10)), .)"/>
      <bind nodeset="/data/participant/patient_unique_id_note" readonly="true()" type="string" relevant="false()"/>

      <bind nodeset="/data/participant/gender" type="string" required="true()"/>
      <bind nodeset="/data/participant/education_level" type="string" required="true()"/>
      <bind nodeset="/data/participant/current_status" type="string" required="true()"/>
      <bind nodeset="/data/participant/current_status_other" type="string" relevant="/data/participant/current_status = 'other'" required="/data/participant/current_status = 'other'"/>
      <bind nodeset="/data/participant/occupation" type="string" relevant="/data/participant/current_status = 'working'" required="/data/participant/current_status = 'working'"/>
      <bind nodeset="/data/participant/occupation_other" type="string" relevant="/data/participant/current_status = 'working' and /data/participant/occupation = 'other'" required="/data/participant/current_status = 'working' and /data/participant/occupation = 'other'"/>

      <bind nodeset="/data/participant/phone_country_code" type="string" required="true()"/>
      <bind nodeset="/data/participant/phone_number" type="string" required="true()" constraint="regex(., '^[0-9]{{10}}$')" jr:constraintMsg="Enter a valid 10-digit mobile number."/>
      <bind nodeset="/data/participant/phone" type="string" calculate="concat( /data/participant/phone_country_code , ' ', /data/participant/phone_number )"/>

      <bind nodeset="/data/participant/state" type="string" required="true()"/>
      <bind nodeset="/data/participant/state_other" type="string" relevant="/data/participant/state = 'other'" required="/data/participant/state = 'other'"/>
      <bind nodeset="/data/participant/district" type="string" required="true()"/>
      <bind nodeset="/data/participant/district_other" type="string" relevant="/data/participant/district = 'other' or /data/participant/district = 'other_tg' or /data/participant/district = 'other_ap'" required="/data/participant/district = 'other' or /data/participant/district = 'other_tg' or /data/participant/district = 'other_ap'"/>
      <bind nodeset="/data/participant/city_village" type="string" required="true()"/>
      <bind nodeset="/data/participant/address" type="string" calculate="concat( /data/participant/city_village , ', ', if( /data/participant/district = 'other' or /data/participant/district = 'other_tg' or /data/participant/district = 'other_ap', /data/participant/district_other , /data/participant/district ), ', ', if( /data/participant/state = 'other', /data/participant/state_other , /data/participant/state ))"/>

      <bind nodeset="/data/participant/referral_department" type="string" required="true()"/>
      <bind nodeset="/data/participant/referral_department_other" type="string" relevant="/data/participant/referral_department = 'other'" required="/data/participant/referral_department = 'other'"/>

      <bind nodeset="/data/participant/referred_by" type="string" required="true()"/>
      <bind nodeset="/data/participant/referred_by_other" type="string" relevant="selected(/data/participant/referred_by, 'other')" required="selected(/data/participant/referred_by, 'other')"/>

      <bind nodeset="/data/participant/referral_complaint" type="string" required="true()"/>
      <bind nodeset="/data/participant/referral_complaint_other" type="string" relevant="selected(/data/participant/referral_complaint, 'other')" required="selected(/data/participant/referral_complaint, 'other')"/>

      <bind nodeset="/data/participant/notes" type="string"/>
      <bind nodeset="/data/participant/op_record_front" type="binary" required="false()"/>
      <bind nodeset="/data/participant/op_record_back" type="binary" required="false()"/>

      <bind nodeset="/data/meta/instanceID" type="string" readonly="true()" jr:preload="uid"/>
    </model>
  </h:head>
  <h:body>
    <group appearance="field-list" ref="/data/participant">
      <label>Edit Participant</label>

      <!-- 1. Date -->
      <input ref="/data/participant/registration_date">
        <label>Date</label>
      </input>

      <!-- 2. Ward / Dept No -->
      <select1 ref="/data/participant/ward_dept_no" appearance="minimal">
        <label>Ward / Dept No</label>
        <itemset nodeset="instance('ward_dept_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/ward_dept_no_other">
        <label>Specify Ward / Department No</label>
      </input>

      <!-- 3. Hospital Name -->
      <select1 ref="/data/participant/hospital_name">
        <label>Hospital Name</label>
        <itemset nodeset="instance('hospital_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/hospital_name_other">
        <label>Specify Hospital Name</label>
      </input>

      <!-- 4. Assessment conducted for -->
      <select1 ref="/data/participant/assessment_conducted_for" appearance="minimal">
        <label>Assessment conducted for</label>
        <itemset nodeset="instance('assessment_for_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <!-- 5. Conditional: Attendant / Other -->
      <input ref="/data/participant/attendant_name">
        <label>Attendant Name</label>
      </input>
      <select1 ref="/data/participant/attendant_relation">
        <label>Attendant Relation to Patient</label>
        <itemset nodeset="instance('relation_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/attendant_phone">
        <label>Attendant Phone Number (10 digits)</label>
      </input>

      <input ref="/data/participant/other_person_name">
        <label>Specified Person Name</label>
      </input>

      <!-- Patient Name -->
      <input ref="/data/participant/name">
        <label>Patient Name</label>
      </input>

      <!-- 6. CR No -->
      <input ref="/data/participant/cr_no">
        <label>CR (Case Record) No.</label>
        <hint>Check for an existing participant with this CR No. before creating a new one to avoid duplicates. Mandatory if assessment is for patient.</hint>
      </input>

      <!-- 7. Aadhaar -->
      <input ref="/data/participant/aadhaar_last4">
        <label>Aadhaar (last 4 digits)</label>
        <hint>Enter exactly the last 4 digits of Aadhaar number.</hint>
      </input>

      <!-- 8. Age -->
      <input ref="/data/participant/age">
        <label>Age (in completed years)</label>
      </input>

      <!-- 9. Year of birth -->
      <input ref="/data/participant/year_of_birth">
        <label>Year of birth (Optional)</label>
        <hint>Four digits, e.g. 1956. If not known, leave blank.</hint>
      </input>

      <!-- 10. Place of birth -->
      <input ref="/data/participant/place_of_birth">
        <label>Place of birth (village / town)</label>
      </input>

      <!-- 11. Mother's / Father's name -->
      <select ref="/data/participant/mother_name_unknown">
        <label>Mother's / Father's name</label>
        <itemset nodeset="instance('yes_no_recall')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select>
      <input ref="/data/participant/mother_name">
        <label>Enter Mother's / Father's name</label>
      </input>

      <!-- Surname (conditional label by gender) -->
      <input ref="/data/participant/surname">
        <label>Surname<output value="if(/data/participant/gender = 'female', ' before marriage', '')"/></label>
      </input>

      <!-- Marital Status -->
      <select1 ref="/data/participant/marital_status" appearance="minimal">
        <label>What is your current marital status?</label>
        <itemset nodeset="instance('marital_status_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <!-- Spouse Name (hidden if never_married) -->
      <input ref="/data/participant/spouse_name">
        <label>Spouse Name</label>
      </input>

      <!-- Unique ID Note -->
      <input ref="/data/participant/patient_unique_id_note">
        <label> Patient Unique ID: <output value=" /data/participant/patient_unique_id "/></label>
      </input>

      <!-- 12. Sex -->
      <select1 ref="/data/participant/gender">
        <label>Sex</label>
        <itemset nodeset="instance('gender_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <!-- 13. Education -->
      <select1 ref="/data/participant/education_level" appearance="minimal">
        <label>Education (Highest level completed)</label>
        <itemset nodeset="instance('education_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>

      <!-- 14. Current Status -->
      <select1 ref="/data/participant/current_status" appearance="minimal">
        <label>Current Status</label>
        <itemset nodeset="instance('current_status_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/current_status_other">
        <label>Specify Current Status</label>
      </input>

      <!-- 15. Occupation -->
      <select1 ref="/data/participant/occupation" appearance="minimal">
        <label>Occupation</label>
        <itemset nodeset="instance('occupation_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/occupation_other">
        <label>Specify Occupation</label>
      </input>

      <!-- 16. Phone Number -->
      <group appearance="field-list" ref="/data/participant/phone_row">
        <select1 ref="/data/participant/phone_country_code" appearance="minimal w2">
          <label>Country Code</label>
          <itemset nodeset="instance('country_code_list')/root/item">
            <value ref="name"/>
            <label ref="label"/>
          </itemset>
        </select1>
        <input ref="/data/participant/phone_number" appearance="w4">
          <label>10-digit Mobile Number</label>
          <hint>Enter 10-digit mobile number without country code or spaces.</hint>
        </input>
      </group>

      <!-- 17. Address -->
      <select1 ref="/data/participant/state" appearance="minimal">
        <label>State</label>
        <itemset nodeset="instance('state_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/state_other">
        <label>Specify State</label>
      </input>

      <select1 ref="/data/participant/district" appearance="minimal">
        <label>District</label>
        <itemset nodeset="instance('district_list')/root/item[state=/data/participant/state or (state='other' and /data/participant/state='other')]">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/district_other">
        <label>Specify District</label>
      </input>

      <input ref="/data/participant/city_village">
        <label>City / Town / Village</label>
      </input>

      <!-- 18. Department (referral) -->
      <select1 ref="/data/participant/referral_department" appearance="minimal">
        <label>Department (referral)</label>
        <itemset nodeset="instance('ward_dept_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select1>
      <input ref="/data/participant/referral_department_other">
        <label>Specify Department</label>
      </input>

      <!-- 19. Referred by (doctor name) -->
      <select ref="/data/participant/referred_by">
        <label>Referred by (doctor name)</label>
        <itemset nodeset="instance('doctor_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select>
      <input ref="/data/participant/referred_by_other">
        <label>Specify Doctor Name</label>
      </input>

      <!-- 20. Health complaint -->
      <select ref="/data/participant/referral_complaint">
        <label>Health complaint &amp; reason for referral</label>
        <hint>Select all that apply.</hint>
        <itemset nodeset="instance('complaint_list')/root/item">
          <value ref="name"/>
          <label ref="label"/>
        </itemset>
      </select>
      <input ref="/data/participant/referral_complaint_other">
        <label>Specify Other Health Complaint</label>
      </input>

      <!-- 21. Notes -->
      <input ref="/data/participant/notes" appearance="multiline">
        <label>Notes (Optional)</label>
      </input>

      <!-- 22. Outpatient Record Uploads (optional in edit mode so photo isn't lost if not re-selected) -->
      <upload ref="/data/participant/op_record_front" mediatype="image/*">
        <label>Outpatient Record - Front side (photo/scan)</label>
        <hint>Upload a clear photo of the front page of the outpatient record. Accepts JPG, JPEG, PNG.</hint>
      </upload>
      <upload ref="/data/participant/op_record_back" mediatype="image/*" orx:max-pixels="1024">
        <label>Outpatient Record - Back side (photo/scan)</label>
        <hint>Upload a clear photo of the back page of the outpatient record. Accepts JPG, JPEG, PNG.</hint>
      </upload>

    </group>
  </h:body>
</h:html>
"""


def main():
    create_xml = generate_create_form()
    create_path = os.path.join(CONTACT_DIR, 'participant-create.xml')
    with open(create_path, 'w', encoding='utf-8') as f:
        f.write(create_xml)
    print(f'Wrote {create_path} ({len(create_xml)} bytes)')

    # Verify XML well-formedness
    ET.fromstring(create_xml)
    print('  participant-create.xml XML is well-formed!')

    edit_xml = generate_edit_form()
    edit_path = os.path.join(CONTACT_DIR, 'participant-edit.xml')
    with open(edit_path, 'w', encoding='utf-8') as f:
        f.write(edit_xml)
    print(f'Wrote {edit_path} ({len(edit_xml)} bytes)')

    # Verify XML well-formedness
    ET.fromstring(edit_xml)
    print('  participant-edit.xml XML is well-formed!')


if __name__ == '__main__':
    main()
