import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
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
        self.setFillColor(colors.HexColor("#555555"))
        if self._pageNumber > 1:
            self.drawString(40, A4[1] - 28, "Satoru EMR — Forms & Pre/Post Scale Questions Mandatory Status Guide")
            self.setStrokeColor(colors.HexColor("#cccccc"))
            self.setLineWidth(0.5)
            self.line(40, A4[1] - 32, A4[0] - 40, A4[1] - 32)
        footer_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(A4[0] - 40, 22, footer_text)
        self.drawString(40, 22, "Satoru EMR • Field Protocol Reference Document")
        self.setStrokeColor(colors.HexColor("#cccccc"))
        self.setLineWidth(0.5)
        self.line(40, 30, A4[0] - 40, 30)
        self.restoreState()

def build_pdf():
    pdf_path = "C:/Projects/Satoru-Ayan-Test/Satoru_EMR_Mandatory_Questions_Guide.pdf"
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=38,
        bottomMargin=38
    )

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#1a365d'),
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#4a5568'),
        spaceAfter=10
    )

    section_title = ParagraphStyle(
        'SecTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor('#2b6cb0'),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )

    sub_section_title = ParagraphStyle(
        'SubSecTitle',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#2d3748'),
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True
    )

    cell_style = ParagraphStyle(
        'CellText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10.5,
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
        textColor=colors.HexColor('#718096')
    )

    cell_cond = ParagraphStyle(
        'CellCond',
        parent=cell_style,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#dd6b20')
    )

    story = []

    # Title
    story.append(Paragraph("Satoru EMR — Forms & Scales Question Checklist", title_style))
    story.append(Paragraph(
        "Complete field checklist showing exact questions in order for <b>Patient Registration</b>, "
        "<b>Assessment Visit</b>, and <b>each Clinical Scale (Before & After testing ONLY — test items excluded)</b> "
        "with their <b>Mandatory</b> / <b>Optional</b> status.",
        subtitle_style
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#2b6cb0'), spaceAfter=8))

    def make_table(headers, rows, col_widths, is_header_bg=None):
        table_data = [[Paragraph(f"<b>{h}</b>", cell_bold) for h in headers]]
        for r in rows:
            req = r[-1]
            if req == 'MANDATORY':
                req_p = Paragraph(req, cell_mandatory)
            elif 'CONDITIONAL' in req:
                req_p = Paragraph(req, cell_cond)
            else:
                req_p = Paragraph(req, cell_optional)
            
            row_cells = [Paragraph(str(r[0]), cell_style)]
            for val in r[1:-1]:
                row_cells.append(Paragraph(str(val), cell_style))
            row_cells.append(req_p)
            table_data.append(row_cells)

        t = Table(table_data, colWidths=col_widths)
        bg_color = is_header_bg or colors.HexColor('#edf2f7')
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), bg_color),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e0')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
            ('TOPPADDING', (0, 0), (-1, -1), 2.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ]))
        return t

    # 1. Patient Registration
    story.append(Paragraph("1. Patient Registration Form", section_title))
    reg_rows = [
        [1, "Date", "yyyy-mm-dd (Defaults to registration date)", "MANDATORY"],
        [2, "Ward / Dept No", "Hospital ward or department number", "MANDATORY"],
        [3, "Hospital Name", "Hospital or clinic name", "MANDATORY"],
        [4, "Patient Name", "Participant full name", "MANDATORY"],
        [5, "CR (Case Record) No.", "Hospital CR number (unique)", "MANDATORY"],
        [6, "Aadhaar (last 4 digits)", "Exactly 4 digits", "MANDATORY"],
        [7, "Age", "Age in years", "MANDATORY"],
        [8, "Year of birth", "4 digits (e.g. 1956) matching age", "MANDATORY"],
        [9, "Place of birth (village / town)", "Village / town of birth", "MANDATORY"],
        [10, "Mother's name", "Mother's name (for unique ID matching)", "MANDATORY"],
        [11, "Sex", "Male / Female", "MANDATORY"],
        [12, "Education", "Education level", "OPTIONAL"],
        [13, "Occupation", "Current / previous occupation", "OPTIONAL"],
        [14, "Phone (patient / caregiver / attendant)", "Mobile number", "OPTIONAL"],
        [15, "Address / Locality", "City / Town / Village / District", "OPTIONAL"],
        [16, "Department (referral)", "Referral department", "OPTIONAL"],
        [17, "Referred by (doctor name)", "Doctor / Specialist name", "OPTIONAL"],
        [18, "Health complaint & reason for referral", "Clinical reason for screening", "OPTIONAL"],
        [19, "Notes", "Additional notes", "OPTIONAL"],
    ]
    story.append(make_table(["#", "Question Label", "Description / Details", "Status"], reg_rows, [22, 185, 230, 85]))
    story.append(Spacer(1, 10))

    # 2. Patient Assessment Visit Form
    story.append(Paragraph("2. Patient Assessment Visit Form (Master Visit Form)", section_title))
    visit_rows = [
        [1, "Patient Name", "Patient Name confirmation", "MANDATORY"],
        [2, "CR (Case Record) No.", "CR No confirmation", "MANDATORY"],
        [3, "Type of consent obtained", "Written / Verbal", "MANDATORY"],
        [4, "Consent given for screening", "Yes / No", "MANDATORY"],
        [5, "Consent form / document (upload)", "Image or PDF of physical consent form", "OPTIONAL"],
        [6, "Respondent name & relation", "Informant details", "OPTIONAL"],
        [7, "Informant phone number", "Informant contact phone", "OPTIONAL"],
        [8, "Date & time of assessment", "Assessment date and time", "MANDATORY"],
        [9, "Administered by (staff name/s)", "Clinician / staff name administering", "MANDATORY"],
        [10, "Uploaded by", "Staff member uploading data", "OPTIONAL"],
        [11, "Assessment scale used", "Name of scale administered", "MANDATORY"],
        [12, "Score / result", "Score obtained on scale", "OPTIONAL"],
        [13, "Interpretation", "Clinical interpretation of score", "OPTIONAL"],
        [14, "Provisional diagnosis / Clinical impression", "Clinical findings post-assessment", "MANDATORY"],
        [15, "Follow-up / next visit date", "yyyy-mm-dd", "OPTIONAL"],
        [16, "Notes", "Clinical encounter notes", "OPTIONAL"],
        [17, "Notes upload", "Image or PDF notes upload", "OPTIONAL"],
        [18, "Assessed by (staff - name & signature)", "Signature / staff name", "MANDATORY"],
        [19, "Reviewed by (staff - name & signature)", "Senior reviewer signature / name", "OPTIONAL"],
        [20, "Entered in Kobo / CHT", "Yes / No confirmation", "MANDATORY"],
        [21, "Quality control - checked by (name)", "QC supervisor name", "OPTIONAL"],
        [22, "Participant kobo / Record ID", "Office record tracking ID", "OPTIONAL"],
        [23, "Quality control checking date", "yyyy-mm-dd", "OPTIONAL"],
        [24, "How would you like to upload assessment sheet?", "PDF document OR Photos (Front & Back)", "MANDATORY"],
        [25, "Upload assessment sheet (PDF)", "Required if PDF selected above", "CONDITIONAL (if PDF)"],
        [26, "Assessment sheet — Front side (Photo)", "Required if Photos selected above", "CONDITIONAL (if Photo)"],
        [27, "Assessment sheet — Back side (Photo)", "Required if Photos selected above", "CONDITIONAL (if Photo)"],
        [28, "Upload completed scale / assessment sheet (image)", "Supporting document image", "OPTIONAL"],
        [29, "Upload completed scale / assessment sheet (PDF)", "Supporting document PDF", "OPTIONAL"],
        [30, "Attachment caption / description (optional)", "Notes on uploaded document", "OPTIONAL"],
    ]
    story.append(make_table(["#", "Question Label", "Description / Details", "Status"], visit_rows, [22, 195, 220, 85]))
    story.append(Spacer(1, 10))

    # Scales: Before & After ONLY
    scales_data = [
        {
            'name': '3. MoCA (Integrated)',
            'before': [
                [1, "Consent re-confirmed?", "Consent reconfirmation", "MANDATORY"],
                [2, "Years of formal schooling", "Education duration in years", "MANDATORY"],
                [3, "Can read and write a simple sentence in your own language?", "Basic literacy check", "MANDATORY"],
                [4, "Language spoken", "Select spoken language", "MANDATORY"],
                [5, "Language Usage Questionnaire (LUQ) — >=70% daily proficiency", "Telugu / English / Neither", "MANDATORY"],
                [6, "Is this the patient's strongest language?", "Yes / No", "MANDATORY"],
                [7, "Test language used", "Telugu / English / Neither", "MANDATORY"],
                [8, "Informant/attendant present today?", "Yes / No", "MANDATORY"],
                [9, "Glasses needed — and worn today?", "Vision check", "MANDATORY"],
                [10, "Hearing aid needed — and worn and working?", "Hearing check", "MANDATORY"],
                [11, "Whisper test at arm's length passed?", "Arm-length whisper test", "MANDATORY"],
                [12, "Near-vision card passed?", "Reading card test", "MANDATORY"],
                [13, "Room quiet, door closed, phones away, informant outside?", "Environment check", "MANDATORY"],
                [14, "Poor sleep?", "Confounder check", "MANDATORY"],
                [15, "Fasting?", "Confounder check", "MANDATORY"],
                [16, "Long travel before test?", "Confounder check", "MANDATORY"],
                [17, "Recent bereavement / grief?", "Confounder check", "MANDATORY"],
                [18, "Sedating / psychiatric medication taken today?", "Confounder check", "MANDATORY"],
                [19, "Any other confounding factor today?", "Confounder check", "MANDATORY"],
                [20, "Clinical Assessment Start Time (HH:MM)", "Assessment start timestamp", "MANDATORY"],
                [21, "Questions are asked to (Mandatory History)", "Patient / Informant", "MANDATORY"],
                [22, "1. Memory/thinking difficulty complaint?", "Gradual onset, worsening, repetitive questions, money/phone difficulty, getting lost, personality change, stroke/fits, sedating meds, prior testing (10 history items)", "MANDATORY"],
            ],
            'after': [
                [1, "Administered by", "Clinician staff name", "MANDATORY"],
                [2, "Date of exam", "Assessment date and time", "MANDATORY"],
                [3, "Clinical Assessment End Time (HH:MM)", "Assessment end timestamp", "OPTIONAL"],
                [4, "Upload completed scale / assessment sheet (image)", "Physical scale score sheet image", "OPTIONAL"],
                [5, "Upload completed scale / assessment sheet (PDF)", "Physical scale score sheet PDF", "OPTIONAL"],
            ]
        },
        {
            'name': '4. CoG-5 (Memory Screening Battery)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent?", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name", "Participant name confirmation", "MANDATORY"],
                [3, "Date of assessment", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth", "yyyy-mm-dd", "MANDATORY"],
                [5, "Education level", "Education tier (Primary to Post-grad / Dropout)", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status", "Completed / Dropout", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Photo of paper score sheet", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "PDF of paper score sheet", "OPTIONAL"],
            ]
        },
        {
            'name': '5. AD8 (Dementia Screening Interview)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent?", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name", "Participant name confirmation", "MANDATORY"],
                [3, "Date of assessment", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status", "Completed / Dropout", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Photo of paper score sheet", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "PDF of paper score sheet", "OPTIONAL"],
            ]
        },
        {
            'name': '6. EASI (Everyday Abilities Scale for India)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent?", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name", "Participant name confirmation", "MANDATORY"],
                [3, "Date of assessment", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status", "Completed / Dropout", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Photo of paper score sheet", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "PDF of paper score sheet", "OPTIONAL"],
            ]
        },
        {
            'name': '7. GDS-15 (Geriatric Depression Scale)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent?", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name", "Participant name confirmation", "MANDATORY"],
                [3, "Date of assessment", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status", "Completed / Dropout", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Photo of paper score sheet", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "PDF of paper score sheet", "OPTIONAL"],
            ]
        },
        {
            'name': '8. PHQ-9 (Depression Screening)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent?", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name", "Participant name confirmation", "MANDATORY"],
                [3, "Date of assessment", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status", "Completed / Dropout", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Photo of paper score sheet", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "PDF of paper score sheet", "OPTIONAL"],
            ]
        },
        {
            'name': '9. MSE (Mental State Examination)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent?", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name", "Participant name confirmation", "MANDATORY"],
                [3, "Date of assessment", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status", "Completed / Dropout", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Photo of paper score sheet", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "PDF of paper score sheet", "OPTIONAL"],
            ]
        },
        {
            'name': '10. DDST-II / DST / VSMS (Developmental Scales)',
            'before': [
                [1, "Consent obtained / reconfirmed", "Yes / No", "MANDATORY"],
                [2, "Participant Name", "Participant name confirmation", "MANDATORY"],
                [3, "Date of assessment", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth", "yyyy-mm-dd (calculates chronological age)", "MANDATORY"],
                [5, "Informant / Caregiver Name & Relationship", "Parent / guardian details", "OPTIONAL"],
            ],
            'after': [
                [1, "Survey Status", "Completed / Dropout", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Paper chart / score sheet photo", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "Paper chart / score sheet PDF", "OPTIONAL"],
            ]
        }
    ]

    for sc in scales_data:
        story.append(Paragraph(sc['name'], section_title))
        
        # Before
        story.append(Paragraph("<b>A. Questions Asked BEFORE Actual Testing Starts:</b>", sub_section_title))
        story.append(make_table(["#", "Question Label", "Description / Details", "Status"], sc['before'], [22, 210, 205, 85], is_header_bg=colors.HexColor('#e6fffa')))
        story.append(Spacer(1, 4))
        
        # Note on actual test items
        story.append(Paragraph("<i>[Actual scale testing items are administered here — test items omitted per request]</i>", ParagraphStyle('Note', parent=cell_style, fontName='Helvetica-Oblique', textColor=colors.HexColor('#718096'))))
        story.append(Spacer(1, 4))

        # After
        story.append(Paragraph("<b>B. Questions Asked AFTER Actual Testing Finishes:</b>", sub_section_title))
        story.append(make_table(["#", "Question Label", "Description / Details", "Status"], sc['after'], [22, 210, 205, 85], is_header_bg=colors.HexColor('#ebf8ff')))
        story.append(Spacer(1, 8))

    doc.build(story, canvasmaker=NumberedCanvas)
    print("Generated PDF at:", pdf_path)

if __name__ == '__main__':
    build_pdf()
