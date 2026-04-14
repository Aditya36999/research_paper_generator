from app.services.gemini_service import gemini_service
from app.prompts.style_prompt import STYLE_PROMPT

def humanize_text(section: str, text: str) -> str:
    prompt = STYLE_PROMPT.format(section=section, text=text)
    return gemini_service.generate(prompt)
