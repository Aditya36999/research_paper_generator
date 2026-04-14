"""
summarizer_agent.py — Generates each IEEE paper section via Gemini.

Design principles:
  - Each prompt anchors a specific expert persona
  - Structural beats are numbered so Gemini follows the exact flow
  - A shared forbidden-phrase blacklist is injected into every prompt
  - Word targets are enforced via explicit instruction
  - Domain context, controversy points, and writing angles from the
    Search Agent are woven into every section for grounded content
"""

import logging

from app.utils.gemini_client import generate

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Word targets
# ---------------------------------------------------------------------------
WORD_TARGETS = {
    "abstract":          (200, 250),
    "keywords":          (0,   0),
    "introduction":      (800, 1200),
    "literature_review": (1200, 1500),
    "methodology":       (1000, 1300),
    "results":           (1200, 1500),
    "conclusion":        (400, 600),
}

# ---------------------------------------------------------------------------
# Shared forbidden-phrase blacklist — injected into every prompt
# ---------------------------------------------------------------------------
_FORBIDDEN = """\
FORBIDDEN PHRASES — never use any of the following:
  • "it is worth noting"          • "it is important to note"
  • "it is important to"          • "needless to say"
  • "this paper presents"         • "this paper proposes"
  • "in this paper, we"           • "we propose"
  • "the proposed method"         • "the proposed approach"
  • "delve into"                  • "delve deeper"
  • "leverage" (use "use"/"apply")• "utilize" (use "use")
  • "shed light on"
  • "in conclusion" (except final section)
  • "to summarise" at section start
  • "furthermore" more than once per paragraph
  • "moreover" more than once per paragraph
  • "starting three consecutive sentences with the same word"
  • "starting any paragraph with "In this section"
  • "it can be seen that"         • "it is evident that"
  • "plays a crucial role"        • "plays an important role"
  • "a wide range of"             • "a variety of"
  • "in recent years"             • "in the literature"
  • "state-of-the-art"            • "cutting-edge" (use specific terms)\
"""

# ---------------------------------------------------------------------------
# Shared sentence-variation instruction
# ---------------------------------------------------------------------------
_VARIATION = """\
STYLE DRIFT & HUMAN ERROR SIMULATION (mandatory):
  • DO NOT maintain same tone across sections. Each section must feel slightly different:
    - Introduction: more explanatory, slightly verbose, occasionally over-explaining
    - Literature Review: more critical, dense, opinionated
    - Methodology: structured but slightly rigid, occasionally repetitive
    - Results: analytical but sometimes speculative, with mild detours
    - Conclusion: reflective, slightly informal, with side reasoning
  • Add small imperfections naturally:
    - Slight repetition of ideas in different words within same paragraph
    - Occasional indirect phrasing ("It appears that...", "One might argue that...")
    - Mild over-explanation in some parts
    - Slight imbalance in paragraph sizes (mix dense, medium, shorter)
  • Avoid making everything perfectly optimized or linear
  • Break logical perfection: add minor detours, side reasoning, slight backtracking

SENTENCE-LEVEL HUMANIZATION:
  • Alternate between long analytical sentences (22–34 words) and short
    declarative ones (6–13 words). Never place more than two sentences of
    similar length consecutively.
  • Vary sentence openings aggressively: use dependent clauses, prepositional
    phrases, participial constructions, inverted structures, direct objects.
    Avoid starting more than 2 sentences in a row with "The", "This", "These", or "It".
  • Occasionally start paragraph with result, contrast, or observation (not always topic sentence)
  • Mix passive and active voice naturally
  • Hedge claims where appropriate: "appears to", "suggests that", "one might argue",
    "tends to", "in most cases", "under the conditions tested".

PERSPECTIVE SWITCHING:
  • Occasionally shift writing perspective:
    - Neutral academic ("The results demonstrate...")
    - Slightly opinionated ("Notably, this approach...")
    - Observational tone ("It appears that...", "One might argue...")
  • Do not maintain uniform perspective throughout

STRUCTURAL VARIATION:
  • Do NOT keep all paragraphs same size — mix dense (7-8 sentences), medium (4-5), shorter (2-3)
  • Write in DENSE academic style where information is layered and compact
  • Each paragraph must contain multiple insights, but occasionally allow slight redundancy
  • Every 2–3 sentences must introduce a new idea, comparison, or technical reasoning
  • Make the writing feel authored by a human researcher over time, not generated in one pass\
"""

