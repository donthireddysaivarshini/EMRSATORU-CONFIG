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
            self.drawString(36, A4[1] - 25, "Satoru EMR — Live Deployed Forms & Scale Questions Checklist (Pre & Post Only)")
            self.setStrokeColor(colors.HexColor("#cccccc"))
            self.setLineWidth(0.5)
            self.line(36, A4[1] - 28, A4[0] - 36, A4[1] - 28)
        footer_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(A4[0] - 36, 20, footer_text)
        self.drawString(36, 20, "Satoru EMR Live Production Forms Checklist")
        self.setStrokeColor(colors.HexColor("#cccccc"))
        self.setLineWidth(0.5)
        self.line(36, 27, A4[0] - 36, 27)
        self.restoreState()

def build_pdf():
    pdf_path = "C:/Projects/Satoru-Ayan-Test/Deployed_Forms_and_Scales_Questions_Guide.pdf"
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.HexColor('#1a365d'),
        spaceAfter=3
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#4a5568'),
        spaceAfter=8
    )

    section_title = ParagraphStyle(
        'SecTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#2b6cb0'),
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=True
    )

    sub_section_title = ParagraphStyle(
        'SubSecTitle',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#2d3748'),
        spaceBefore=5,
        spaceAfter=2,
        keepWithNext=True
    )

    cell_style = ParagraphStyle(
        'CellText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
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

    story = []

    # Title
    story.append(Paragraph("Satoru EMR — Live Deployed Forms & Scale Questions Checklist", title_style))
    story.append(Paragraph(
        "Strictly derived from your live deployed forms. Shows questions in exact order of appearance, "
        "covering <b>Patient Registration</b>, <b>Assessment Visit</b>, and each <b>Clinical Scale (BEFORE and AFTER testing only — actual test battery items excluded)</b>.",
        subtitle_style
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#2b6cb0'), spaceAfter=6))

    def make_table(headers, rows, col_widths, is_header_bg=None):
        table_data = [[Paragraph(f"<b>{h}</b>", cell_bold) for h in headers]]
        for r in rows:
            req = r[-1]
            req_p = Paragraph(req, cell_mandatory if req == 'MANDATORY' else cell_optional)
            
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
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ]))
        return t

    # 1. Patient Registration
    story.append(Paragraph("1. Patient Registration Form (Live Deployed)", section_title))
    reg_rows = [
        [1, "Date*", "yyyy-mm-dd", "MANDATORY"],
        [2, "Ward / Dept No*", "Hospital ward or department number", "MANDATORY"],
        [3, "Hospital Name*", "Hospital / Clinic name", "MANDATORY"],
        [4, "Patient Name*", "Full participant name", "MANDATORY"],
        [5, "CR (Case Record) No.*", "Hospital Case Record No.", "MANDATORY"],
        [6, "Aadhaar (last 4 digits)*", "Exactly 4 digits", "MANDATORY"],
        [7, "Age*", "Age in completed years", "MANDATORY"],
        [8, "Year of birth*", "Four digits, e.g. 1956", "MANDATORY"],
        [9, "Place of birth (village / town)*", "Village or town of birth", "MANDATORY"],
        [10, "Mother's name*", "Mother's name", "MANDATORY"],
        [11, "Sex*", "Male / Female", "MANDATORY"],
        [12, "Education", "Highest schooling completed", "OPTIONAL"],
        [13, "Occupation", "Work / occupation", "OPTIONAL"],
        [14, "Phone (patient / caregiver / attendant)", "Contact telephone number", "OPTIONAL"],
        [15, "Address / Locality - City / Town / Village / District", "Residential address", "OPTIONAL"],
        [16, "Department (referral)", "Referral department", "OPTIONAL"],
        [17, "Referred by (doctor name)", "Name of referring physician", "OPTIONAL"],
        [18, "Health complaint & reason for referral", "Reason for referral / screening", "OPTIONAL"],
        [19, "Notes", "Additional notes", "OPTIONAL"],
    ]
    story.append(make_table(["#", "Question Label", "Options / Format", "Status"], reg_rows, [20, 230, 200, 72]))
    story.append(Spacer(1, 8))

    # 2. Patient Assessment Visit
    story.append(Paragraph("2. Patient Assessment Visit Form (Live Deployed)", section_title))
    visit_rows = [
        [1, "Patient Name*", "Patient Name confirmation", "MANDATORY"],
        [2, "CR (Case Record) No.*", "CR No confirmation", "MANDATORY"],
        [3, "Type of consent obtained*", "Written / Verbal", "MANDATORY"],
        [4, "Consent given for screening*", "Yes / No", "MANDATORY"],
        [5, "Consent form / document (upload)", "Image or PDF file", "OPTIONAL"],
        [6, "Respondent name & relation", "Informant name and relationship", "OPTIONAL"],
        [7, "Informant phone number", "Informant phone", "OPTIONAL"],
        [8, "Date & time of assessment*", "Date and time of visit", "MANDATORY"],
        [9, "Administered by (staff name/s)*", "Clinician / staff name", "MANDATORY"],
        [10, "Uploaded by", "Staff member uploading data", "OPTIONAL"],
        [11, "Assessment scale used*", "Scale administered", "MANDATORY"],
        [12, "Score / result", "Result on scale", "OPTIONAL"],
        [13, "Interpretation", "Score interpretation", "OPTIONAL"],
        [14, "Provisional diagnosis (post-assessment) / Clinical impression*", "Clinical findings post-assessment", "MANDATORY"],
        [15, "Follow-up / next visit date", "yyyy-mm-dd", "OPTIONAL"],
        [16, "Notes", "Clinical encounter notes", "OPTIONAL"],
        [17, "Notes upload", "Image or PDF notes upload", "OPTIONAL"],
        [18, "Assessed by (staff - name & signature)*", "Signature / staff name", "MANDATORY"],
        [19, "Reviewed by (staff - name & signature)", "Reviewer signature / name", "OPTIONAL"],
        [20, "Entered in Kobo / CHT*", "Yes / No", "MANDATORY"],
        [21, "Quality control - checked by (name)", "QC supervisor name", "OPTIONAL"],
        [22, "Participant kobo / Record ID", "Office record tracking ID", "OPTIONAL"],
        [23, "Quality control checking date", "yyyy-mm-dd", "OPTIONAL"],
        [24, "Upload assessment sheet (image)", "Upload clear photo of assessment sheet (Accepts JPG/PNG)", "OPTIONAL"],
        [25, "Upload assessment sheet (PDF)", "Upload PDF of assessment sheet (Accepts PDF)", "OPTIONAL"],
        [26, "Upload completed scale / assessment sheet (image)", "Supporting document photo", "OPTIONAL"],
        [27, "Upload completed scale / assessment sheet (PDF)", "Supporting document PDF", "OPTIONAL"],
        [28, "Attachment caption / description (optional)", "Notes on uploaded file", "OPTIONAL"],
    ]
    story.append(make_table(["#", "Question Label", "Options / Format", "Status"], visit_rows, [20, 240, 190, 72]))
    story.append(Spacer(1, 8))

    # Scales
    scales_data = [
        {
            'name': '3. MoCA (Integrated)',
            'before': [
                [1, "Consent re-confirmed?*", "Yes / No", "MANDATORY"],
                [2, "Years of formal schooling*", "Years of schooling", "MANDATORY"],
                [3, "Can read and write a simple sentence in your own language?*", "Yes / No", "MANDATORY"],
                [4, "Language spoken*", "Participant's spoken language", "MANDATORY"],
                [5, "Language Usage Questionnaire (LUQ) — >=70% daily proficiency in:*", "Telugu / English / Neither", "MANDATORY"],
                [6, "Is this the patient's strongest language?*", "Yes / No", "MANDATORY"],
                [7, "Test language used*", "Telugu / English / Neither / Other", "MANDATORY"],
                [8, "Informant/attendant present today?*", "Yes / No", "MANDATORY"],
                [9, "Glasses needed — and worn today?*", "Yes / No", "MANDATORY"],
                [10, "Hearing aid needed — and worn and working?*", "Yes / No", "MANDATORY"],
                [11, "Whisper test at arm's length passed?*", "Yes / No", "MANDATORY"],
                [12, "Near-vision card passed?*", "Yes / No", "MANDATORY"],
                [13, "Room quiet, door closed, phones away, informant outside?*", "Yes / No", "MANDATORY"],
                [14, "Poor sleep?*", "Yes / No", "MANDATORY"],
                [15, "Fasting?*", "Yes / No", "MANDATORY"],
                [16, "Long travel before test?*", "Yes / No", "MANDATORY"],
                [17, "Recent bereavement / grief?*", "Yes / No", "MANDATORY"],
                [18, "Sedating / psychiatric medication taken today?*", "Yes / No", "MANDATORY"],
                [19, "Any other confounding factor today?*", "Yes / No", "MANDATORY"],
                [20, "Questions are asked to*", "Patient / Informant", "MANDATORY"],
                [21, "1. Complaint of memory or thinking difficulty?*", "Yes / No / Unsure", "MANDATORY"],
                [22, "2. Did it begin gradually rather than suddenly?*", "Yes / No / Unsure", "MANDATORY"],
                [23, "3. Has it worsened over the last six months?*", "Yes / No / Unsure", "MANDATORY"],
                [24, "4. Does the patient repeat the same questions or stories?*", "Yes / No / Unsure", "MANDATORY"],
                [25, "5. Any difficulty managing money, medicines or the phone?*", "Yes / No / Unsure", "MANDATORY"],
                [26, "6. Has the patient become lost in a familiar place?*", "Yes / No / Unsure", "MANDATORY"],
                [27, "7. Any change in personality, mood or behaviour?*", "Yes / No / Unsure", "MANDATORY"],
                [28, "8. Any stroke, head injury, fits or loss of consciousness?*", "Yes / No / Unsure", "MANDATORY"],
                [29, "9. Currently on any sedating or psychiatric medication?*", "Yes / No / Unsure", "MANDATORY"],
                [30, "10. Has the patient been tested for memory before?*", "Yes / No / Unsure", "MANDATORY"],
                [31, "Answered by*", "Patient / Informant", "MANDATORY"],
            ],
            'after': [
                [1, "Administered by*", "Clinician staff name", "MANDATORY"],
                [2, "Date of exam*", "Exam date and time", "MANDATORY"],
                [3, "Upload completed scale / assessment sheet (image)", "Upload JPG, JPEG, PNG (< 30MB)", "OPTIONAL"],
                [4, "Upload completed scale / assessment sheet (PDF)", "Upload PDF (< 30MB)", "OPTIONAL"],
            ]
        },
        {
            'name': '4. CoG-5 (Memory Screening Battery)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent for this assessment?*", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name*", "Participant Name confirmation", "MANDATORY"],
                [3, "Date of assessment*", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth*", "yyyy-mm-dd", "MANDATORY"],
                [5, "Education level*", "Education category (Schooling / College / Degree / etc.)", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status*", "Completed / Dropout / Discontinued", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Upload JPG, JPEG, PNG (< 30MB)", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "Upload PDF (< 30MB)", "OPTIONAL"],
            ]
        },
        {
            'name': '5. AD8 (Dementia Screening Interview)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent for this assessment?*", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name*", "Participant Name confirmation", "MANDATORY"],
                [3, "Date of assessment*", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth*", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status*", "Completed / Dropout / Discontinued", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Upload JPG, JPEG, PNG (< 30MB)", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "Upload PDF (< 30MB)", "OPTIONAL"],
            ]
        },
        {
            'name': '6. EASI (Everyday Abilities Scale for India)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent for this assessment?*", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name*", "Participant Name confirmation", "MANDATORY"],
                [3, "Date of assessment*", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth*", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status*", "Completed / Dropout / Discontinued", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Upload JPG, JPEG, PNG (< 30MB)", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "Upload PDF (< 30MB)", "OPTIONAL"],
            ]
        },
        {
            'name': '7. GDS-15 (Geriatric Depression Scale)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent for this assessment?*", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name*", "Participant Name confirmation", "MANDATORY"],
                [3, "Date of assessment*", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth*", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status*", "Completed / Dropout / Discontinued", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Upload JPG, JPEG, PNG (< 30MB)", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "Upload PDF (< 30MB)", "OPTIONAL"],
            ]
        },
        {
            'name': '8. PHQ-9 (Depression Screening)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent for this assessment?*", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name*", "Participant Name confirmation", "MANDATORY"],
                [3, "Date of assessment*", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth*", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status*", "Completed / Dropout / Discontinued", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Upload JPG, JPEG, PNG (< 30MB)", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "Upload PDF (< 30MB)", "OPTIONAL"],
            ]
        },
        {
            'name': '9. MSE (Mental State Examination)',
            'before': [
                [1, "Did participant (or guardian) provide informed consent for this assessment?*", "Yes / No / Comprehension barrier / Dropout", "MANDATORY"],
                [2, "Participant Name*", "Participant Name confirmation", "MANDATORY"],
                [3, "Date of assessment*", "yyyy-mm-dd", "MANDATORY"],
                [4, "Date of birth*", "yyyy-mm-dd", "MANDATORY"],
            ],
            'after': [
                [1, "Survey Status*", "Completed / Dropout / Discontinued", "MANDATORY"],
                [2, "Upload completed scale / assessment sheet (image)", "Upload JPG, JPEG, PNG (< 30MB)", "OPTIONAL"],
                [3, "Upload completed scale / assessment sheet (PDF)", "Upload PDF (< 30MB)", "OPTIONAL"],
            ]
        }
    ]

    for sc in scales_data:
        story.append(Paragraph(sc['name'], section_title))
        story.append(Paragraph("<b>A. Questions Asked BEFORE Actual Testing Starts:</b>", sub_section_title))
        story.append(make_table(["#", "Question Label", "Options / Format", "Status"], sc['before'], [20, 240, 190, 72], is_header_bg=colors.HexColor('#e6fffa')))
        story.append(Spacer(1, 3))
        story.append(Paragraph("<i>[Actual scale testing items are administered here — test items omitted per request]</i>", ParagraphStyle('Note', parent=cell_style, fontName='Helvetica-Oblique', textColor=colors.HexColor('#718096'))))
        story.append(Spacer(1, 3))
        story.append(Paragraph("<b>B. Questions Asked AFTER Actual Testing Finishes:</b>", sub_section_title))
        story.append(make_table(["#", "Question Label", "Options / Format", "Status"], sc['after'], [20, 240, 190, 72], is_header_bg=colors.HexColor('#ebf8ff')))
        story.append(Spacer(1, 6))

    doc.build(story, canvasmaker=NumberedCanvas)
    print("PDF build complete:", pdf_path)

if __name__ == '__main__':
    build_pdf()
