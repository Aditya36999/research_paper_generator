"""
critic_agent.py — Three-pass quality improvement pipeline with human error simulation.

Pass 1 — Humanise:
    Rewrites to reduce AI-detection patterns, vary sentence structure,
    add natural academic imperfections, and inject style drift.

Pass 2 — Fingerprint Scramble:
    Targets sentence-opening patterns, transition word overuse, and
    paragraph-length uniformity — the subtler signals that AI detectors
    and human readers both notice.

Pass 3 — Polish:
    Light copy-edit for flow, redundancy removal, and IEEE tone.
    Preserves all changes from passes 1 and 2.
"""

import logging

from app.utils.gemini_client import generate

logger = logging.getLogger(__name__)

_SKIP_SECTIONS = {"keywords"}
_MIN_WORDS     = 80


# ---------------------------------------------------------------------------
# Pass 1 — Humanise
# ---------------------------------------------------------------------------

_HUMANISE_PROMPT = """\
You are a specialist academic editor whose sole job is to make AI-generated \
text indistinguishable from text written by an experienced human researcher \
over multiple writing sessions. You understand that human writing has natural \
imperfections and style drift.

Rewrite the following IEEE paper section ("{section}") according to these rules:

━━ WHAT TO CHANGE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. SENTENCE LENGTH VARIATION (most important):
   Alternate aggressively between long analytical sentences (22–34 words) and \
   short declarative ones (6–13 words). Count the words in each sentence as you \
   write. Never place more than two sentences of similar length consecutively. \
   A paragraph that reads: long, short, long, medium, short, long — sounds human. \
   A paragraph of uniformly medium sentences sounds like a language model.

2. HUMAN ERROR SIMULATION:
   - Add slight repetition of ideas in different words (natural redundancy)
   - Introduce occasional indirect phrasing ("It appears that...", "One might argue...")
   - Allow mild over-explanation in some parts
   - Create slight imbalance in paragraph sizes (mix 2-3, 4-5, 7-8 sentence paragraphs)
   - Do NOT make everything perfectly optimized

3. FORBIDDEN PHRASE REMOVAL — replace every instance of:
   "it is worth noting"       → rephrase the entire sentence
   "it is important to note"  → rephrase the entire sentence
   "it is important to"       → rephrase the entire sentence
   "needless to say"          → delete or rephrase
   "this paper presents"      → "the work described here", "the investigation reported"
   "this paper proposes"      → rephrase entirely
   "in this paper, we"        → rephrase entirely
   "we propose"               → rephrase entirely
   "the proposed method"      → "the approach described here", "the technique introduced"
   "the proposed approach"    → same as above
   "delve into" / "delve"     → "examine", "investigate", "analyse"
   "leverage"                 → "use", "apply", "draw on"
   "utilize" / "utilise"      → "use"
   "shed light on"            → "clarify", "reveal", "illuminate"
   "in conclusion" (non-final)→ rephrase
   "to summarise" at start    → rephrase

4. TRANSITION WORD DIVERSIFICATION:
   If "furthermore" appears more than once, replace extras with:
   "beyond this", "at the same time", "building on this", "equally"
   If "moreover" appears more than once, replace extras with:
   "on top of this", "in parallel", "alongside this"
   If "however" appears more than once in a paragraph, replace one with:
   "that said", "yet", "even so", "this notwithstanding"

5. PERSPECTIVE SWITCHING:
   Occasionally shift writing perspective:
   - Neutral academic ("The results demonstrate...")
   - Slightly opinionated ("Notably, this approach...")
   - Observational tone ("It appears that...", "One might argue...")

6. STRUCTURAL VARIATION:
   - Occasionally start paragraph with result, contrast, or observation (not always topic sentence)
   - Break logical perfection: add minor detours, side reasoning

7. ACADEMIC HEDGING — add where appropriate:
   "appears to", "suggests that", "may indicate", "tends to",
   "under the conditions tested", "in most cases", "to a degree"

8. ANALYTICAL DEPTH — add 1–2 sentences per section that show genuine insight:
   Not just description ("X was done") but interpretation ("X was done because Y,
   which implies Z for future work").

━━ WHAT TO PRESERVE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

- ALL citations exactly as they appear: [1], [2], [3], etc.
- ALL figure references: Fig. 1, Fig.~\\ref{{fig:results}}, etc.
- ALL table references: Table 1, Table~\\ref{{tab:config}}, etc.
- ALL equations and LaTeX math environments
- ALL factual claims and numerical results
- The FULL word count — MAINTAIN LENGTH, do NOT shorten the text
- All technical content and paragraph structure
- No bullet points, no numbered lists, no sub-headings

CRITICAL: You MUST preserve the full length of the original text. \
Do NOT summarize or condense. Rewrite sentence-by-sentence while maintaining \
all content and approximately the same word count (±5%).

Return ONLY the rewritten section text. No preamble, no explanation, no labels.

━━ SECTION ({section}) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{content}\
"""


# ---------------------------------------------------------------------------
# Pass 2 — Fingerprint Scramble
# ---------------------------------------------------------------------------

