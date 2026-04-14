from app.services.gemini_service import gemini_service, strip_markdown_json
from app.prompts.planner_prompt import PLANNER_PROMPT
import json

def plan_structure(subtopics: list) -> dict:
    prompt = PLANNER_PROMPT.format(subtopics='; '.join(subtopics))
    response = gemini_service.generate(prompt)
    try:
        return json.loads(strip_markdown_json(response))
    except Exception:
        sections = {}
        for line in response.split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                sections[k.strip()] = v.strip()
        return sections
