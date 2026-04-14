from docx import Document
import os
from app.config import settings

def generate_docx(title, sections, references, keywords, output_filename):
    output_dir = settings.DOCX_OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)
    docx_path = os.path.join(output_dir, output_filename)
    doc = Document()

    # Title
    doc.add_heading(title, 0)

    # Abstract
    if 'Abstract' in sections:
        doc.add_heading('Abstract', level=1)
        doc.add_paragraph(sections['Abstract'])

    # Keywords
    if keywords:
        doc.add_paragraph(f'Keywords: {keywords}')

    # Main Sections
    for sec in ['Introduction', 'Literature Review', 'Methodology', 'Results & Discussion', 'Conclusion']:
        if sec in sections:
            doc.add_heading(sec, level=1)
            doc.add_paragraph(sections[sec])

    # References
    if references:
        doc.add_heading('References', level=1)
        for ref in references:
            doc.add_paragraph(ref)

    doc.save(docx_path)
    return docx_path
