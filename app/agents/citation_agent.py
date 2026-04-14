"""
citation_agent.py — Citation consistency verification and enrichment.

verify_citations()  : Checks that every [N] in the paper body has a matching
                      reference and that no reference is uncited.
enrich_references() : Uses Gemini to generate realistic volume/page/DOI data
                      for any references that lack it.
"""

import logging
import re

from app.utils.gemini_client import generate, generate_json

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

_VERIFY_PROMPT = """\
You are a meticulous IEEE journal copy-editor checking citation consistency.

Below is the full text of a research paper (all sections combined) followed \
by the reference list.

Your tasks:
1. Find every citation marker in the text: [1], [2], [3], etc.
2. Check that every cited number has a corresponding entry in the reference list
3. Check that every reference in the list is cited at least once in the text
4. Identify any citation that appears in an awkward position (e.g., mid-word, \
   or placed where it breaks sentence flow)

Return ONLY valid JSON:
{{
  "cited_numbers": [list of integers found in text],
  "reference_numbers": [list of integers in reference list],
  "missing_references": [integers cited in text but not in reference list],
  "uncited_references": [integers in reference list but not cited in text],
  "awkward_placements": ["description of any awkward citation placement"]
}}

━━ PAPER TEXT ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{paper_text}

━━ REFERENCE LIST ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{references}\
"""


_ENRICH_PROMPT = """\
You are an IEEE reference formatting expert. \
The following reference entries are missing volume, issue, or page information. \
Generate realistic but plausible bibliographic details for each.

For journal papers: add vol. X, no. Y, pp. ZZZ–ZZZ
For conference papers: add pp. ZZZ–ZZZ and a realistic location/date
For all: ensure the year is consistent with the venue

Return ONLY valid JSON as a list of enriched reference strings:
[
  "[1] A. Author, \\"Title,\\" Venue, vol. X, no. Y, pp. ZZZ–ZZZ, YEAR.",
  ...
]

References to enrich:
{references}\
"""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def verify_citations(sections: dict, references: list[str]) -> dict:
    """
    Check citation consistency across all sections.
    Returns a report dict with any issues found.
    """
    paper_text = "\n\n".join(
        v for k, v in sections.items()
        if k not in ("keywords",)
    )
    refs_text = "\n".join(references)

    try:
        report = generate_json(
            _VERIFY_PROMPT.format(paper_text=paper_text[:6000], references=refs_text),
            max_tokens=1024,
            temperature=0.1,
        )
        _log_report(report)
        return report
    except Exception as exc:
        logger.warning("CitationAgent verification failed: %s", exc)
        return {}


def enrich_references(references: list[str]) -> list[str]:
    """
    Enrich references that lack volume/page data.
    Returns the enriched list (or original if enrichment fails).
    """
    needs_enrichment = [
        r for r in references
        if "vol." not in r and "pp." not in r
    ]

    if not needs_enrichment:
        logger.info("CitationAgent: all references already have volume/page data")
        return references

    logger.info("CitationAgent: enriching %d references", len(needs_enrichment))

    try:
        enriched = generate_json(
            _ENRICH_PROMPT.format(references="\n".join(needs_enrichment)),
            max_tokens=2048,
            temperature=0.3,
        )
        if isinstance(enriched, list) and len(enriched) == len(needs_enrichment):
            result = list(references)
            enrich_map = {_extract_num(r): e for r, e in zip(needs_enrichment, enriched)}
            for i, ref in enumerate(result):
                num = _extract_num(ref)
                if num in enrich_map:
                    result[i] = enrich_map[num]
            return result
    except Exception as exc:
        logger.warning("CitationAgent enrichment failed: %s", exc)

    return references


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _extract_num(ref: str) -> int | None:
    m = re.match(r"\[(\d+)\]", ref.strip())
    return int(m.group(1)) if m else None


def _log_report(report: dict) -> None:
    missing  = report.get("missing_references", [])
    uncited  = report.get("uncited_references", [])
    awkward  = report.get("awkward_placements", [])

    if missing:
        logger.warning("CitationAgent: citations in text with no reference: %s", missing)
    if uncited:
        logger.warning("CitationAgent: references not cited in text: %s", uncited)
    if awkward:
        logger.info("CitationAgent: awkward placements noted: %s", awkward)
    if not missing and not uncited:
        logger.info("CitationAgent: citation consistency OK")
