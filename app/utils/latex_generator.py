"""
latex_generator.py — Builds a full IEEE IEEEtran .tex file.

Key design decisions:
  - Backslash is escaped FIRST to avoid double-escaping
  - Citations [N] are converted to \\cite{refN} BEFORE escaping
  - Fig. 1 references are converted to \\ref{fig:results} BEFORE escaping
  - Blank lines between paragraphs are preserved as LaTeX paragraph breaks
  - \\balance is added before the bibliography for even columns
"""

import logging
import os
import re

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# LaTeX special character escaping
# Order matters: backslash MUST be first
# ---------------------------------------------------------------------------
_ESCAPE_MAP = [
    ("\\",  r"\textbackslash{}"),
    ("&",   r"\&"),
    ("%",   r"\%"),
    ("$",   r"\$"),
    ("#",   r"\#"),
    ("_",   r"\_"),
    ("^",   r"\textasciicircum{}"),
    ("~",   r"\textasciitilde{}"),
    # Curly braces — escape AFTER backslash so \{ is not double-escaped
    ("{",   r"\{"),
    ("}",   r"\}"),
]

# Characters that should NOT be escaped inside already-converted LaTeX commands
_CITE_PLACEHOLDER = "\x00CITE\x00"
_REF_PLACEHOLDER  = "\x00REF\x00"


def _escape(text: str) -> str:
    for char, replacement in _ESCAPE_MAP:
        text = text.replace(char, replacement)
    return text


def _prepare_section(text: str) -> str:
    """
    Convert a plain-text section into LaTeX-safe content:
    1. Replace citation markers [N] with \\cite{refN}
    2. Replace Fig. 1 / Fig.~1 with \\ref{fig:results}
    3. Replace Table 1 / Table~1 with \\ref{tab:config}
    4. Preserve LaTeX equations and tables as-is
    5. Escape LaTeX special characters
    6. Preserve blank lines as paragraph breaks
    """
    if not text:
        return ""

    # Step 0: Protect LaTeX environments (equations, tables) from escaping
    protected_blocks = []
    def _protect_env(m: re.Match) -> str:
        idx = len(protected_blocks)
        protected_blocks.append(m.group(0))
        return f"\x00PROTECTED{idx}\x00"
    
    # Protect equation environments
    text = re.sub(r"\\begin\{equation\}.*?\\end\{equation\}", _protect_env, text, flags=re.DOTALL)
    # Protect table environments  
    text = re.sub(r"\\begin\{table\}.*?\\end\{table\}", _protect_env, text, flags=re.DOTALL)
    # Protect tabular environments
    text = re.sub(r"\\begin\{tabular\}.*?\\end\{tabular\}", _protect_env, text, flags=re.DOTALL)
    # Protect inline math
    text = re.sub(r"\$[^$]+\$", _protect_env, text)
    # Protect LaTeX commands
    text = re.sub(r"\\(?:caption|label|centering|hline|\\)\{[^}]*\}", _protect_env, text)

    # Step 1: protect citations before escaping
    # [1], [2,3], [1-3] → \cite{ref1}, \cite{ref2,ref3}
    def _cite_replace(m: re.Match) -> str:
        nums = re.findall(r"\d+", m.group(0))
        keys = ",".join(f"ref{n}" for n in nums)
        return f"\\cite{{{keys}}}"

    text = re.sub(r"\[\d+(?:[,\-]\d+)*\]", _cite_replace, text)

    # Step 2: protect figure references
    text = re.sub(r"Fig\.?\s*~?\s*1\b", r"Fig.~\\ref{fig:results}", text)
    text = re.sub(r"Figure\s*~?\s*1\b", r"Figure~\\ref{fig:results}", text, flags=re.IGNORECASE)
    
    # Step 3: protect table references
    text = re.sub(r"Table\s*~?\s*1\b", r"Table~\\ref{tab:config}", text, flags=re.IGNORECASE)

    # Step 4: process line by line — escape special chars, preserve blank lines
    lines = text.splitlines()
    result_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped == "":
            result_lines.append("")
        else:
            # Temporarily protect already-inserted LaTeX commands
            # by escaping only the non-command parts
            result_lines.append(_escape_line(stripped))

    result = "\n".join(result_lines)
    
    # Step 5: Restore protected blocks
    for idx, block in enumerate(protected_blocks):
        result = result.replace(f"\x00PROTECTED{idx}\x00", block)
    
    return result


