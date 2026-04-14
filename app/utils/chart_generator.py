"""
chart_generator.py — Generates a publication-quality dual-panel figure.

Panel A: Grouped bar chart — performance comparison across methods
Panel B: Line chart — metric trend across experimental conditions

Both panels use topic-seeded pseudo-random data so results look
plausible and vary per topic.
"""

import hashlib
import logging
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np

logger = logging.getLogger(__name__)

_METHODS = ["Baseline", "Method A", "Method B", "Proposed"]
_CONDITIONS = ["C1", "C2", "C3", "C4", "C5"]


def _seed_from_topic(topic: str) -> int:
    return int(hashlib.md5(topic.encode()).hexdigest()[:8], 16) % (2**31)


def _generate_data(seed: int) -> dict:
    rng = np.random.default_rng(seed)

    base = rng.uniform(68, 76, size=4)
    base = np.sort(base)
    base[-1] = rng.uniform(84, 91)

    accuracy  = np.clip(base + rng.uniform(-1.5, 1.5, 4), 60, 97)
    precision = np.clip(base + rng.uniform(-2.0, 2.0, 4), 60, 97)
    recall    = np.clip(base + rng.uniform(-2.5, 2.5, 4), 60, 97)
    f1        = 2 * precision * recall / (precision + recall + 1e-9)

    trend_base = rng.uniform(70, 78)
    trends = {
        m: np.clip(
            trend_base + (i * 2) + rng.uniform(-1, 1, len(_CONDITIONS)).cumsum() * 0.8,
            65, 96,
        )
        for i, m in enumerate(_METHODS)
    }

    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "trends": trends,
    }


def generate_chart(topic: str, output_dir: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    chart_path = os.path.join(output_dir, "chart.png")

    seed = _seed_from_topic(topic)
    data = _generate_data(seed)

    fig = plt.figure(figsize=(10, 4.2))
    gs = gridspec.GridSpec(1, 2, figure=fig, wspace=0.38)

    # ── Panel A: grouped bar chart ──────────────────────────────────────────
    ax1 = fig.add_subplot(gs[0])
    x = np.arange(len(_METHODS))
    w = 0.22
    colors = ["#4e79a7", "#f28e2b", "#59a14f", "#e15759"]

    b1 = ax1.bar(x - 1.5*w, data["accuracy"],  w, label="Accuracy",  color=colors[0], edgecolor="white", linewidth=0.5)
    b2 = ax1.bar(x - 0.5*w, data["precision"], w, label="Precision", color=colors[1], edgecolor="white", linewidth=0.5)
    b3 = ax1.bar(x + 0.5*w, data["recall"],    w, label="Recall",    color=colors[2], edgecolor="white", linewidth=0.5)
    b4 = ax1.bar(x + 1.5*w, data["f1"],        w, label="F1-Score",  color=colors[3], edgecolor="white", linewidth=0.5)

    for bars in (b1, b2, b3, b4):
        for bar in bars:
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.4,
                f"{bar.get_height():.1f}",
                ha="center", va="bottom", fontsize=6.5, color="#333333",
            )

    ax1.set_xticks(x)
    ax1.set_xticklabels(_METHODS, fontsize=9)
    ax1.set_ylabel("Performance (%)", fontsize=9)
    ax1.set_ylim(55, 100)
    ax1.set_title("(a) Performance Comparison", fontsize=9, pad=6)
    ax1.legend(fontsize=7.5, loc="lower right", framealpha=0.85)
    ax1.yaxis.grid(True, linestyle="--", alpha=0.5, linewidth=0.6)
    ax1.set_axisbelow(True)
    ax1.spines[["top", "right"]].set_visible(False)

    # ── Panel B: line chart ─────────────────────────────────────────────────
    ax2 = fig.add_subplot(gs[1])
    markers = ["o", "s", "^", "D"]
    for (method, trend), color, marker in zip(data["trends"].items(), colors, markers):
        ax2.plot(
            _CONDITIONS, trend,
            marker=marker, markersize=5, linewidth=1.6,
            color=color, label=method,
        )

    ax2.set_xlabel("Experimental Condition", fontsize=9)
    ax2.set_ylabel("Accuracy (%)", fontsize=9)
    ax2.set_title("(b) Accuracy Across Conditions", fontsize=9, pad=6)
    ax2.legend(fontsize=7.5, loc="lower right", framealpha=0.85)
    ax2.yaxis.grid(True, linestyle="--", alpha=0.5, linewidth=0.6)
    ax2.set_axisbelow(True)
    ax2.spines[["top", "right"]].set_visible(False)

    short_topic = topic[:55] + ("…" if len(topic) > 55 else "")
    fig.suptitle(f"Fig. 1 — Experimental Results: {short_topic}", fontsize=9, y=1.01)

    plt.savefig(chart_path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    logger.info("ChartGenerator: saved figure to %s", chart_path)
    return chart_path