# ---------------------------------------------------------------------------
# Section prompts
# ---------------------------------------------------------------------------

_PROMPTS = {

# ── Abstract ────────────────────────────────────────────────────────────────
"abstract": """\
You are a senior IEEE journal author with a reputation for writing exceptionally \
clear and information-dense abstracts. Your abstracts are frequently cited as \
models of the form.

Write a single-paragraph abstract of {min}–{max} words for a research paper on:
"{topic}"

Follow this exact internal structure (do NOT use headings or labels):
  Beat 1 (2 sentences): Establish the broader problem domain and its practical \
significance. Ground it in a real-world consequence or unmet need.
  Beat 2 (1 sentence): Identify the specific technical gap or limitation that \
this work addresses — be precise, not vague.
  Beat 3 (2–3 sentences): Describe the methodology concisely but specifically. \
Name the technique, dataset scale, or experimental design. Avoid generic phrases.
  Beat 4 (2 sentences): State the key results with at least one concrete number \
or comparative claim (e.g., "achieved 94.2% accuracy, outperforming baseline by 8.4 points").
  Beat 5 (1 sentence): State the broader significance or implication of the findings.

CRITICAL RULES:
  • Tense: past tense throughout
  • No citations, no headings, no bullet points, no first-person plural ("we")
  • Do NOT begin with "This paper", "The paper", "We present", "This study"
  • Write in dense academic style with layered information
  • Every sentence must advance understanding, not pad length

{forbidden}

{variation}

Domain context (use to ground the abstract):
{state_of_art}

Domain terms to weave in naturally (use at least 4):
{domain_terms}\
""",

# ── Keywords ────────────────────────────────────────────────────────────────
"keywords": """\
Generate exactly 7 IEEE index terms for a paper on:
"{topic}"

Requirements:
  • Each term is 1–4 words
  • Mix 2 broad field terms, 3 specific technical terms, and 2 application-domain terms
  • Use title case
  • Return as a single comma-separated line — nothing else

Domain terms to draw from: {domain_terms}\
""",

# ── Introduction ────────────────────────────────────────────────────────────
"introduction": """\
You are a senior IEEE journal author who has written more than 40 published papers. \
Your introductions are known for their precise problem framing, critical engagement \
with prior work, and clear articulation of contribution — without ever sounding \
like a press release.

Write the Introduction section ({min}–{max} words) for a paper on:
"{topic}"

Follow these structural beats as flowing paragraphs — no headings, no labels:

  Paragraph 1 — Domain context and real-world stakes:
    Open with a specific, grounded observation about the research domain — not a \
    sweeping generalisation. Establish why the problem matters in practice. \
    Cite 2 foundational works [1], [2] to anchor the claim.

  Paragraph 2 — Technical problem definition:
    Narrow from the broad domain to the specific technical challenge. \
    Explain what makes this problem hard — data characteristics, computational \
    constraints, measurement ambiguity, or inter-subject variability. \
    Be precise. Cite [3] or [4] to support the characterisation.

  Paragraph 3 — Critical review of existing approaches:
    Describe what prior methods have attempted and where they fall short. \
    Reference at least 3 specific works [4], [5], [6] and name their specific \
    limitations — not just "they are limited". \
    Acknowledge what they do well before identifying the gap.

  Paragraph 4 — Contribution statement:
    Without using "this paper proposes" or "we present", articulate what \
    distinguishes the current work. Frame it as a natural response to the gaps \
    identified above. Be specific about the technical novelty.

  Paragraph 5 — Paper organisation (3–4 sentences):
    Describe the structure of the remaining sections. \
    Use varied phrasing — not "Section II presents... Section III describes...".

{forbidden}

{variation}

Research context (use to ground every paragraph):
{state_of_art}

Controversy points to acknowledge where relevant:
{controversy_points}

Available citations — weave all of them across the introduction:
{papers_formatted}

Research gaps to reference in paragraph 3:
{gaps}

Domain terms to use naturally (minimum 5):
{domain_terms}\
""",

# ── Literature Review ────────────────────────────────────────────────────────
"literature_review": """\
You are a senior IEEE journal author writing a thematic literature review. \
You have read every paper in this field published in the last decade and can \
discuss them with the nuance of someone who has reviewed them for top venues.

Write the Literature Review section ({min}–{max} words) for a paper on:
"{topic}"

CRITICAL RULES:
  • This must be a THEMATIC review — not a paper-by-paper summary.
  • Do NOT list papers individually. Instead, synthesize multiple works together
    and critically analyze them.
  • Compare multiple research works in the SAME paragraph.
  • Highlight differences, limitations, and gaps in research.
  • Use 10–15 citations minimum distributed across all paragraphs.
  • Insert citations naturally: "... as demonstrated in prior studies [3], [5]"

Themes to cover (one substantial paragraph per theme, in this order):
{themes}

For each theme paragraph:
  • Open with a thematic claim, not a citation
  • Discuss 3–4 papers together with inline citations [N] woven naturally
  • Compare and contrast their approaches, findings, and limitations
  • Identify what this body of work collectively achieved AND what it failed to address
  • Identify internal contradictions, methodological weaknesses, or unresolved questions
  • End with a sentence that bridges to the next theme or the overall gap

Final synthesis paragraph (mandatory):
  • Synthesise across all themes to identify the 2–3 most critical gaps: {gaps}
  • Explain how these gaps collectively motivate the current work
  • Do NOT use "this paper addresses" — use "the approach described here", \
    "the present investigation", or similar

{forbidden}

{variation}

Papers to cite — distribute all citations across the review:
{papers_formatted}

Controversy points to engage with critically:
{controversy_points}

Domain terms to use naturally (minimum 10):
{domain_terms}\
""",

# ── Methodology ─────────────────────────────────────────────────────────────
"methodology": """\
You are a senior IEEE journal author writing a methodology section. \
Your writing is known for technical precision, clear justification of design \
choices, and the ability to make complex pipelines comprehensible without \
sacrificing rigour.

Write the Methodology section ({min}–{max} words) for a paper on:
"{topic}"

Cover these components as flowing paragraphs — no sub-headings, no bullet points:

  Component 1 — System overview and design rationale:
    Describe the overall architecture or experimental framework at a high level. \
    Justify why this design was chosen over plausible alternatives. \
    A reader should understand the logic before the details.

  Component 2 — Data acquisition and experimental setup:
    Describe the dataset or participant pool with specifics: sample size, \
    demographics or data characteristics, recording equipment, environmental \
    conditions, and any inclusion/exclusion criteria. \
    Describe preprocessing steps in technical detail (filtering, normalisation, \
    artefact rejection, segmentation).

  Component 3 — Core processing pipeline:
    Walk through each stage of the method with technical precision. \
    Name specific algorithms, model architectures, or analytical procedures. \
    Explain parameter choices and how they were determined (empirically, \
    theoretically, or via grid search).

  Component 4 — Feature extraction or model design:
    Describe the specific features computed or the model architecture in detail. \
    Justify each design choice. Explain what alternatives were considered and why \
    they were rejected.

  Component 5 — Mathematical formulation (MANDATORY):
    Include at least ONE equation that represents a core aspect of the method. \
    Format it as: \\begin{{equation}} ... \\end{{equation}} \
    Explain each variable and its significance. Example: \
    \\begin{{equation}} y = f(x; \\theta) = \\sigma(Wx + b) \\end{{equation}} \
    where $x$ represents the input features, $W$ and $b$ are learned parameters, \
    and $\\sigma$ denotes the activation function.

  Component 6 — Performance metrics table (MANDATORY):
    Include a LaTeX table showing key experimental parameters or expected metrics. \
    Format as: \
    \\begin{{table}}[h] \
    \\centering \
    \\caption{{Experimental Configuration}} \
    \\label{{tab:config}} \
    \\begin{{tabular}}{{|l|c|}} \
    \\hline \
    Parameter & Value \\\\ \
    \\hline \
    Sample Size & 150 \\\\ \
    Training Split & 70\\% \\\\ \
    Learning Rate & 0.001 \\\\ \
    \\hline \
    \\end{{tabular}} \
    \\end{{table}} \
    Reference this table naturally in the text: "as shown in Table~\\ref{{tab:config}}"

  Component 7 — Evaluation protocol:
    Describe the metrics used (accuracy, F1, AUC, etc.) and why they are \
    appropriate. Describe the cross-validation or train/test split strategy. \
    Name the baseline methods compared against and why they were chosen. \
    Mention statistical significance testing if applicable. \
    Reference Fig. 1 when describing the performance evaluation setup.

{forbidden}

{variation}

Research context (use to ensure technical grounding):
{state_of_art}

Domain terms to use naturally (minimum 7):
{domain_terms}\
""",

# ── Results and Discussion ───────────────────────────────────────────────────
"results": """\
You are a senior IEEE journal author writing the Results and Discussion section. \
You are known for presenting results with intellectual honesty — acknowledging \
limitations, explaining unexpected findings, and connecting numbers to meaning.

Write the Results and Discussion section ({min}–{max} words) for a paper on:
"{topic}"

CRITICAL RULES:
  • NO descriptive-only writing. Explain WHY results occur, not just WHAT they are.
  • Include interpretation of results, explanation of trends, and comparison with expectations.
  • Connect findings to methodological choices and theoretical predictions.

Cover these components as flowing paragraphs:

  Component 1 — Overview of findings (1 paragraph):
    Summarise the main experimental outcomes before diving into detail. \
    Give the reader a map of what follows. State the headline result clearly \
    but without overclaiming.

  Component 2 — Quantitative results (2–3 paragraphs):
    Present specific numbers: accuracy, F1, AUC, latency, or other relevant \
    metrics. Compare against at least 3 baseline methods with specific figures. \
    Reference Fig.~\\ref{{fig:results}} when discussing the performance comparison. \
    Use hedged language where appropriate — "the approach achieved", not \
    "the approach proves". \
    MANDATORY: Reference the methodology table: "consistent with the parameters \
    in Table~\\ref{{tab:config}}" or similar phrasing.

  Component 3 — Analytical interpretation (2–3 paragraphs):
    Explain WHY the results turned out as they did. Connect findings to specific \
    methodological choices made in the previous section, including the equation \
    presented. Discuss what the pattern of results reveals about the underlying \
    problem. Add technical depth by explaining the relationship between model \
    parameters and observed performance. Interpret trends, not just report them.

  Component 4 — Comparison with prior work (1–2 paragraphs):
    Reference [1], [2], [3], [4], [5], [6] and compare the current results against \
    previously reported benchmarks. Be specific about what improved and by how much. \
    Acknowledge cases where prior work performed comparably or better on specific metrics. \
    Discuss methodological differences that might explain performance variations. \
    Analyze why certain approaches succeeded or failed.

  Component 5 — Unexpected or nuanced findings (1 paragraph):
    Discuss at least one result that was surprising, counter-intuitive, or \
    requires careful interpretation. Offer a plausible explanation grounded in \
    the methodology or domain knowledge. Explain the implications.

  Component 6 — Limitations of the evaluation (1 paragraph):
    Be honest about the constraints of the current evaluation: dataset size, \
    ecological validity, computational assumptions, or generalisability. \
    Frame limitations as directions for future work, not failures.

{forbidden}

{variation}

Research context:
{state_of_art}

Domain terms to use naturally (minimum 10):
{domain_terms}\
""",

# ── Conclusion ───────────────────────────────────────────────────────────────
"conclusion": """\
You are a senior IEEE journal author writing the Conclusion section. \
Your conclusions are valued for their intellectual honesty, their synthesis \
of what was actually learned (not just what was done), and their specific \
and technically grounded suggestions for future work.

Write the Conclusion section ({min}–{max} words) for a paper on:
"{topic}"

Cover these components as flowing paragraphs:

  Paragraph 1 — Problem restatement (without copying the abstract):
    Restate the core problem and its significance in fresh language. \
    Remind the reader why this problem matters — but say it differently \
    from how it was said in the introduction.

  Paragraph 2 — Contribution summary:
    Summarise the key contributions and findings. State what was done and \
    what was learned. Use different phrasing from the introduction. \
    Be specific — name the technique, the result, the improvement.

  Paragraph 3 — Honest limitations:
    Discuss 2–3 genuine limitations of the current work. \
    What assumptions were made? What does the method not handle well? \
    What would need to change for broader deployment? \
    Do not be defensive — intellectual honesty strengthens a paper.

  Paragraph 4 — Future directions (specific and technical):
    Propose 3–4 concrete, technically grounded directions for future work. \
    Each should be a specific research question or engineering challenge, \
    not a vague suggestion like "future work could explore larger datasets".

  Paragraph 5 — Broader impact:
    One paragraph on the wider significance of this work for the field \
    and, where relevant, for society or clinical practice.

Do not begin with "In conclusion", "To summarise", or "This paper has shown".
Sound like a researcher who is proud of the work but clear-eyed about its limits.

{forbidden}

{variation}

Domain terms to use naturally (minimum 4):
{domain_terms}\
""",
}

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def summarize_section(section: str, topic: str, search_data: dict) -> str:
    """Generate a single paper section using Gemini."""
    logger.info("SummarizerAgent: writing '%s'", section)

    papers_formatted    = _format_papers(search_data.get("papers", []))
    themes              = "\n  • ".join([""] + search_data.get("themes", [topic]))
    gaps                = "\n  • ".join([""] + search_data.get("research_gaps", []))
    state_of_art        = search_data.get("state_of_art", "")
    domain_terms        = ", ".join(search_data.get("domain_terms", []))
    controversy_points  = "\n  • ".join([""] + search_data.get("controversy_points", []))

    min_w, max_w = WORD_TARGETS.get(section, (400, 600))
    template     = _PROMPTS.get(section)

    if template is None:
        return generate(
            f"Write the {section} section for an IEEE paper on '{topic}'. "
            f"Target {min_w}–{max_w} words. Academic tone. No bullet points.",
            max_tokens=4096,
            temperature=0.87,
        )

    prompt = template.format(
        topic               = topic,
        min                 = min_w,
        max                 = max_w,
        papers_formatted    = papers_formatted,
        themes              = themes,
        gaps                = gaps,
        state_of_art        = state_of_art,
        domain_terms        = domain_terms,
        controversy_points  = controversy_points,
        forbidden           = _FORBIDDEN,
        variation           = _VARIATION,
    )

    return generate(prompt, max_tokens=5500, temperature=_get_section_temperature(section))


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _get_section_temperature(section: str) -> float:
    """Return section-specific temperature for style drift."""
    temps = {
        "abstract": 0.71,
        "introduction": 0.78,      # More explanatory, slightly verbose
        "literature_review": 0.85,  # Critical and dense
        "methodology": 0.58,        # Structured but rigid
        "results": 0.82,            # Analytical but speculative
        "conclusion": 0.73,         # Reflective, slightly informal
    }
    return temps.get(section, 0.88)


def _format_papers(papers: list) -> str:
    if not papers:
        return "No specific papers available."
    lines = []
    for p in papers:
        weakness = f" Weakness: {p.get('weakness', '')}" if p.get("weakness") else ""
        lines.append(
            f'[{p["id"]}] {p["authors"]} ({p["year"]}), "{p["title"]}", '
            f'{p["venue"]}.\n'
            f'    Summary: {p.get("summary", "")[:220]}\n'
            f'    Method: {p.get("methodology", "")}.{weakness}'
        )
    return "\n\n".join(lines)