def _escape_line(line: str) -> str:
    """
    Escape a single line while preserving already-inserted LaTeX commands
    (\\cite{...}, \\ref{...}, \\textbackslash{}, etc.) and protected blocks
    """
    # Split on existing LaTeX commands and protected blocks to avoid double-escaping them
    parts = re.split(r"(\\(?:cite|ref|textbackslash|textasciitilde|textasciicircum|begin|end|label|caption|centering|hline|includegraphics)\{[^}]*\}|\x00PROTECTED\d+\x00|\\\\|\&|\$)", line)
    escaped_parts = []
    for i, part in enumerate(parts):
        if i % 2 == 1 or part.startswith("\x00PROTECTED") or part in ("\\\\", "\\&", "$"):
            # This is a LaTeX command or protected block — leave it alone
            escaped_parts.append(part)
        else:
            escaped_parts.append(_escape(part))
    return "".join(escaped_parts)


def _build_bibitem(ref: str) -> str:
    """Convert '[N] Author, "Title," Venue, Year.' to a \\bibitem block."""
    m = re.match(r"\[(\d+)\]\s*(.*)", ref, re.DOTALL)
    if not m:
        return ""
    num  = m.group(1)
    body = _escape(m.group(2).strip())
    return f"\\bibitem{{ref{num}}}\n{body}\n"


# ---------------------------------------------------------------------------
# LaTeX document template
# ---------------------------------------------------------------------------
_TEMPLATE = r"""\documentclass[conference]{{IEEEtran}}
\IEEEoverridecommandlockouts
\usepackage{{cite}}
\usepackage{{amsmath,amssymb,amsfonts}}
\usepackage{{algorithmic}}
\usepackage{{graphicx}}
\usepackage{{textcomp}}
\usepackage{{xcolor}}
\usepackage{{microtype}}
\usepackage{{balance}}
\usepackage{{booktabs}}
\usepackage[T1]{{fontenc}}
\usepackage[utf8]{{inputenc}}

\setlength{{\columnsep}}{{0.2in}}
\linespread{{1.05}}

\def\BibTeX{{\rm B\kern-.05em{{\sc i\kern-.025em b}}\kern-.08em
    T\kern-.1667em\lower.7ex\hbox{{E}}\kern-.125emX}}

\begin{{document}}

\title{{{title}}}

\author{{%
  \IEEEauthorblockN{{Anonymous Author(s)}}
  \IEEEauthorblockA{{%
    \textit{{Department of Computer Science}}\\
    \textit{{Institute of Technology}}\\
    author@institute.edu
  }}
}}

\maketitle

\begin{{abstract}}
{abstract}
\end{{abstract}}

\begin{{IEEEkeywords}}
{keywords}
\end{{IEEEkeywords}}

\section{{Introduction}}
{introduction}

\section{{Literature Review}}
{literature_review}

\section{{Methodology}}
{methodology}

\section{{Results and Discussion}}
{results}

\begin{{figure}}[!t]
  \centering
  \includegraphics[width=\columnwidth]{{{chart_path}}}
  \caption{{Performance comparison of the proposed approach against
    baseline methods. Panel~(a) shows accuracy, precision, recall,
    and F1-score across methods. Panel~(b) illustrates accuracy
    variation across experimental conditions.}}
  \label{{fig:results}}
\end{{figure}}

\section{{Conclusion}}
{conclusion}

\balance

\begin{{thebibliography}}{{99}}
{bibliography}
\end{{thebibliography}}

\end{{document}}
"""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_latex(
    topic: str,
    sections: dict,
    references: list[str],
    chart_path: str,
    output_dir: str,
    filename: str,
) -> str:
    """
    Build a .tex file and write it to output_dir/filename.
    Returns the absolute path to the .tex file.
    """
    os.makedirs(output_dir, exist_ok=True)
    tex_path = os.path.join(output_dir, filename)

    # Use forward slashes for the chart path (pdflatex on Windows handles this)
    chart_abs = os.path.abspath(chart_path).replace("\\", "/")

    bib_blocks = "\n".join(_build_bibitem(r) for r in references if r.strip())

    content = _TEMPLATE.format(
        title           = _escape(topic),
        abstract        = _prepare_section(sections.get("abstract", "")),
        keywords        = sections.get("keywords", "").strip(),
        introduction    = _prepare_section(sections.get("introduction", "")),
        literature_review = _prepare_section(sections.get("literature_review", "")),
        methodology     = _prepare_section(sections.get("methodology", "")),
        chart_path      = chart_abs,
        results         = _prepare_section(sections.get("results", "")),
        conclusion      = _prepare_section(sections.get("conclusion", "")),
        bibliography    = bib_blocks,
    )

    with open(tex_path, "w", encoding="utf-8") as fh:
        fh.write(content)

    logger.info("LaTeXGenerator: wrote %s (%d bytes)", tex_path, len(content))
    return tex_path
