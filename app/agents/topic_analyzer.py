from app.services.gemini_service import gemini_service, strip_markdown_json
from app.prompts.topic_prompt import TOPIC_ANALYZER_PROMPT
import json

def analyze_topic(topic: str) -> dict:
    prompt = TOPIC_ANALYZER_PROMPT.format(topic=topic)
    response = gemini_service.generate(prompt)
    import logging
    logging.info(f"Raw topic response: {repr(response)}")
    try:
        result = json.loads(strip_markdown_json(response))
        # Handle any key variation like "subtopics", '"subtopics"', etc.
        for key in result:
            if 'subtopic' in key.lower().strip('"'):
                return result[key]
        # If it's already a list
        if isinstance(result, list):
            return result
        return list(result.values())[0] if result else []
    except Exception as e:
        logging.error(f"JSON parse failed: {e}, falling back to line split")
        return [line.strip('- ').strip() for line in response.split('\n') if line.strip()]
