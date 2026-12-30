"""Draws Figure 1 and Figure 2 of the paper. Reads only ../results/results.json.
   ../../_env/.venv/bin/python figures.py        (from this folder)"""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
H = pathlib.Path(__file__).resolve().parent
R = json.load(open(H.parent / "results" / "results.json"))["sets"]
INK, SOFT, GRID, BLUE, ORANGE = "#191919", "#555555", "#dddddd", "#257de0", "#f47230"
plt.rcParams.update({"font.family": "Helvetica", "font.size": 8.5, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.edgecolor": SOFT, "axes.linewidth": .6, "axes.unicode_minus": True, "svg.fonttype": "none"})
MM = 1 / 25.4

def bare(ax, keep=("bottom", "left")):
    for s in ("top", "right", "left", "bottom"): ax.spines[s].set_visible(s in keep)

def versions():
    """Acc@5 of named and other issues in four versions of the text, BM25."""
    f, axs = plt.subplots(1, 2, figsize=(162 * MM, 66 * MM), sharey=True)
    lab = ["nothing", "name", "name, frames,\ncopied lines", "name,\nsymbols"]
    for ax, (k, t) in zip(axs, (("loc", "Loc-Bench V1 (primary set)"), ("verified", "SWE-bench Verified (second look)"))):
        m, z = R[k]["main"]["bm25"], R[k]["secondary"]["bm25_name_and_symbols"]; x = range(4)
        named = [m["named"], m["named_deleted"], m["rest_frame_deleted"]["named"], z["named"]]
        other = [m["other"], m["other"], m["rest_frame_deleted"]["other"], z["other"]]
        named, other = [round(v * R[k]["named"]) / R[k]["named"] for v in named], [round(v * R[k]["other"]) / R[k]["other"] for v in other]      # back to the whole counts, so labels are rounded once
        for i, j in ((0, 3), (3, 4)):      # the first three versions each delete more; the fourth is a different deletion, so no line leads to it
            ax.plot(x[i:j], named[i:j], color=BLUE, lw=1.6, marker="o", ms=6.5, zorder=3); ax.plot(x[i:j], other[i:j], color=ORANGE, lw=1.6, ls=(0, (4, 2)), marker="s", ms=6, mfc="white", mew=1.6, zorder=3)
        for i in x:
            ax.annotate(f"{named[i]:.3f}", (i, named[i]), (0, 7), textcoords="offset points", ha="center", fontsize=8, bbox=dict(fc="white", ec="none", pad=.6), zorder=2)
            ax.annotate(f"{other[i]:.3f}", (i, other[i]), (0, -13.5), textcoords="offset points", ha="center", fontsize=8, bbox=dict(fc="white", ec="none", pad=.6), zorder=2)
        ax.set_title(t, fontsize=9, fontweight="bold", loc="left", pad=6); ax.set_xticks(list(x), lab, fontsize=7.8); ax.set_xlim(-.45, 3.55); ax.set_ylim(.45, .88)
        ax.set_yticks([.5, .6, .7, .8]); ax.grid(axis="y", color=GRID, lw=.6); ax.set_axisbelow(True); bare(ax, ("bottom",)); ax.tick_params(length=0); ax.set_xlabel("deleted from the issue text", fontsize=8.5)
    key = [Line2D([], [], color=BLUE, lw=1.6, marker="o", ms=5.5, label=f"named issues ({R['loc']['named']} and {R['verified']['named']})"),
           Line2D([], [], color=ORANGE, lw=1.6, ls=(0, (4, 2)), marker="s", ms=5, mfc="white", mew=1.4, label=f"other issues ({R['loc']['other']} and {R['verified']['other']})")]
    axs[0].set_ylabel("Acc@5"); f.tight_layout(pad=.4, w_pad=1.6, rect=(0, 0, 1, .91)); f.legend(handles=key, loc="upper center", ncol=2, frameon=False, fontsize=8.5, handlelength=3.2, columnspacing=3, borderaxespad=.2); f.savefig(H / "fig2_versions.png", dpi=300); plt.close(f)

def intervals():
    """The rest under five estimates or intervals, four systems. Only the planned test is filled and thick."""
    P = [("loc", "bm25", "Loc-Bench V1\nBM25 (primary)"), ("verified", "bm25", "Verified\nBM25"), ("verified", "dense", "Verified\ndense"), ("verified", "hybrid", "Verified\nhybrid")]
    rows = ["pooled, CR2", "pooled, repository bootstrap", "pooled, issue bootstrap", "inside repositories, CR2", "equal weight per repository, t"]
    f, axs = plt.subplots(1, 4, figsize=(162 * MM, 56 * MM), sharey=True, sharex=True)
    for ax, (d, s, t) in zip(axs, P):
        m = R[d]["main"][s]; r, w, e = m["rest"], m["rest_within_repo"], m["equal_weight_per_repo"]["rest"]
        V = [(r["est"], r["cr2_ci"]), (r["est"], r["repo_ci"]), (r["est"], r["issue_ci"]), (w["est"], w["cr2_ci"]), (e["est"], e["t_ci"])]
        ax.axvline(0, color=INK, lw=.8, ls=(0, (3, 2)))
        for i, (c, (lo, hi)) in enumerate(V):
            first = i == 0 and (d, s) == ("loc", "bm25"); ax.plot([lo, hi], [i, i], color=INK if first else SOFT, lw=2.4 if first else 1.3, solid_capstyle="butt", zorder=2)
            ax.plot([c], [i], marker="o", ms=6.5 if first else 5.5, color=INK, mfc=INK if first else "white", mew=1.2, zorder=3)
        ax.set_title(t, fontsize=8.5, fontweight="bold", loc="left", pad=5); ax.set_xlim(-.26, .37); ax.set_xticks([-.2, 0, .2]); ax.set_xticklabels(["\u22120.2", "0", "0.2"])
        ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True); bare(ax, ("bottom",)); ax.tick_params(axis="y", length=0); ax.set_ylim(4.6, -.6)
    axs[0].set_yticks(range(5), rows, fontsize=8.5)
    f.supxlabel("rest (gap minus effect), difference in Acc@5", fontsize=8.5, x=.64); f.tight_layout(pad=.4, w_pad=.8); f.savefig(H / "fig1_intervals.png", dpi=300); plt.close(f)

intervals(); versions(); print("done")
