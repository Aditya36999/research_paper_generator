"""
paraphraser_agent.py — Multi-pass paraphrasing for AI detection evasion.

Performs 2-3 passes of deep paraphrasing:
- Pass 1: Sentence structure transformation
- Pass 2: Voice and word choice variation
- Pass 3 (optional): Order and flow restructuring
"""

import logging
from app.utils.gemini_client import generate

logger = logging.getLogger(__name__)

_PARAPHRASE_PASS1_PROMPT = """\
You are an expert paraphraser specializing in academic text transformation. \
Your task is to completely rewrite the following research paper section ("{section}") \
while preserving all technical meaning, citations, and factual content.

CRITICAL: This rewrite must introduce NOTICEABLE VARIATION and feel like written \
at a different time with slightly different clarity and tone.

TRANSFORMATION RULES:

1. SENTENCE STRUCTURE ALTERATION:
   - Convert compound sentences to simple sentences and vice versa
   - Break long sentences into shorter ones or combine short ones
   - Change clause order: move dependent clauses from end to beginning
   - Transform relative clauses into participial phrases
   - Vary between periodic and cumulative sentence structures

2. SYNTACTIC VARIATION:
   - If a sentence uses active voice, consider passive (and vice versa)
   - Change sentence types: declarative → interrogative (rhetorical) where appropriate
   - Reorder sentence elements: subject-verb-object → object-subject-verb patterns
   - Use inversion for emphasis occasionally

3. LEXICAL SUBSTITUTION:
   - Replace words with synonyms that fit academic register
   - Vary verb choices while maintaining precision
   - Change adjective-noun combinations
   - Substitute phrasal constructions with single words and vice versa

4. HUMAN IMPERFECTION INJECTION:
   - Add slight repetition of ideas in different words (natural redundancy)
   - Introduce occasional indirect phrasing ("It appears that...", "One might argue...")
   - Allow mild over-explanation in some parts
   - Create slight imbalance in paragraph sizes

STRICT PRESERVATION:
- ALL citations [N] in exact format
- ALL figure/table references
- ALL equations and LaTeX
- ALL numerical data and technical terms
- FULL content length (±5%)
- NO bullet points or lists

Return ONLY the rewritten text. No explanation.

━━ SECTION ({section}) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{content}\
"""

_PARAPHRASE_PASS2_PROMPT = """\
You are a linguistic transformation specialist. Perform a second-pass rewrite \
of this research section ("{section}") using completely different phrasing \
from the current version.

CRITICAL: Introduce STYLE DRIFT — make this feel like written at a different time \
with changing tone. Add natural imperfections.

TRANSFORMATION FOCUS:

1. VOICE ALTERNATION:
   - Systematically alternate between active and passive voice
   - Where passive was used, switch to active (and vice versa)
   - Maintain academic formality throughout

2. WORD CHOICE VARIATION:
   - Replace every replaceable word with a different synonym
   - Change verb forms: gerunds → infinitives, nominalizations → verbs
   - Vary prepositions and conjunctions
   - Substitute common academic phrases with alternatives:
     * "demonstrates" → "reveals", "indicates", "shows", "establishes"
     * "approach" → "method", "technique", "strategy", "framework"
     * "significant" → "substantial", "considerable", "marked", "notable"

3. PHRASE RESTRUCTURING:
   - Change how ideas are introduced and concluded
   - Vary transitional expressions completely
   - Reorder information within sentences while maintaining logic
   - Transform noun phrases into verb phrases and vice versa

4. SENTENCE OPENING DIVERSITY:
   - Never start consecutive sentences the same way
   - Use varied openers: adverbial, prepositional, participial, inverted
   - Avoid repetitive patterns like "The X...", "This Y...", "These Z..."

5. PERSPECTIVE SWITCHING:
   - Shift between neutral academic, slightly opinionated, and observational tones
   - Use "It appears that...", "One might argue...", "Notably..." occasionally

STRICT PRESERVATION:
- ALL citations [N] exactly as they appear
- ALL figure/table references
- ALL equations and LaTeX
- ALL technical accuracy and numerical data
- FULL length (±5%)
- NO lists or bullet points

Return ONLY the transformed text. No commentary.

━━ SECTION ({section}) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{content}\
"""

