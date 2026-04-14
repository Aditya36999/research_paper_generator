"""
orchestrator.py — Enhanced 11-step IEEE paper generation pipeline with humanization.

Steps:
  1. Search Agent      — simulate literature discovery
  2. Summarizer Agent  — write all sections (long-form) with style variation
  3. Paraphraser Agent — first pass rewriting (sentence structure)
  4. Critic Agent      — humanise and remove AI patterns
  5. Paraphraser Agent — second pass rewriting (voice & word choice)
  6. Refiner Agent     — final per-section polish and flow improvement
  7. Reference Builder — construct IEEE reference list
  8. Citation Agent    — verify consistency + enrich references
  9. Chart Generator   — create dual-panel figure
  10. LaTeX Generator  — build IEEEtran .tex file
  11. LaTeX Compiler   — compile .tex → PDF
"""

import logging
import os
import uuid

from app.agents.search_agent import search_papers
from app.agents.summarizer_agent import summarize_section
from app.agents.critic_agent import critique_section
from app.agents.paraphraser_agent import paraphrase_section
from app.agents.synthesizer_agent import build_references
from app.agents.refiner_agent import refine_section
from app.agents.citation_agent import verify_citations, enrich_references
from app.utils.chart_generator import generate_chart
from app.utils.latex_generator import generate_latex
from app.utils.latex_compiler import compile_latex
from app.config import settings

logger = logging.getLogger(__name__)

SECTIONS = [
    "abstract",
    "keywords",
    "introduction",
    "literature_review",
    "methodology",
    "results",
    "conclusion",
]


def generate_research_paper(topic: str) -> dict:
    """
    Run the full pipeline for the given topic.
    Returns a dict with topic, pdf_file, tex_file, run_id.
    """
    run_id     = uuid.uuid4().hex[:8]
    output_dir = os.path.abspath(settings.PDF_OUTPUT_DIR)
    os.makedirs(output_dir, exist_ok=True)

    log = logging.getLogger(f"pipeline.{run_id}")
    log.info("═══ Starting enhanced humanization pipeline for: %s ═══", topic)

    # ── Step 1: Search Agent ────────────────────────────────────────────────
    log.info("[1/11] Search Agent — discovering literature")
    search_data = search_papers(topic)
    log.info("      Found %d papers, %d themes, %d gaps",
             len(search_data.get("papers", [])),
             len(search_data.get("themes", [])),
             len(search_data.get("research_gaps", [])))

    # ── Step 2: Summarizer Agent ────────────────────────────────────────────
    log.info("[2/11] Summarizer Agent — writing sections with style variation")
    sections: dict[str, str] = {}
    for section in SECTIONS:
        log.info("      Writing: %s", section)
        sections[section] = summarize_section(section, topic, search_data)
        log.info("      Done: %s (%d words)", section, len(sections[section].split()))

    # ── Step 3: Paraphraser Agent (Pass 1) ──────────────────────────────────
    log.info("[3/11] Paraphraser Agent — first pass (structure + imperfection injection)")
    for section in SECTIONS:
        if section not in {"keywords"}:
            log.info("      Paraphrasing: %s", section)
            sections[section] = paraphrase_section(section, sections[section], passes=3)

    # ── Step 4: Critic Agent ────────────────────────────────────────────────
    log.info("[4/11] Critic Agent — removing AI patterns")
    for section in SECTIONS:
        log.info("      Critiquing: %s", section)
        sections[section] = critique_section(section, sections[section])

    # ── Step 5: Paraphraser Agent (Pass 2) ──────────────────────────────────
    log.info("[5/11] Paraphraser Agent — second pass (style drift + perspective switching)")
    for section in SECTIONS:
        if section not in {"keywords"}:
            log.info("      Paraphrasing: %s", section)
            sections[section] = paraphrase_section(section, sections[section], passes=3)

    # ── Step 6: Refiner Agent ───────────────────────────────────────────────
    log.info("[6/11] Refiner Agent — final per-section polish and flow improvement")
    for section in SECTIONS:
        if section not in {"keywords"}:
            log.info("      Refining: %s", section)
            sections[section] = refine_section(section, sections[section])

    # ── Step 7: Build references ────────────────────────────────────────────
    log.info("[7/11] Building IEEE reference list")
    references = build_references(search_data)
    log.info("      %d references built", len(references))

    # ── Step 8: Citation Agent ──────────────────────────────────────────────
    log.info("[8/11] Citation Agent — verifying consistency + enriching references")
    verify_citations(sections, references)
    references = enrich_references(references)

    # ── Step 9: Chart Generator ─────────────────────────────────────────────
    log.info("[9/11] Chart Generator — creating figure")
    chart_path = generate_chart(topic, output_dir)

    # ── Step 10: LaTeX Generator ────────────────────────────────────────────
    log.info("[10/11] LaTeX Generator — building .tex")
    tex_filename = f"paper_{run_id}.tex"
    tex_path = generate_latex(
        topic      = topic,
        sections   = sections,
        references = references,
        chart_path = chart_path,
        output_dir = output_dir,
        filename   = tex_filename,
    )
    log.info("      Written: %s", tex_path)

    # ── Step 11: LaTeX Compiler ─────────────────────────────────────────────
    log.info("[11/11] LaTeX Compiler — compiling PDF")
    pdf_file = tex_filename  # fallback if compilation fails
    try:
        pdf_path = compile_latex(tex_path)
        pdf_file = os.path.basename(pdf_path)
        log.info("      PDF ready: %s", pdf_file)
    except RuntimeError as exc:
        log.error("      pdflatex failed — returning .tex only. Error: %s", exc)

    log.info("═══ Enhanced humanization pipeline complete. Output: %s ═══", pdf_file)

    return {
        "topic":    topic,
        "pdf_file": pdf_file,
        "tex_file": tex_filename,
        "run_id":   run_id,
    }
