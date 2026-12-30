"""Draws fig1_seeds.png from ../results.json only.   ../../_env/.venv/bin/python figures.py
Black and white on purpose: marks differ by shape and fill, never by colour. Size in the figure = size on paper."""
import json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
H = pathlib.Path(__file__).resolve().parent
R = json.loads((H.parent / "results.json").read_text()); D = R["dose_curve"]
INK, MID, PALE = "#111111", "#6b6b6b", "#dedede"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times"], "font.size": 9, "axes.edgecolor": MID, "axes.linewidth": .6,
                     "xtick.color": INK, "ytick.color": INK, "xtick.major.width": .6, "ytick.major.width": .6, "xtick.major.size": 2.5, "ytick.major.size": 2.5})
OPS = [("unseen", "All three operators"), ("or", "or"), ("notest", "-file"), ("lang", "lang:")]
mm = 1 / 25.4

def panel(ax, title, first):
    ax.set_title(title, fontsize=9, pad=4); ax.set_ylim(-4, 104); ax.set_yticks([0, 25, 50, 75, 100])
    ax.grid(axis="y", color=PALE, lw=.5); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    if first: ax.set_ylabel("Whole query right (%)")
    else: ax.tick_params(labelleft=False)

# ---------------------------------------------------------------- figure 1: the eight seeds, then the differences
fig = plt.figure(figsize=(160 * mm, 92 * mm))
top = fig.add_gridspec(1, 4, left=.075, right=.995, top=.945, bottom=.475, wspace=.12)
MARK = ["o", "s", "^", "D"]
for i, (k, name) in enumerate(OPS):
    ax = fig.add_subplot(top[i]); panel(ax, name, i == 0)
    one, spread = D["one-40"][k], D["spread-40"][k]; assert D["one-40"]["seeds"] == D["spread-40"]["seeds"] == list(range(8))
    for s in range(8):
        y = [100 * one[s], 100 * spread[s]]; again = s >= 4
        x = [(s % 4 - 1.5) * .13 + (.03 if again else -.03) + e for e in (0, 1)]      # moved sideways a little, so that no seed hides another
        ax.plot(x, y, color=INK, lw=.7, alpha=.5, zorder=2)
        ax.plot(x, y, ls="none", marker=MARK[s % 4], ms=5.2, mfc="white" if again else INK, mec=INK, mew=.9, zorder=3, clip_on=False)
    ax.set_xlim(-.36, 1.36); ax.set_xticks([0, 1], ["one frame", "spread"])
hand = [Line2D([], [], ls="none", marker=m, ms=5.2, mfc=INK, mec=INK) for m in MARK]
fig.legend(hand, ["A: seeds 0 and 4", "B: seeds 1 and 5", "C: seeds 2 and 6", "D: seeds 3 and 7"], title="Frame combination of the one-frame arm (first seed filled, second seed open)",
           title_fontsize=8.5, fontsize=8.5, ncol=4, frameon=False, loc="center", bbox_to_anchor=(.53, .365), handletextpad=.2, columnspacing=1.6)
ax = fig.add_axes([.215, .1, .775, .205])
rows = [("All three operators", R["primary"])] + [(n, R["by_operator"][k]) for k, n in OPS[1:]]
ax.axvline(0, color=INK, lw=.8); ax.axvline(100 * R["sesoi"], color=MID, lw=.8, ls=(0, (3, 2)))
for i, (n, r) in enumerate(rows):
    lo, hi = [100 * v for v in r["ci95"]]; m = 100 * r["difference"]
    ax.plot([lo, hi], [i, i], color=INK, lw=2 if i == 0 else 1.1, solid_capstyle="butt"); ax.plot(m, i, marker="o", ms=6 if i == 0 else 4.8, color=INK)
lo, hi = [100 * v for v in rows[0][1]["ci95"]]
ax.text(hi + 1, 0, f"{100 * rows[0][1]['difference']:.1f} points ({lo:.1f} to {hi:.1f})", va="center", fontsize=9)
ax.set_yticks(range(4), [n for n, _ in rows]); ax.set_ylim(3.6, -.6); ax.set_xlim(-10, 60); ax.set_xticks([0, 10, 20, 30, 40, 50, 60], ["0", "10", "20", "30", "40", "50", "60"])
ax.set_xlabel("Spread minus one frame (points, 95% t interval)", labelpad=2); ax.tick_params(axis="y", length=0)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
fig.savefig(H / "fig1_seeds.png", dpi=300); plt.close(fig)

print("fig1_seeds.png")
