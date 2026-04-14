from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
import os
from app.config import settings

def generate_pdf(title, sections, references, keywords, output_filename):
    output_dir = settings.PDF_OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)
    pdf_path = os.path.join(output_dir, output_filename)
    doc = SimpleDocTemplate(pdf_path, pagesize=A4, rightMargin=50, leftMargin=50, topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()
    story = []

    # Title
    title_style = ParagraphStyle('Title', parent=styles['Title'], alignment=TA_CENTER, fontSize=16, spaceAfter=20)
    story.append(Paragraph(title, title_style))
    story.append(Spacer(1, 0.2*inch))

    # Abstract
    if 'Abstract' in sections:
        abs_style = ParagraphStyle('Abstract', parent=styles['Normal'], fontSize=11, spaceAfter=10)
        story.append(Paragraph('<b>Abstract</b>', styles['Heading2']))
        story.append(Paragraph(sections['Abstract'], abs_style))
        story.append(Spacer(1, 0.15*inch))

    # Keywords
    if keywords:
        kw_style = ParagraphStyle('Keywords', parent=styles['Normal'], fontSize=10, spaceAfter=10)
        story.append(Paragraph(f'<b>Keywords:</b> {keywords}', kw_style))
        story.append(Spacer(1, 0.15*inch))

    # Main Sections
    for sec in ['Introduction', 'Literature Review', 'Methodology', 'Results & Discussion', 'Conclusion']:
        if sec in sections:
            story.append(Paragraph(f'<b>{sec}</b>', styles['Heading2']))
            story.append(Paragraph(sections[sec], styles['Normal']))
            story.append(Spacer(1, 0.15*inch))

    # References
    if references:
        story.append(Paragraph('<b>References</b>', styles['Heading2']))
        for ref in references:
            story.append(Paragraph(ref, styles['Normal']))

    doc.build(story)
    return pdf_path
