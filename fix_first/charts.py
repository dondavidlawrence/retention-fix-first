"""Charts for the README. Static PNGs on a light background."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .analyze import HOME_KINDS, HOME_LABELS, fix_first, group_table, turnover  # noqa: E402
from .compare import Comparison  # noqa: E402

BLUE, ORANGE = "#257de0", "#f47230"
HOME_COLORS = {"on_time": "#257de0", "late_1_2": "#9cc4f0", "late_3_plus": "#f4a261", "missed": "#d1495b"}
INK, MUTED, GRID = "#191919", "#666666", "#e5e5e5"


def _style(ax, grid_axis="x"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def home_time_chart(weekly, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharex=True)
    for ax, term in zip(axes, ["North", "South"]):
        t = group_table(weekly, term).iloc[::-1]
        tv = turnover(weekly, term)
        labels = [f"{g} ({d} drivers)" for g, d in zip(t["group"], t["drivers"])]
        left = np.zeros(len(t))
        for k in HOME_KINDS:
            vals = t[HOME_LABELS[k] + " %"].to_numpy()
            ax.barh(labels, vals, left=left, color=HOME_COLORS[k], label=HOME_LABELS[k], height=0.6)
            left += vals
        for i, (_, r) in enumerate(t.iterrows()):
            ax.text(101, i, f"{r['turnover %']}% left", va="center", fontsize=9, color=INK)
        _style(ax)
        ax.set_xlim(0, 118)
        ax.set_title(f"{term} terminal: {tv['turnover %']}% turnover", loc="left", color=INK, fontsize=11)
        ax.set_xlabel("Share of promised home times", color=INK, fontsize=9)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=4, fontsize=8, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 0.03))
    fig.suptitle("Promised vs actual home time, by route group", color=INK, fontsize=12, x=0.01, ha="left")
    fig.text(0.01, 0.005, "Simulated data. Groups under 10 drivers are not shown.", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.1, 1, 0.95))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def fix_first_chart(weekly, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.2), sharex=True)
    for ax, term in zip(axes, ["North", "South"]):
        ev = fix_first(weekly, term).evidence.iloc[::-1]
        colors = [ORANGE if i == len(ev) - 1 else "#c9c9c9" for i in range(len(ev))]
        ax.barh(ev["problem"], ev["departures beyond the without rate"], color=colors, height=0.6)
        for i, v in enumerate(ev["departures beyond the without rate"]):
            ax.text(v + 0.3, i, f"{v:.0f}", va="center", fontsize=9, color=INK)
        _style(ax)
        ax.set_title(f"{term} terminal", loc="left", color=INK, fontsize=11)
        ax.set_xlabel("Departures beyond the same groups without it", color=INK, fontsize=9)
    fig.suptitle("Similar turnover, different problem to fix first", color=INK, fontsize=12,
                 x=0.01, ha="left")
    fig.text(0.01, 0.005, "Simulated data. A link in the data, not proof of cause.", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def misses_chart(comp: Comparison, path: Path) -> None:
    m = comp.misses.iloc[::-1]
    y = np.arange(len(m))
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.barh(y + 0.2, m["rule missed"], height=0.38, color="#9a9a9a", label="Rule missed")
    ax.barh(y - 0.2, m["model missed"], height=0.38, color=BLUE, label="Model missed")
    ax.set_yticks(y, m.index)
    for i, (r, mo, tot) in enumerate(zip(m["rule missed"], m["model missed"], m["high-turnover group-periods"])):
        ax.text(max(r, mo) + 2, i, f"of {tot}", va="center", fontsize=8, color=MUTED)
    _style(ax)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    ax.set_xlabel("High-turnover group-periods each method did not flag", color=INK, fontsize=9)
    ax.set_title("On a later simulated batch, each method misses different things",
                 loc="left", color=INK, fontsize=11)
    fig.text(0.01, 0.005, "Simulated data. Same number of flags for both methods.", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)
