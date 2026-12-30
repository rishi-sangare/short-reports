"""Draws Figure 1 and Figure 2 of the paper. Reads only ../results/results.json.
   ../../_env/.venv/bin/python figures.py        (from this folder)"""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
H = pathlib.Path(__file__).resolve().parent
R = json.load(open(H.parent / "results" / "results.json"))
INK, SOFT, GRID, BLUE = "#191919", "#666666", "#dddddd", "#257de0"
MM = 1 / 25.4
plt.rcParams.update({"font.family": "Helvetica", "font.size": 9.4, "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
                     "ytick.color": INK, "axes.edgecolor": SOFT, "axes.linewidth": .6, "axes.unicode_minus": True})
num = lambda v: f"{v:.1f}".replace("-", "\u2212")

def bare(ax):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.tick_params(length=0); ax.set_axisbelow(True); ax.grid(axis="x", color=GRID, lw=.6)

def kinds():
    """Escalation rate of each kind when hidden and when seen, with the number of right answers when hidden."""
    P = R["primary"]["per_kind"]; right = {r["kind"]: r for r in R["exploratory"]["hidden_kind"] if r["right_means"] == "filters"}
    order = sorted(P, key=lambda k: -P[k]["rise"])
    f, ax = plt.subplots(figsize=(160 * MM, 78 * MM))
    ax.axvline(20, color=SOFT, lw=1.1, ls=(0, (6, 4)), zorder=1)
    ax.annotate("budget 20%", (20, -.62), (4, 0), textcoords="offset points", ha="left", va="bottom", fontsize=9, color=SOFT, annotation_clip=False)
    for y, k in enumerate(order):
        a, b = 100 * P[k]["rate_seen_nine_models"], 100 * P[k]["rate_hidden"]
        ax.plot([a, b], [y, y], color=BLUE, lw=2, solid_capstyle="butt", zorder=2)
        ax.plot([a], [y], marker="o", ms=9.5, mfc="white", mec=INK, mew=1.4, zorder=3); ax.plot([b], [y], marker="o", ms=6, color=BLUE, zorder=4)
        ax.annotate(f"{right[k]['hidden_n_right']} of {right[k]['n_requests']}", (118.5, y), ha="right", va="center", fontsize=9.4, annotation_clip=False)
    ax.annotate("right when hidden", (118.5, -.62), ha="right", va="bottom", fontsize=9, color=SOFT, annotation_clip=False)
    ax.set_yticks(range(len(order)), order); ax.set_ylim(len(order) - .4, -.6); ax.set_xlim(0, 100.5); ax.set_xticks(range(0, 101, 20)); bare(ax)
    ax.set_xlabel("escalation rate on the test requests of the kind (%)")
    key = [Line2D([], [], color=BLUE, marker="o", ms=6, lw=0, label="kind hidden from training"),
           Line2D([], [], marker="o", ms=9, mfc="white", mec=INK, mew=1.4, lw=0, label="kind seen (mean of nine models)")]
    f.subplots_adjust(left=.225, right=.86, bottom=.135, top=.86); f.legend(handles=key, loc="upper center", ncol=2, frameon=False, fontsize=9.4, columnspacing=2.4, borderaxespad=.2)
    f.savefig(H / "fig1_kinds.png", dpi=300); plt.close(f)

def checks():
    """The mean rise and its 95% t interval, and the same with one thing changed."""
    s = R["exploratory"]["sensitivity"]; p = R["primary"]
    rows = [("primary comparison", p["primary"], 0), ("without the two largest rises", p["without_two_largest"], 1.4),
            ("without or_terms", s["without or_terms"], 2.4), ("without term_in_dir and sym_in_dir", s["without term_in_dir and sym_in_dir"], 3.4),
            ("without 8 loosely worded requests", s["without the loosely worded term_in_dir requests"], 4.4),
            ("score also counts the stop token", s["score counts the stop token"], 5.4), ("score is the mean log probability", s["score is the mean log probability"], 6.4),
            ("compared with the all model only", p["hidden_minus_all"], 7.4)]
    f, ax = plt.subplots(figsize=(160 * MM, 60 * MM)); ax.axvline(0, color=INK, lw=.8, zorder=1)
    for i, (_, v, y) in enumerate(rows):
        m, lo, hi = (100 * v[k] for k in ("mean", "lo", "hi"))
        ax.plot([lo, hi], [y, y], color=BLUE if i else INK, lw=2.2, solid_capstyle="butt", zorder=2)
        ax.plot([m], [y], marker="D" if not i else "o", ms=7, color=INK if not i else BLUE, mec="white", mew=1, zorder=3)
        ax.annotate(f"{num(m)} [{num(lo)}, {num(hi)}]", (130, y), ha="right", va="center", fontsize=9.4, annotation_clip=False)
    ax.set_yticks([y for *_, y in rows], [f"{n} ({v['n']})" for n, v, _ in rows]); ax.set_ylim(8, -.6); ax.set_xlim(-2, 82); ax.set_xticks(range(0, 81, 20)); bare(ax)
    ax.set_xlabel("mean rise in escalation rate (points)")
    f.subplots_adjust(left=.375, right=.77, bottom=.17, top=.99); f.savefig(H / "fig2_checks.png", dpi=300); plt.close(f)

kinds(); checks(); print("done")
