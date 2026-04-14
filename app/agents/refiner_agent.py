import logging
from app.utils.gemini_client import generate

logger = logging.getLogger(__name__)

_SKIP_SECTIONS = {"keywords"}
_MIN_WORDS = 80

_SECTION_TEMPERATURES = {
    "abstract":          0.45,
    "introduction":      0.50,
    "literature_review": 0.52,
    "methodology":       0.42,
    "results":           0.48,
    "conclusion":        0.44,
}

_REFINE_PROMPT = """\
You are a senior IEEE journal copy-editor performing a final quality pass on a \
research paper section. The section has already been written and humanised — \
your role is light-touch refinement only. Do NOT rewrite or change meaning.

Section: "{section}"

Apply ONLY these targeted improvements:

1. FLOW & TRANSITIONS:
   Ensure the opening sentence is strong and specific (not "The X is...").
   Ensure the closing sentence either concludes clearly or bridges to the next section.
   Where paragraph transitions are abrupt, add a single bridging sentence.

2. REDUNDANCY REMOVAL:
   Remove any sentence that restates an idea already expressed in the same paragraph.
   Remove hollow filler sentences that add length without meaning.

3. SENTENCE RHYTHM CHECK:
   If three or more consecutive sentences have similar length, vary one.
   If three or more consecutive sentences start with the same word, vary one opener.

4. TONE CALIBRATION:
   The text must feel authored by a human researcher — formal but not robotic.
   If any sentence reads as mechanical or over-polished, introduce a subtle natural variation.

5. CITATION PLACEMENT:
   If all citations in a paragraph appear at sentence ends, move at least one to \
   a mid-sentence position: "as shown by [N] in a related context" or similar.

DO NOT:
- Change technical claims, numerical values, or citations
- Alter equations or LaTeX environments
- Add new content or restructure arguments
- Change word count by more than 5%
- Add bullet points or sub-headings

Return ONLY the refined text. No preamble, no explanation.

━━ SECTION ({section}) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{content}\
"""


def refine_section(section_name: str, content: str) -> str:
    """Final light-touch refinement pass for a single section."""
    if section_name in _SKIP_SECTIONS:
        return content

    word_count = len(content.split())
    if word_count < _MIN_WORDS:
        logger.debug("RefinerAgent: skipping '%s' (%d words — too short)", section_name, word_count)
        return content

    temperature = _SECTION_TEMPERATURES.get(section_name, 0.45)
    logger.info("RefinerAgent: refining '%s' (%d words, temp=%.2f)", section_name, word_count, temperature)

    try:
        original_wc = len(content.split())
        result = generate(
            _REFINE_PROMPT.format(section=section_name, content=content),
            max_tokens=6500,
            temperature=temperature,
        )
        new_wc = len(result.split())
        if new_wc < original_wc * 0.80:
            logger.warning(
                "RefinerAgent: '%s' shrank too much (%d → %d words) — keeping previous",
                section_name, original_wc, new_wc,
            )
            return content
        logger.info("RefinerAgent: done '%s' (%d → %d words)", section_name, original_wc, new_wc)
        return result
    except Exception as exc:
        logger.warning("RefinerAgent: failed for '%s': %s — keeping previous", section_name, exc)
        return content


# Legacy whole-paper refiner (kept for backward compatibility)
def refine_paper(paper_text: str) -> str:
    from app.prompts.refiner_prompt import REFINER_PROMPT
    from app.services.gemini_service import gemini_service
    prompt = REFINER_PROMPT.format(text=paper_text)
    return gemini_service.generate(prompt)