_PARAPHRASE_PASS3_PROMPT = """\
You are a structural reorganization expert. Perform a final transformation \
of this section ("{section}") by reordering and restructuring while maintaining \
logical flow and argument coherence.

CRITICAL: Break logical perfection — add minor detours, side reasoning, slight \
backtracking to simulate human writing over time.

TRANSFORMATION RULES:

1. SENTENCE ORDER VARIATION:
   - Within paragraphs, reorder sentences where logical flow permits
   - Move supporting details before or after main claims
   - Vary the position of examples and evidence
   - Ensure topic sentences remain clear but vary their position

2. PARAGRAPH INTERNAL RESTRUCTURING:
   - Change how paragraphs open and close
   - Vary the progression: deductive vs inductive reasoning
   - Alternate between general-to-specific and specific-to-general
   - Occasionally start with result, contrast, or observation (not always topic sentence)

3. EXPRESSION DIVERSITY:
   - Use completely different phrasing from previous passes
   - Introduce varied sentence complexity patterns
   - Mix short punchy sentences with longer analytical ones
   - Ensure no two consecutive sentences have similar structure

4. NATURAL IMPERFECTIONS:
   - Introduce slight stylistic variations
   - Use occasional parenthetical remarks
   - Add subtle hedging where appropriate
   - Vary formality level slightly (while staying academic)
   - Allow slight redundancy or mild over-explanation in places

STRICT PRESERVATION:
- ALL citations [N] in exact format
- ALL figure/table references
- ALL equations and LaTeX
- ALL factual content and technical accuracy
- FULL length (±5%)
- Logical argument flow and coherence
- NO lists or bullet points

Return ONLY the restructured text. No explanation.

━━ SECTION ({section}) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{content}\
"""


def paraphrase_section(section_name: str, content: str, passes: int = 3) -> str:
    """
    Apply multi-pass paraphrasing to a section with style drift and imperfections.
    
    Args:
        section_name: Name of the section being paraphrased
        content: Original text content
        passes: Number of paraphrasing passes (2 or 3, default 3 for max humanization)
    
    Returns:
        Paraphrased text with noticeable variation
    """
    if section_name.lower() in {"keywords"}:
        return content
    
    word_count = len(content.split())
    if word_count < 80:
        logger.debug("ParaphraserAgent: skipping '%s' (%d words — too short)", section_name, word_count)
        return content
    
    logger.info("ParaphraserAgent: processing '%s' with %d passes (%d words)", section_name, passes, word_count)
    
    result = content
    
    # Pass 1: Sentence structure transformation + imperfection injection
    result = _run_paraphrase_pass(1, section_name, result, _PARAPHRASE_PASS1_PROMPT, temperature=0.84)
    
    # Pass 2: Voice and word choice variation + style drift
    result = _run_paraphrase_pass(2, section_name, result, _PARAPHRASE_PASS2_PROMPT, temperature=0.81)
    
    # Pass 3: Order restructuring + break logical perfection
    if passes >= 3:
        result = _run_paraphrase_pass(3, section_name, result, _PARAPHRASE_PASS3_PROMPT, temperature=0.78)
    
    final_word_count = len(result.split())
    logger.info("ParaphraserAgent: done '%s' (%d → %d words)", section_name, word_count, final_word_count)
    
    return result


def _run_paraphrase_pass(pass_num: int, section: str, content: str, template: str, temperature: float) -> str:
    try:
        original_word_count = len(content.split())
        result = generate(
            template.format(section=section, content=content),
            max_tokens=6500,
            temperature=temperature,
        )
        new_word_count = len(result.split())
        
        # Reject if word count dropped too much
        if new_word_count < original_word_count * 0.75:
            logger.warning(
                "ParaphraserAgent pass %d for '%s' reduced word count too much (%d → %d) — keeping original",
                pass_num, section, original_word_count, new_word_count
            )
            return content
        
        logger.debug("ParaphraserAgent pass %d complete for '%s'", pass_num, section)
        return result
    except Exception as exc:
        logger.warning("ParaphraserAgent pass %d failed for '%s': %s — keeping previous", pass_num, section, exc)
        return content
