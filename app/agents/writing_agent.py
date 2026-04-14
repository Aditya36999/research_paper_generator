from app.services.gemini_service import gemini_service
from app.prompts.writing_prompt import WRITING_PROMPT, SECTION_STYLES, STYLE_INSTRUCTIONS
from app.utils.word_control import enforce_word_limit

SECTION_WORD_LIMITS = {
    "Abstract": (150, 200),
    "Introduction": (700, 900),
    "Literature Review": (1200, 1500),
    "Methodology": (800, 1000),
    "Results & Discussion": (1000, 1200),
    "Conclusion": (300, 400),
}

# Section-specific temperature settings for controlled randomness
SECTION_TEMPERATURES = {
    "abstract": 0.68,
    "introduction": 0.70,
    "literature_review": 0.80,
    "methodology": 0.60,
    "results": 0.75,
    "conclusion": 0.65,
}

def write_section(section: str, topic: str, subtopics: list, plan: str = "") -> str:
    min_words, max_words = SECTION_WORD_LIMITS.get(section, (200, 400))
    
    # Get style for this section
    section_key = section.lower().replace(" ", "_").replace("&", "").replace("_discussion", "")
    style = SECTION_STYLES.get(section_key, "analytical")
    style_instructions = STYLE_INSTRUCTIONS.get(style, STYLE_INSTRUCTIONS["analytical"])
    
    # Get temperature for this section
    temperature = SECTION_TEMPERATURES.get(section_key, 0.70)
    
    prompt = WRITING_PROMPT.format(
        section=section,
        topic=topic,
        subtopics='; '.join(subtopics),
        plan=plan,
        min_words=min_words,
        max_words=max_words,
        style=style.upper(),
        style_instructions=style_instructions
    )
    
    response = gemini_service.generate(
        prompt,
        max_tokens=max_words*2,
        temperature=temperature
    )
    
    return enforce_word_limit(response, min_words, max_words)
