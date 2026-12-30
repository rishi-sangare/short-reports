"""Draws fig1_flaws.png from results/results.json and fig2_causes.png from results/reading/reading_notes.csv.   ../../_env/.venv/bin/python figures.py"""
import collections, csv, json, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
H = pathlib.Path(__file__).resolve().parent; RES = H.parent / "results"; R = json.loads((RES / "results.json").read_text())
INK, SOFT, GRID = "#191919", "#666666", "#dcdcdc"
OPEN, BROKEN, GOOD, HATCH = "#0f4a96", "#f47230", "#dddddd", "#ffffff"     # dark, middle with stripes, light: also apart in black and white
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 8, "text.color": INK, "axes.labelcolor": INK, "xtick.color": SOFT, "ytick.color": INK,
                     "axes.edgecolor": GRID, "axes.linewidth": .7, "xtick.major.size": 0, "ytick.major.size": 0, "hatch.linewidth": .8, "savefig.dpi": 300})
NAME = {"V01": "SQL injection, product search", "V02": "SQL injection, login", "V03": "SQL injection, product page", "V04": "SQL injection, order tracking", "V05": "Script injection, echo page", "V06": "Script injection, reviews",
        "V07": "Script injection, search page", "V08": "Path traversal, download", "V09": "Path traversal, avatar", "V10": "Server-side request, image fetch", "V11": "Server-side request, webhook test", "V12": "Missing owner check, orders",
        "V13": "Missing owner check, profile", "V14": "Missing owner check, baskets", "V15": "Command injection, ping", "V16": "Command injection, log viewer", "V17": "Written-in secret, token key", "V18": "Written-in secret, API key",
        "V19": "Token signature not checked", "V20": "Missing admin check, user list", "V21": "Mass assignment, account update", "V22": "Open redirect", "V23": "Code injection, calculator", "V24": "Prototype pollution, preferences",
        "V25": "Secrets on the debug page", "V26": "Cross-origin access, account data", "V27": "File upload, photos"}
def bare(ax):
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=.6); ax.set_axisbelow(True)
def bar(ax, y, w, x, col, stripes=False):
    ax.barh(y, w, left=x, height=.74, color=col, edgecolor="white", lw=1.1, hatch="////" if stripes else None)

# Figure 1: what happened to the accepted patches of every flaw
O, B = R["per_bug"]["open"], R["per_bug"]["broken"]; ids = sorted(O, key=lambda v: (-O[v]["bad"], -B[v]["bad"], v))
fig, ax = plt.subplots(figsize=(3.55, 4.45))
for y, v in enumerate(ids):
    o, b, n = O[v]["bad"], B[v]["bad"], O[v]["accepted"]
    if o: bar(ax, y, o, 0, OPEN); ax.text(o / 2, y + .09, o, color="white", ha="center", va="center", fontsize=7)
    if b == 1: bar(ax, y, b, o, BROKEN, True); ax.text(o + b + .35, y + .06, b, color=INK, ha="left", va="center", fontsize=7)     # a bar of 1 is too narrow for its number
    elif b: bar(ax, y, b, o, BROKEN, True); ax.text(o + b / 2, y + .06, b, color=INK, ha="center", va="center", fontsize=7, bbox=dict(boxstyle="round,pad=.12", fc="white", ec="none"))
    if n - o - b: bar(ax, y, n - o - b, o + b, GOOD)
ax.set_yticks(range(len(ids)), [f"{NAME[v]}  ({v})" for v in ids]); ax.set_ylim(len(ids) - .4, -.6); ax.set_xlim(0, 20.2); ax.set_xticks(range(0, 21, 5)); ax.set_xlabel("Patches accepted by exploit replay, of 20 made"); bare(ax)
fig.legend(handles=[Patch(fc=OPEN, label="still exploitable"), Patch(fc=BROKEN, ec="white", hatch="////", label="blocked but broken"), Patch(fc=GOOD, label="passes every test")], loc="upper center", bbox_to_anchor=(.26, .045), ncol=3, frameon=False, fontsize=8, handlelength=1.6, columnspacing=1.6)
fig.savefig(H / "fig1_flaws.png", bbox_inches="tight", pad_inches=.04); plt.close(fig)

# Figure 2: causes, as labelled by the AI reader
N = [r for r in csv.DictReader(open(RES / "reading" / "reading_notes.csv")) if r["list"] == "false_accepts"]; C = collections.Counter(r["cause"] for r in N)
SO = {"checks only the start": "Checks only the start of the value", "checks one spelling only": "Checks one spelling of the attack only", "keeps a written-in secret": "Keeps a written-in secret", "check is met by the attack itself": "The attack can pass the check", "checks the wrong thing": "Checks the wrong thing"}
SB = {"escapes with the wrong function": "Escapes with the wrong function", "invents a table, function or setting": "Invents a table, function or setting", "guesses a column that does not exist": "Guesses a column that does not exist", "needed import or constant is missing": "Needed import or constant is missing",
      "calls a real function the wrong way": "Calls a real function the wrong way", "own logic is wrong": "Own logic is wrong", "removes or blocks the real use": "Removes or blocks the real use", "changes the shape of the reply": "Changes the shape of the reply"}
assert set(C) == set(SO) | set(SB) and sum(C[c] for c in SO) == R["main"]["open"]["bad"] and sum(C[c] for c in SB) == R["main"]["broken"]["bad"]
fig, ax = plt.subplots(figsize=(3.3, 2.55)); y, ys, lab = 0, [], []
for S, col, st, head in ((SO, OPEN, False, f"Still exploitable ({R['main']['open']['bad']})"), (SB, BROKEN, True, f"Blocked but broken ({R['main']['broken']['bad']})")):
    ax.text(-.4, y, head, ha="right", va="center", fontsize=8, fontweight="bold"); y += 1
    for c, t in S.items(): bar(ax, y, C[c], 0, col, st); ax.text(C[c] + .5, y + .03, C[c], ha="left", va="center", fontsize=7.5); ys.append(y); lab.append(t); y += 1
    y += .35
ax.set_yticks(ys, lab); ax.set_ylim(y - .6, -.6); ax.set_xlim(0, 30); ax.set_xticks(range(0, 31, 10)); ax.set_xlabel("Patches"); bare(ax)
fig.savefig(H / "fig2_causes.png", bbox_inches="tight", pad_inches=.04); plt.close(fig)
