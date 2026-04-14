"""
search_agent.py — Simulates academic literature discovery.

Produces rich structured data consumed by all downstream agents:
  papers, themes, gaps, state_of_art, domain_terms,
  writing_angles, controversy_points.
"""

import logging

from app.utils.gemini_client import generate_json

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

_SEARCH_PROMPT = """\
You are a tenured professor and prolific IEEE author with 20+ years of research experience \
in the domain described below. You have an encyclopaedic knowledge of the literature and \
can recall specific papers, their methodologies, and their limitations with precision.

Your task: simulate the process of conducting a thorough literature survey for the topic below. \
Produce output that a PhD student could use directly to write a high-quality IEEE journal paper.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TOPIC: {topic}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Generate exactly 10 papers. For each paper:

  id           — integer 1 to 10
  title        — specific, descriptive title (not generic). Must sound like a real IEEE paper.
  authors      — 2 to 4 authors in "F. Surname, G. Surname" format
  venue        — full name of a real IEEE/Springer/Elsevier/ACM journal or conference
  year         — integer between 2017 and 2024
  summary      — 5 to 6 sentences. Be technically precise: describe the exact problem addressed,
                 the dataset or experimental setup, the core algorithm or model, key numerical
                 results (accuracy, F1, latency, etc.), and one specific limitation.
  methodology  — the primary technical approach in 8–15 words (e.g., "bidirectional LSTM with
                 attention mechanism trained on EEG spectral features")
  contribution — one sentence stating the single most novel contribution of this paper
  weakness     — one sentence on the most significant limitation or gap left unaddressed

Also generate:

  research_gaps    — list of exactly 6 specific, technically grounded open problems.
                     Each gap must be a complete sentence, not a noun phrase.
  themes           — list of exactly 5 thematic clusters that organise the literature.
                     Each theme is a 3–6 word noun phrase (e.g., "Multimodal Fusion Architectures").
  state_of_art     — 4 paragraphs of academic prose describing the current state of the art.
                     Write as if for a journal survey paper. Use hedged language. No bullet points.
                     Cover: historical development, dominant approaches, recent breakthroughs,
                     and remaining open challenges.
  domain_terms     — list of exactly 12 domain-specific technical terms or acronyms used in
                     this field. Mix foundational terms with cutting-edge ones.
  writing_angles   — list of 4 distinct argumentative angles or framings a paper on this topic
                     could take (e.g., "efficiency-focused", "clinical applicability", etc.)
  controversy_points — list of 3 genuinely debated or contested issues in this research area,
                       where experts disagree. Each is one sentence.

Return ONLY valid JSON matching this schema exactly — no markdown, no explanation:
{{
  "papers": [
    {{
      "id": 1,
      "title": "...",
      "authors": "...",
      "venue": "...",
      "year": 2023,
      "summary": "...",
      "methodology": "...",
      "contribution": "...",
      "weakness": "..."
    }}
  ],
  "research_gaps": ["...", "..."],
  "themes": ["...", "..."],
  "state_of_art": "...",
  "domain_terms": ["...", "..."],
  "writing_angles": ["...", "..."],
  "controversy_points": ["...", "..."]
}}\
"""

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def search_papers(topic: str) -> dict:
    """
    Return enriched literature data for the given topic.
    Falls back gracefully on JSON parse failure.
    """
    logger.info("SearchAgent: surveying literature for '%s'", topic)
    prompt = _SEARCH_PROMPT.format(topic=topic)

    try:
        data = generate_json(prompt, max_tokens=7000, temperature=0.45)
        data = _validate(data, topic)
        logger.info(
            "SearchAgent: %d papers | %d themes | %d gaps",
            len(data["papers"]),
            len(data["themes"]),
            len(data["research_gaps"]),
        )
        return data
    except Exception as exc:
        logger.error("SearchAgent failed (%s) — using fallback", exc)
        return _fallback(topic)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _validate(data: dict, topic: str) -> dict:
    data.setdefault("papers", [])
    data.setdefault("research_gaps", ["Empirical validation on diverse real-world datasets remains limited."])
    data.setdefault("themes", [topic])
    data.setdefault("state_of_art", f"Research into {topic} has expanded considerably in recent years.")
    data.setdefault("domain_terms", [])
    data.setdefault("writing_angles", ["performance-focused"])
    data.setdefault("controversy_points", [])

    cleaned = []
    for i, p in enumerate(data["papers"], start=1):
        cleaned.append({
            "id":           p.get("id", i),
            "title":        p.get("title", f"A Study on {topic}"),
            "authors":      p.get("authors", "A. Author, B. Researcher"),
            "venue":        p.get("venue", "IEEE Transactions on Neural Systems and Rehabilitation Engineering"),
            "year":         int(p.get("year", 2021)),
            "summary":      p.get("summary", ""),
            "methodology":  p.get("methodology", ""),
            "contribution": p.get("contribution", ""),
            "weakness":     p.get("weakness", ""),
        })
    data["papers"] = cleaned[:10]
    return data


