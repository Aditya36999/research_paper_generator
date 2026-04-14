"""
main.py — FastAPI application entry point.

Endpoints:
  GET /                        — API info
  GET /health                  — health check
  GET /generate-paper?topic=…  — run full pipeline, return file info
  GET /download/{filename}     — download a generated file
  GET /papers                  — list all generated papers
"""

import logging
import os
import traceback

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.pipeline.orchestrator import generate_research_paper

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="IEEE Research Paper Generator",
    description="Multi-agent system that generates full IEEE journal papers from a topic.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

static_dir = os.path.abspath(settings.PDF_OUTPUT_DIR)
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", tags=["Info"])
def root():
    return {
        "service": "IEEE Research Paper Generator",
        "version": "2.0.0",
        "usage":   "GET /generate-paper?topic=YOUR_TOPIC",
        "docs":    "/docs",
    }


@app.get("/health", tags=["Info"])
def health():
    return {"status": "ok"}


@app.get("/generate-paper", tags=["Pipeline"])
def generate_paper(
    topic: str = Query(..., min_length=5, description="Research topic for the paper"),
):
    """
    Run the full 8-step pipeline and return the generated file names.
    This endpoint may take 3–8 minutes depending on Gemini response times.
    """
    logger.info("Received request — topic: %s", topic)
    try:
        result = generate_research_paper(topic.strip())
        return result
    except Exception as exc:
        logger.error("Pipeline error:\n%s", traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/download/{filename}", tags=["Files"])
def download_file(filename: str):
    """Download a generated PDF or .tex file by filename."""
    # Prevent path traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    file_path = os.path.join(static_dir, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"File not found: {filename}")

    if filename.endswith(".pdf"):
        media_type = "application/pdf"
    elif filename.endswith(".tex"):
        media_type = "text/plain"
    else:
        media_type = "application/octet-stream"

    return FileResponse(file_path, media_type=media_type, filename=filename)


@app.get("/papers", tags=["Files"])
def list_papers():
    """List all generated papers in the output directory."""
    files = []
    for fname in sorted(os.listdir(static_dir), reverse=True):
        if fname.endswith((".pdf", ".tex")):
            fpath = os.path.join(static_dir, fname)
            files.append({
                "filename":  fname,
                "size_kb":   round(os.path.getsize(fpath) / 1024, 1),
                "download":  f"/download/{fname}",
            })
    return {"count": len(files), "files": files}
