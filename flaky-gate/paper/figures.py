"""Draws fig1_runs.png and fig2_temperature0.png from results.json only.   ../../_env/.venv/bin/python figures.py"""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
H = pathlib.Path(__file__).resolve().parent; R = json.load(open(H.parent / "results.json"))
INK, SOFT, GRID, BLUE, ORANGE = "#191919", "#666666", "#dcdcdc", "#257de0", "#f47230"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 8, "text.color": INK, "axes.labelcolor": INK, "xtick.color": SOFT, "ytick.color": INK,
                     "axes.edgecolor": GRID, "axes.linewidth": .7, "xtick.major.size": 0, "ytick.major.size": 0, "hatch.linewidth": .6, "savefig.dpi": 300, "axes.unicode_minus": True})
WHAT = {"order-2": "intents alphabetical", "order-5": "intents random", "order-6": "intents random", "block-1": "catalog reversed", "block-2": "catalog alphabetical", "block-6": "examples first",
        "word-1": "opening reworded", "word-3": "question, help reworded", "word-4": "yes, no, stop reworded", "layout-1": "other bullets", "layout-3": "quotes removed", "layout-4": "blank lines",
        "bad-rule-1": "\"not a yes\" rule deleted", "bad-merge-1": "opt-out merged", "bad-examples-1": "examples deleted", "bad-catalog-1": "catalog deleted"}
name = lambda v: f"{WHAT[v]}  ({v})"
pts = lambda x: round(100 * x)
def bare(ax):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True)

# Figure 1: conversations passed in every full run of block A
X = R["A"]["exploratory"]; edits, bad = list(X["score_edits"]), ["bad-merge-1", "bad-examples-1", "bad-rule-1", "bad-catalog-1"]
rows = [("unchanged prompt  (base)", [pts(s) for s in X["score_base_runs"]], "o", INK)] + [(name(v), [pts(s) for s in X["score_edits"][v]], "o", BLUE) for v in edits] + [(name(v), [pts(X["regressions"][v]["score"][0])], "D", ORANGE) for v in bad]
fig, ax = plt.subplots(figsize=(3.72, 3.25)); y, ys = 0, []
for i, (lab, sc, mk, col) in enumerate(rows):
    if i in (1, 13): y += .55
    seen = {}
    for s in sc:                                         # equal scores in one row are drawn side by side
        k, n = seen.get(s, 0), sc.count(s); seen[s] = k + 1
        ax.plot(s + (k - (n - 1) / 2) * .22, y, mk, ms=4.8 if mk == "o" else 4.6, mfc=col if col != BLUE else "white", mec=col, mew=1.2, zorder=3)
    ys.append(y); y += 1
mean = 100 * X["score_base"]; ax.axvline(mean, color=SOFT, lw=1.2, ls=(0, (6, 4)), zorder=1); ax.text(mean + .1, -1, f"mean of the unchanged prompt, {mean:.1f}", color=SOFT, ha="center", va="bottom", fontsize=7.5)
ax.text(83.25, 0, "base run 3", ha="left", va="center", fontsize=7.5, color=INK)
ax.set_yticks(ys, [r[0] for r in rows]); ax.set_ylim(y - .4, -.75); ax.set_xlim(80.7, 91.7); ax.set_xticks(range(81, 92)); ax.set_xlabel("Conversations passed, of 100 (axis starts at 81)"); bare(ax)
ax.legend(handles=[Line2D([], [], marker="o", ls="", ms=4.8, mfc=INK, mec=INK, label="unchanged prompt, 6 runs"), Line2D([], [], marker="o", ls="", ms=4.8, mfc="white", mec=BLUE, mew=1.2, label="edit meant to keep the meaning, 2 runs"),
                   Line2D([], [], marker="D", ls="", ms=4.6, mfc=ORANGE, mec=ORANGE, label="planted regression, 1 run")], loc="upper center", bbox_to_anchor=(.22, -.12), ncol=3, frameon=False, fontsize=7.5, handletextpad=.2, columnspacing=1.2)
fig.savefig(H / "fig1_runs.png", bbox_inches="tight", pad_inches=.04); plt.close(fig)

# Figure 2: lost and gained at temperature 0
fig, axs = plt.subplots(1, 2, figsize=(5.0, 2.45), gridspec_kw={"width_ratios": [14.5, 41], "wspace": .5})
for ax, blk, title in zip(axs, ("B_and_D", "C"), ("7B, base passes 92", "3B, base passes 71")):
    V = R[blk]["versions"]; assert title.endswith(str(pts(R[blk]["score_base"])))
    order = sorted(V, key=lambda v: (V[v]["gained"] - V[v]["lost"], -V[v]["lost"]))
    for i, v in enumerate(order):
        d = V[v]; reg = d["group"] == "regression"; col = ORANGE if reg else BLUE
        ax.barh(i, -d["lost"], height=.62, color=col, zorder=2, hatch="////" if reg else None, edgecolor="white", lw=0)
        ax.barh(i, d["gained"], height=.62, facecolor="white", edgecolor=col, lw=1.1, zorder=2)
        ax.plot(d["gained"] - d["lost"], i, "o", ms=4, mfc=INK, mec="white", mew=1, zorder=4)
    ax.axvline(0, color=INK, lw=.8, zorder=3); ax.set_yticks(range(len(order)), order); ax.invert_yaxis(); bare(ax)
    ax.set_title(title, fontsize=9, loc="left", fontweight="bold"); ax.set_xlabel("Conversations, of 100")
axs[0].set_xlim(-11, 3.5); axs[0].set_xticks([-10, -5, 0], ["−10", "−5", "0"]); axs[1].set_xlim(-28, 13); axs[1].set_xticks([-25, -20, -15, -10, -5, 0, 5, 10], ["−25", "−20", "−15", "−10", "−5", "0", "+5", "+10"])
fig.legend(handles=[Patch(fc=BLUE, label="lost, edit"), Patch(fc=ORANGE, hatch="////", ec="white", lw=0, label="lost, planted regression"), Patch(fc="white", ec=SOFT, label="gained"), Line2D([], [], marker="o", ls="", ms=4, mfc=INK, mec="white", label="net change")],
           loc="lower center", bbox_to_anchor=(.45, -.13), ncol=4, frameon=False, fontsize=7.5, columnspacing=1.6)
fig.savefig(H / "fig2_temperature0.png", bbox_inches="tight", pad_inches=.04); plt.close(fig)
