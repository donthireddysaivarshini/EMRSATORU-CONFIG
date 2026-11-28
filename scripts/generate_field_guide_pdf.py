import os
import sys
import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#666666"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(40, A4[1] - 30, "Satoru EMR — Forms & Clinical Scales Comprehensive Field Guide")
            self.setStrokeColor(colors.HexColor("#dddddd"))
            self.setLineWidth(0.5)
            self.line(40, A4[1] - 34, A4[0] - 40, A4[1] - 34)

        # Footer
        footer_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(A4[0] - 40, 25, footer_text)
        self.drawString(40, 25, "Confidential — Satoru EMR Clinical Protocol & Verification Document")
        self.setStrokeColor(colors.HexColor("#dddddd"))
        self.setLineWidth(0.5)
        self.line(40, 35, A4[0] - 40, 35)
        self.restoreState()


def get_form_fields(path, label_col=None):
    wb = openpyxl.load_workbook(path)
    ws = wb['survey']
    headers = [cell.value for cell in next(ws.rows)]
    type_idx = headers.index('type')
    name_idx = headers.index('name')
    
    if label_col and label_col in headers:
        label_idx = headers.index(label_col)
    elif 'label::en' in headers:
        label_idx = headers.index('label::en')
    elif 'label' in headers:
        label_idx = headers.index('label')
    else:
        label_idx = -1

    req_idx = headers.index('required') if 'required' in headers else -1
    rel_idx = headers.index('relevant') if 'relevant' in headers else -1

    fields = []
    current_group = 'General'
    
    # Internal skip keys
    SKIP_NAMES = {
        'source', 'source_id', 'contact_id', 'facility_id', 'parent', 'type',
        'inputs', 'patient_id', 'patient_name', 'patient_age', 'patient_gender',
        'patient_phone', 'patient_education', 'patient_cr', 'screened_by',
        'screened_by_name', 'meta', 'instanceID', 'user', 'contact'
    }

    for row in list(ws.rows)[1:]:
        vals = [c.value for c in row]
        ftype = str(vals[type_idx] or '').strip()
        fname = str(vals[name_idx] or '').strip()
        flabel = str(vals[label_idx] or '').strip() if label_idx != -1 else ''
        freq = vals[req_idx] if req_idx != -1 and req_idx < len(vals) else None
        frel = vals[rel_idx] if rel_idx != -1 and rel_idx < len(vals) else None
        
        if ftype.startswith('begin group'):
            current_group = flabel or fname
            continue
        elif ftype.startswith('end group'):
            continue
        if not ftype or ftype in ('calculate', 'start', 'end', 'today', 'deviceid'):
            continue
        if fname in SKIP_NAMES or flabel == 'NO_LABEL':
            continue
        if flabel.startswith('jr:itext') or not flabel or flabel == 'None':
            flabel = fname.replace('_', ' ').title()
            
        req_str = 'MANDATORY' if freq in ('yes', 'true', 'true()', True) else (f'CONDITIONAL' if freq else 'OPTIONAL')
        fields.append({
            'group': current_group,
            'name': fname,
            'label': flabel,
            'type': ftype,
            'required': req_str,
            'relevant': frel
        })
    return fields


