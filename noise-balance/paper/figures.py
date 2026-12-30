"""Draws Figure 1 and Figure 2 of the paper. Reads only ../results.json.
   ../../_env/.venv/bin/python figures.py        (from this folder)"""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
H = pathlib.Path(__file__).resolve().parent
R = json.load(open(H.parent / "results.json"))
INK, SOFT, GRID, BLUE, BAND = "#191919", "#666666", "#dddddd", "#257de0", "#ebebeb"
MM = 1 / 25.4
plt.rcParams.update({"font.family": "Helvetica", "font.size": 9, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK, "axes.edgecolor": SOFT, "axes.linewidth": .6, "axes.unicode_minus": True})

def bare(ax, keep=("bottom",)):
    for s in ("top", "right", "left", "bottom"): ax.spines[s].set_visible(s in keep)

def blocks():
    """The 15 differences C minus B, their mean and its 95% t interval."""
    p = R["primary"]; d = p["diffs"]; lo, hi = p["ci95"]; m = p["mean"]
    f, ax = plt.subplots(figsize=(152 * MM, 62 * MM)); x = range(len(d)); xm = len(d) + .7
    ax.fill_between([-.7, xm], lo, hi, color=BAND, lw=0, zorder=0); ax.plot([-.7, xm], [m, m], color=SOFT, lw=1.1, ls=(0, (6, 4)), zorder=1); ax.axhline(0, color=INK, lw=.8, zorder=1)
    for i, v in zip(x, d):
        ax.plot([i, i], [0, v], color=BLUE, lw=2, solid_capstyle="butt", zorder=2)
        ax.plot([i], [v], marker="o", ms=7, color=BLUE, mfc=BLUE if i in R["blocks_used_split"] else "white", mew=1.6, zorder=3)
    ax.plot([xm, xm], [lo, hi], color=INK, lw=2.2, solid_capstyle="butt", zorder=3); ax.plot([xm], [m], marker="D", ms=7, color=INK, zorder=4)
    ax.annotate(f"+{m:.1f}", (xm, m), (9, 0), textcoords="offset points", va="center", fontsize=9, bbox=dict(fc="white", ec="none", pad=.8))
    ax.set_xticks([*x, xm], [str(i) for i in x] + ["mean"]); ax.set_xlim(-.7, xm + 1.3); ax.set_ylim(-4.4, 9.4)
    ax.set_yticks([-4, -2, 0, 2, 4, 6, 8]); ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True); bare(ax, ()); ax.tick_params(length=0)
    ax.set_xlabel("block"); ax.set_ylabel("C minus B, accuracy (points)")
    key = [Line2D([], [], color=BLUE, marker="o", ms=6.5, lw=0, label="block with all four sets"),
           Line2D([], [], color=BLUE, marker="o", ms=6.5, mfc="white", mew=1.6, lw=0, label="block with B and C only"),
           Line2D([], [], color=INK, marker="D", ms=6, lw=2.2, label="mean and 95% t interval")]
    f.tight_layout(pad=.4, rect=(0, 0, 1, .92)); f.legend(handles=key, loc="upper center", ncol=3, frameon=False, fontsize=9, columnspacing=2.4, borderaxespad=.2)
    f.savefig(H / "fig1_blocks.png", dpi=300); plt.close(f)

def stack(v, gap, step):
    """Offsets that keep circles of the same row apart: each one takes the first level that is free at its place."""
    last, off = [], [0] * len(v)
    for i in sorted(range(len(v)), key=lambda i: v[i]):
        k = next((k for k, x in enumerate(last) if v[i] - x >= gap), len(last))
        last[k:k + 1] = [v[i]]; off[i] = k * step
    return off

def parts():
    """C minus B on parts of the test set: every block, the mean and its 95% t interval."""
    k = R["key_secondary"]; g = k["by_judge_on_test_article"]; r = k["recall_C-B"]
    rows = [(f"judge does not return the label ({g['not_returned']['articles']})", g["not_returned"]["C-B"], 0), (f"judge returns the label ({g['returned']['articles']})", g["returned"]["C-B"], 1)]
    rows += [(f"{c} ({R['judge_on_test'][c]['articles']})", r[c], y) for c, y in (("Sci/Tech", 2.5), ("Business", 3.5), ("World", 4.5), ("Sports", 5.5))]
    f, ax = plt.subplots(figsize=(152 * MM, 78 * MM)); ax.axvline(0, color=INK, lw=.8, zorder=1)
    for _, s, y in rows:
        ax.plot(s["diffs"], [y + .04 + o for o in stack(s["diffs"], 1.0, .12)], ls="", marker="o", ms=2.9, mfc="none", mec=SOFT, mew=.8, zorder=2)
        ax.plot(s["ci95"], [y - .22] * 2, color=BLUE, lw=2.4, solid_capstyle="butt", zorder=3); ax.plot([s["mean"]] * 2, [y - .37, y - .07], color=INK, lw=2.2, solid_capstyle="butt", zorder=4)
        ax.annotate(f"{s['mean']:+.1f}".replace("-", "\u2212"), (46, y), va="center", ha="right", fontsize=9, annotation_clip=False)
    ax.set_yticks([y for *_, y in rows], [n for n, *_ in rows]); ax.set_ylim(6.6, -.6); ax.set_xlim(-22, 40); ax.set_xticks([-20, -10, 0, 10, 20, 30, 40])
    ax.annotate("mean", (46, -.55), va="bottom", ha="right", fontsize=9, color=SOFT, annotation_clip=False)
    ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True); bare(ax); ax.tick_params(length=0); ax.set_xlabel("C minus B, accuracy on this part of the test set (points)")
    key = [Line2D([], [], ls="", marker="o", ms=2.9, mfc="none", mec=SOFT, mew=.8, label="one block"), Line2D([], [], color=BLUE, marker="|", ms=8, mec=INK, mew=2.2, lw=2.4, label="mean and 95% t interval")]
    f.tight_layout(pad=.4, rect=(0, 0, 1, .92)); f.legend(handles=key, loc="upper center", ncol=2, frameon=False, fontsize=9, columnspacing=2.4, borderaxespad=.2)
    f.savefig(H / "fig2_parts.png", dpi=300); plt.close(f)

blocks(); parts(); print("done")