def _fallback(topic: str) -> dict:
    return {
        "papers": [
            {
                "id": i,
                "title": f"Towards Robust {topic}: A Computational Perspective — Part {i}",
                "authors": "A. Researcher, B. Scholar, C. Analyst",
                "venue": "IEEE Transactions on Biomedical Engineering",
                "year": 2019 + (i % 6),
                "summary": (
                    f"This work examines {topic} through a computational lens, "
                    "employing a multi-stage signal processing pipeline on a dataset "
                    "of 120 participants. The proposed framework achieved 84.3% classification "
                    "accuracy, outperforming three established baselines by a margin of 6–9 percentage points. "
                    "Notably, performance degraded under high-noise conditions, suggesting that "
                    "robustness to environmental variability remains an open challenge."
                ),
                "methodology": "Convolutional neural network with temporal attention and cross-validation",
                "contribution": f"Introduces a noise-robust feature extraction scheme for {topic}.",
                "weakness": "Evaluation was limited to a single controlled laboratory environment.",
            }
            for i in range(1, 9)
        ],
        "research_gaps": [
            "Existing models have not been validated on longitudinal datasets spanning multiple sessions.",
            "The computational cost of current deep learning approaches precludes real-time deployment.",
            "Cross-subject generalisation remains poorly understood and rarely benchmarked.",
            "Standardised evaluation protocols are absent, making cross-study comparisons unreliable.",
            "The interaction between cognitive load and physiological noise has not been systematically modelled.",
            "Interpretability of learned representations is rarely addressed in the literature.",
        ],
        "themes": [
            "Signal Acquisition and Preprocessing",
            "Deep Learning for Physiological Data",
            "Multimodal Sensor Fusion",
            "Real-Time Classification Systems",
            "Clinical and Ecological Validity",
        ],
        "state_of_art": (
            f"The study of {topic} has undergone a substantial transformation over the past decade, "
            "driven largely by advances in wearable sensor technology and the availability of large-scale "
            "annotated datasets. Early approaches relied predominantly on hand-crafted features derived "
            "from time-frequency decompositions, which, while interpretable, proved brittle in the face "
            "of inter-subject variability and environmental noise.\n\n"
            "The advent of deep learning fundamentally altered the methodological landscape. "
            "Convolutional and recurrent architectures demonstrated an ability to learn hierarchical "
            "representations directly from raw signals, circumventing the need for manual feature engineering. "
            "Attention mechanisms further improved performance by enabling models to focus selectively "
            "on task-relevant temporal segments.\n\n"
            "More recently, transformer-based models and self-supervised pre-training strategies have "
            "begun to show promise, particularly in low-data regimes where labelled examples are scarce. "
            "Multimodal fusion — combining physiological signals with behavioural or contextual data — "
            "has also emerged as a productive direction, yielding consistent improvements over unimodal baselines.\n\n"
            "Despite these advances, several fundamental challenges persist. "
            "Generalisation across subjects, sessions, and recording conditions remains inconsistent. "
            "The lack of standardised benchmarks complicates fair comparison between methods. "
            "Real-time deployment on resource-constrained hardware is rarely demonstrated. "
            "These gaps collectively define the frontier of current research."
        ),
        "domain_terms": [
            "electrooculography", "pupillometry", "galvanic skin response",
            "heart rate variability", "fixation duration", "saccadic velocity",
            "cognitive load", "affective computing", "biosignal processing",
            "feature extraction", "cross-subject generalisation", "temporal attention",
        ],
        "writing_angles": [
            "clinical applicability and ecological validity",
            "computational efficiency for real-time systems",
            "multimodal fusion for improved robustness",
            "interpretability and explainability of learned models",
        ],
        "controversy_points": [
            "Whether deep learning models genuinely outperform well-tuned classical methods when training data is limited remains actively debated.",
            "The extent to which laboratory findings transfer to real-world, uncontrolled environments is contested across multiple sub-fields.",
            "Researchers disagree on whether subject-independent or subject-dependent evaluation protocols better reflect practical deployment scenarios.",
        ],
    }