_SCRAMBLE_PROMPT = """\
You are an expert in computational stylometry and AI text detection. \
You know exactly which subtle patterns cause text to be flagged as AI-generated, \
even after surface-level rewriting.

Apply the following targeted transformations to the section below ("{section}"). \
These are the subtle fingerprints that remain after basic humanisation:

1. SENTENCE-OPENING DIVERSITY:
   Scan the first word of every sentence. If any word appears as a sentence \
   opener more than twice in the section, rewrite those sentences to open \
   differently. Common AI offenders: "The", "This", "These", "It", "In", "A".
   Introduce openers like: participial phrases ("Having established..."), \
   adverbial clauses ("When the signal was..."), inverted constructions \
   ("Particularly striking was..."), or direct noun phrases.

2. PARAGRAPH LENGTH VARIATION:
   Count the sentences in each paragraph. If all paragraphs have 4–6 sentences, \
   introduce one short paragraph (2–3 sentences) and one longer one (7–8 sentences). \
   Uniform paragraph length is a strong AI signal.

3. LEXICAL VARIETY — replace overused academic filler words:
   "significant" → "marked", "pronounced", "notable", "substantial" (vary)
   "various"     → "several", "a range of", "diverse", "multiple" (vary)
   "important"   → "critical", "consequential", "central", "key" (vary)
   "show"        → "demonstrate", "reveal", "indicate", "suggest" (vary)
   "use"         → "employ", "apply", "adopt" (vary — but NOT "utilize")

4. OCCASIONAL INFORMALITY MARKERS (very subtle):
   Add one or two instances of: a parenthetical aside (like this one), \
   a rhetorical question used analytically ("Why does this matter?"), \
   or a sentence that begins with "Yet" or "Still" or "Even so".

5. CITATION PLACEMENT NATURALNESS:
   Citations should not always appear at the end of sentences. \
   Move some to mid-sentence positions: "as demonstrated by [3] in a \
   related context" or "the findings of [5] suggest a similar pattern".

━━ PRESERVE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

- All citations [N] exactly as they appear
- All figure and table references
- All equations and LaTeX environments
- All factual content and numerical claims
- FULL word count — MAINTAIN LENGTH (±5%)
- No bullet points or sub-headings

CRITICAL: Preserve the full length. Do NOT condense or summarize.

Return ONLY the transformed text. No explanation.

━━ SECTION ({section}) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{content}\
"""


# ---------------------------------------------------------------------------
# Pass 3 — Polish
# ---------------------------------------------------------------------------

_POLISH_PROMPT = """\
You are a senior IEEE journal copy-editor performing a final quality pass \
on a research paper section. Your job is light-touch improvement only — \
do not rewrite, do not change meaning, do not alter the style established \
by the previous editing passes.

Make only these specific improvements to the section ("{section}"):

1. Remove any remaining redundant phrases or ideas that appear twice
2. Ensure each paragraph transition is smooth — the last sentence of one \
   paragraph should connect logically to the first sentence of the next
3. Fix any sentence that reads awkwardly or is grammatically ambiguous
4. Ensure the opening sentence of the section is strong, specific, and \
   does not begin with "The" followed by a generic noun
5. Ensure the closing sentence provides either a clear conclusion or a \
   natural bridge to the next section

Do NOT:
- Change the meaning of any sentence
- Alter citations or figure references
- Add new content
- Change the word count by more than 5%
- Add bullet points or sub-headings
- Remove intentional imperfections or natural redundancy

Return ONLY the polished text. No explanation, no preamble.

━━ SECTION ({section}) ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{content}\
"""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def critique_section(section_name: str, content: str) -> str:
    """
    Apply three-pass critique to a single section.
    Returns the improved text.
    """
    if section_name in _SKIP_SECTIONS:
        return content

    word_count = len(content.split())
    if word_count < _MIN_WORDS:
        logger.debug("CriticAgent: skipping '%s' (%d words — too short)", section_name, word_count)
        return content

    logger.info("CriticAgent: processing '%s' (%d words)", section_name, word_count)

    # Pass 1 — Humanise
    result = _run_pass("humanise", section_name, content, _HUMANISE_PROMPT, temperature=0.80)

    # Pass 2 — Fingerprint scramble
    result = _run_pass("scramble", section_name, result, _SCRAMBLE_PROMPT, temperature=0.74)

    # Pass 3 — Polish
    result = _run_pass("polish",   section_name, result, _POLISH_PROMPT,   temperature=0.45)

    logger.info("CriticAgent: done '%s' (%d → %d words)", section_name, word_count, len(result.split()))
    return result


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _run_pass(pass_name: str, section: str, content: str, template: str, temperature: float) -> str:
    try:
        original_word_count = len(content.split())
        result = generate(
            template.format(section=section, content=content),
            max_tokens=6500,
            temperature=temperature,
        )
        new_word_count = len(result.split())
        
        # If word count dropped by more than 20%, keep original
        if new_word_count < original_word_count * 0.8:
            logger.warning(
                "CriticAgent pass '%s' for '%s' reduced word count too much (%d → %d) — keeping original",
                pass_name, section, original_word_count, new_word_count
            )
            return content
        
        logger.debug("CriticAgent pass '%s' complete for '%s'", pass_name, section)
        return result
    except Exception as exc:
        logger.warning("CriticAgent pass '%s' failed for '%s': %s — keeping previous", pass_name, section, exc)
        return content
