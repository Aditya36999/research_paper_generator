from pydantic import BaseModel

class GenerateResponse(BaseModel):
    topic: str
    paper: str
    pdf_file: str
    docx_file: str
