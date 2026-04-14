import google.generativeai as genai
from app.config import settings
import logging
import re

def strip_markdown_json(text: str) -> str:
    """Remove markdown code fences and extract JSON from Gemini responses."""
    text = text.strip()
    # Strip code fences
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    # Extract first JSON object or array
    match = re.search(r'(\{.*\}|\[.*\])', text, re.DOTALL)
    if match:
        text = match.group(1)
    return text.strip()

class GeminiService:
    def __init__(self):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-2.5-flash')

    def generate(self, prompt: str, max_tokens: int = 2048, temperature: float = 0.85) -> str:
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "max_output_tokens": max_tokens,
                    "temperature": temperature,
                    "top_p": 0.95,
                }
            )
            return response.text.strip()
        except Exception as e:
            logging.error(f"Gemini API error: {e}")
            raise

gemini_service = GeminiService()