def build_pdf(filename="Satoru_EMR_Forms_and_Scales_Field_Guide.pdf"):
    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#1a365d'),
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#4a5568'),
        spaceAfter=15
    )

    form_title_style = ParagraphStyle(
        'FormTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=colors.HexColor('#2b6cb0'),
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )

    section_header_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#2d3748'),
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )

    cell_style = ParagraphStyle(
        'CellText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1a202c')
    )

    cell_bold = ParagraphStyle(
        'CellBold',
        parent=cell_style,
        fontName='Helvetica-Bold'
    )

    cell_mandatory = ParagraphStyle(
        'CellMandatory',
        parent=cell_style,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#c53030')
    )

    cell_optional = ParagraphStyle(
        'CellOptional',
        parent=cell_style,
        fontName='Helvetica',
        textColor=colors.HexColor('#4a5568')
    )

    cell_conditional = ParagraphStyle(
        'CellConditional',
        parent=cell_style,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#dd6b20')
    )

    story = []

    # Title Block
    story.append(Paragraph("Satoru EMR — Forms & Clinical Scales Field Guide", title_style))
    story.append(Paragraph(
        "Complete chronological question-by-question guide for <b>Patient Registration</b>, "
        "<b>Patient Assessment Visit</b>, and all <b>Clinical Assessment Scales</b>. "
        "Explicitly indicates what is asked <b>before</b> and <b>after</b> clinical testing, "
        "and whether each field is <b>Mandatory</b>, <b>Optional</b>, or <b>Conditional</b>.",
        subtitle_style
    ))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2b6cb0'), spaceAfter=15))

    # Definition of forms and scales
    forms_config = [
        {
            'category': 'Core Workflow Forms',
            'title': '1. Patient Registration Form (participant-create)',
            'desc': 'Completed once when registering a new participant at camp / clinic.',
            'path': 'forms/contact/participant-create.xlsx',
            'is_scale': False
        },
        {
            'category': 'Core Workflow Forms',
            'title': '2. Patient Assessment Visit Form (assessment_visit)',
            'desc': 'Master encounter visit document capturing consent, clinical impression, follow-up, and assessment sheets.',
            'path': 'forms/app/assessment_visit.xlsx',
            'is_scale': False
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '3. MoCA (Integrated) Scale Form',
            'desc': 'Montreal Cognitive Assessment (Telugu v7.1 / MoCA-Basic / English).',
            'path': 'forms/app/moca.xlsx',
            'is_scale': True,
            'test_summary': 'Actual MoCA Test Items (30 points): Visuospatial/Executive (Trails, Cube, Clock), Naming (Lion, Rhino, Camel), Memory 1st & 2nd Trials, Attention (Digits Fwd/Bwd, Vigilance, Serial 7s), Language (Repetition, Fluency), Abstraction, Delayed Recall, Orientation (Date, Month, Year, Day, Place, City).'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '4. CoG-5 — Memory Screening Battery',
            'desc': 'Rapid community cognitive screening instrument.',
            'path': 'forms/app/cog5.xlsx',
            'is_scale': True,
            'test_summary': 'Actual CoG-5 Test Items: Picture Memory Identification Test (PMIS) - 5 Target Pictures, Picture-Based Screening Test (PBST) - Clock, Animal Naming, Motor/Gait Screen, Delayed Picture Recall.'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '5. DDST-II (Denver Developmental Screening Test II)',
            'desc': 'Comprehensive developmental assessment across 4 functional domains.',
            'path': 'forms/app/ddst.xlsx',
            'is_scale': True,
            'test_summary': 'Actual DDST-II Test Items (125 items arranged by age bands): Personal-Social, Fine Motor-Adaptive, Language, and Gross Motor tasks. Each evaluated as Pass (P), Fail (F), No Opportunity (NO), or Refusal (R).'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '6. DST (Developmental Screening Test - Bharath Raj)',
            'desc': 'Semi-structured developmental test for children 0 to 15 years.',
            'path': 'forms/app/dst.xlsx',
            'is_scale': True,
            'test_summary': 'Actual DST Test Items (88 items across 15 age levels): Motor, Language, Cognitive and Social items administered up to ceiling level. Each scored Pass (P) or Fail (F).'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '7. VSMS (Vineland Social Maturity Scale)',
            'desc': 'Standard Indian adaptation for social age and social quotient evaluation.',
            'path': 'forms/app/vineland.xlsx',
            'is_scale': True,
            'test_summary': 'Actual VSMS Test Items (89 items across age levels 0-I through XV+): Self-Help General, Self-Help Eating, Self-Help Dressing, Self-Direction, Occupation, Communication, Locomotion, and Socialization.'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '8. MSE (Mental State Examination)',
            'desc': 'Systematic clinical evaluation of psychiatric and behavioral status.',
            'path': 'forms/app/mse.xlsx',
            'is_scale': True,
            'test_summary': 'Actual MSE Clinical Evaluation Items: General Appearance & Behavior, Psychomotor Activity, Speech, Mood & Affect, Thought Process & Content, Perception, Cognition & Sensorium, and Insight & Judgment.'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '9. PHQ-9 (Patient Health Questionnaire - 9)',
            'desc': 'Standard diagnostic screening tool for depression severity.',
            'path': 'forms/app/phq9.xlsx',
            'is_scale': True,
            'test_summary': 'Actual PHQ-9 Test Items (9 DSM criteria questions scored 0-3): Anhedonia, Depressed Mood, Sleep Disturbance, Fatigue/Energy Loss, Appetite Changes, Guilt/Worthlessness, Concentration Problems, Psychomotor Agitation/Retardation, Suicidal Ideation.'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '10. AD8 Dementia Screening Interview',
            'desc': 'Informant-based 8-question brief dementia assessment.',
            'path': 'forms/app/ad8.xlsx',
            'is_scale': True,
            'test_summary': 'Actual AD8 Test Items (8 informant questions): Judgment problems, Reduced interest in hobbies, Repeating questions/stories, Trouble learning new gadgets, Forgetting month/year, Difficulty managing finances, Forgetting appointments, Daily thinking/memory problems.'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '11. EASI (Everyday Abilities Scale for India)',
            'desc': 'Culturally appropriate activities of daily living (ADL) scale.',
            'path': 'forms/app/easi.xlsx',
            'is_scale': True,
            'test_summary': 'Actual EASI Test Items (12 ADL/IADL questions): Self-care, Managing money, Domestic chores, Navigating neighborhood, Medication management, Understanding news/conversations, and Instrumental activities.'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '12. GDS-15 (Geriatric Depression Scale)',
            'desc': 'Short-form screening for depression in older adults.',
            'path': 'forms/app/gds15.xlsx',
            'is_scale': True,
            'test_summary': 'Actual GDS-15 Test Items (15 Yes/No questions): Life satisfaction, Dropped activities, Emptiness, Boredom, Good spirits, Fear of something bad, Happiness, Helplessness, Staying home, Memory problems, Wonderful to be alive, Worthlessness, Energy, Hopelessness.'
        },
        {
            'category': 'Cognitive & Developmental Clinical Scales',
            'title': '13. Stage 2 Clinical Assessment',
            'desc': 'Comprehensive multi-domain clinical evaluation form.',
            'path': 'forms/app/stage2_assessment.xlsx',
            'is_scale': True,
            'test_summary': 'Actual Stage-2 Evaluation Items: Detailed Clinical History, Neurological Examination, Sensory Evaluation, Physical Performance/Frailty, Multi-scale battery scoring, and Safeguarding screen.'
        }
    ]

    for form_info in forms_config:
        story.append(Paragraph(form_info['title'], form_title_style))
        story.append(Paragraph(f"<i>{form_info['desc']}</i>", subtitle_style))
        
        fields = get_form_fields(form_info['path'])
        
        if not form_info['is_scale']:
            # Non-scale forms: Render full table
            table_data = [[
                Paragraph("<b>#</b>", cell_bold),
                Paragraph("<b>Section / Group</b>", cell_bold),
                Paragraph("<b>Question Label</b>", cell_bold),
                Paragraph("<b>Field Name</b>", cell_bold),
                Paragraph("<b>Requirement Status</b>", cell_bold)
            ]]
            
            for idx, f in enumerate(fields, 1):
                req_p = Paragraph(f['required'], 
                                  cell_mandatory if f['required'] == 'MANDATORY' 
                                  else (cell_conditional if f['required'] == 'CONDITIONAL' else cell_optional))
                table_data.append([
                    Paragraph(str(idx), cell_style),
                    Paragraph(f['group'], cell_style),
                    Paragraph(f['label'], cell_style),
                    Paragraph(f['name'], cell_style),
                    req_p
                ])
                
            t = Table(table_data, colWidths=[24, 110, 205, 95, 80])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#edf2f7')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1a202c')),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e0')),
            ]))
            story.append(t)
            story.append(Spacer(1, 15))
            
        else:
            # Scale form: Separate Before vs After
            # Identify pre-assessment fields vs post-assessment fields
            # Pre-assessment typically includes: consent, informant, child, meta, sensory, admin/start_time, education
            # Post-assessment typically includes: end_time, result/score note, clinical impression, upload scale sheets, office use, disposition, follow-up
            pre_fields = []
            post_fields = []
            
            # Words indicating post-assessment sections
            post_keywords = [
                'end_time', 'assessment_end_time', 'supporting_docs', 'upload_scale', 
                'upload scale sheets', 'clinical impression', 'disposition', 'office',
                'qc_', 'assessor_notes', 'notes', 'impression', 'conclusion', 'dropout'
            ]
            
            # Words indicating test items
            test_keywords = [
                'trail', 'cube', 'clock', 'naming', 'mem_', 'digit', 'letter', 'serial',
                'sentence', 'fluency', 'abstraction', 'delayed', 'orientation', 'pmis',
                'pbst', 'mcr', 'item_', 'personal_social', 'fine_motor', 'language',
                'gross_motor', 'speech', 'mood', 'thought', 'perception', 'phq', 'ad8',
                'easi', 'gds'
            ]

            # In scale forms, let's categorize
            for f in fields:
                name_l = f['name'].lower()
                group_l = f['group'].lower()
                
                is_post = any(pk in name_l or pk in group_l for pk in post_keywords)
                is_test = any(tk in name_l or tk in group_l for tk in test_keywords)
                
                if is_post:
                    post_fields.append(f)
                elif not is_test:
                    pre_fields.append(f)

            # 1. Questions BEFORE actual assessment
            story.append(Paragraph("<b>A. Questions Asked BEFORE Actual Testing Starts</b>", section_header_style))
            
            pre_data = [[
                Paragraph("<b>#</b>", cell_bold),
                Paragraph("<b>Section / Group</b>", cell_bold),
                Paragraph("<b>Question Label</b>", cell_bold),
                Paragraph("<b>Field Name</b>", cell_bold),
                Paragraph("<b>Requirement Status</b>", cell_bold)
            ]]
            for idx, f in enumerate(pre_fields, 1):
                req_p = Paragraph(f['required'], 
                                  cell_mandatory if f['required'] == 'MANDATORY' 
                                  else (cell_conditional if f['required'] == 'CONDITIONAL' else cell_optional))
                pre_data.append([
                    Paragraph(str(idx), cell_style),
                    Paragraph(f['group'], cell_style),
                    Paragraph(f['label'], cell_style),
                    Paragraph(f['name'], cell_style),
                    req_p
                ])
            t_pre = Table(pre_data, colWidths=[24, 110, 205, 95, 80])
            t_pre.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e6fffa')),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e0')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
                ('TOPPADDING', (0, 0), (-1, -1), 3.5),
            ]))
            story.append(t_pre)
            story.append(Spacer(1, 8))

            # 2. Core Assessment Items summary box
            story.append(Paragraph("<b>B. Actual Assessment Test Items (Administered / Scored)</b>", section_header_style))
            test_box = Table([[
                Paragraph(f"<b>Test Battery Items:</b> {form_info.get('test_summary', 'Administered clinical testing items.')}", cell_style)
            ]], colWidths=[514])
            test_box.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fffaf0')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#ecc94b')),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(test_box)
            story.append(Spacer(1, 8))

            # 3. Questions AFTER actual assessment
            story.append(Paragraph("<b>C. Questions Asked AFTER Actual Testing Finishes</b>", section_header_style))
            post_data = [[
                Paragraph("<b>#</b>", cell_bold),
                Paragraph("<b>Section / Group</b>", cell_bold),
                Paragraph("<b>Question Label</b>", cell_bold),
                Paragraph("<b>Field Name</b>", cell_bold),
                Paragraph("<b>Requirement Status</b>", cell_bold)
            ]]
            for idx, f in enumerate(post_fields, 1):
                req_p = Paragraph(f['required'], 
                                  cell_mandatory if f['required'] == 'MANDATORY' 
                                  else (cell_conditional if f['required'] == 'CONDITIONAL' else cell_optional))
                post_data.append([
                    Paragraph(str(idx), cell_style),
                    Paragraph(f['group'], cell_style),
                    Paragraph(f['label'], cell_style),
                    Paragraph(f['name'], cell_style),
                    req_p
                ])
            t_post = Table(post_data, colWidths=[24, 110, 205, 95, 80])
            t_post.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ebf8ff')),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e0')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
                ('TOPPADDING', (0, 0), (-1, -1), 3.5),
            ]))
            story.append(t_post)
            story.append(Spacer(1, 15))

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated {filename}")

if __name__ == '__main__':
    build_pdf()
