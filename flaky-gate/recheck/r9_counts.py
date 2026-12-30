"""Counts kinds of values in results.json, file dates, and the spread test for the base runs."""
import datetime, os, re
import numpy as np
from scipy.stats import chi2
from common import *
R = json.loads((S / "results.json").read_text()); leaf = {}
def walk(p, v):
    if isinstance(v, dict): [walk(f"{p}/{k}", w) for k, w in v.items()]
    elif isinstance(v, list): [walk(f"{p}/{i}", w) for i, w in enumerate(v)]
    else: leaf[p] = v
walk("", R); c = lambda rx: sum(bool(re.search(rx, k)) for k in leaf)
print("leaves", len(leaf), "numbers", sum(isinstance(v, (int, float)) and not isinstance(v, bool) for v in leaf.values()), "true/false", sum(isinstance(v, bool) for v in leaf.values()), "text", sum(isinstance(v, str) for v in leaf.values()))
print("coded only after opening the study's files:", c(r"/variance/|margin_|gates_harmless_minus_reruns/.*/interval95|regressions/.*/gates/|/harmless_summary/(mean|min|max|sd|edits|largest)"))
print("labels, settings and design counts:", c(r"^/(partial|smallest)|conclusion|more_than|/A/(conversations|base_runs|edits|runs_per_edit)$|low_rerun|/pairs$|/of$|harmless_summary/edits$|/missing|blocks/D|/group$|/type$|settings"))
print("follow from other values in the file:", c(r"/change$|/rate$|harmless_summary/(mean|min|max|sd|largest|edits_with)|_rate$|rerun_sd|edit_sd|edit_var$|stands_out|score_shift|added_minus_rerun$|/ratio$"))
m = max((os.path.getmtime(S / f), f) for f in json.loads((S / "FREEZE.json").read_text())["files"]); print("latest change of a frozen file:", datetime.datetime.fromtimestamp(m[0]), m[1])
b = np.array([90, 91, 83, 89, 89, 88]); q = 5 * b.var(ddof=1) / json.loads((OUT / "extra_numbers.json").read_text())["g_gates_07"]["base_score_spread"]["sd_points_expected_from_conversations_base_only"] ** 2; print("spread of base runs, chi2 on 5:", q, chi2.sf(q, 5))
