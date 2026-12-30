# Review log

30 December 2026, before any main run. An independent reviewer listed 8 faults. Each was checked against the code and data first.

| # | Fault | Is it true? | What was done |
|---|---|---|---|
| 1 | Two easy operators at the ceiling can hide a change in the third, and the rule would then say "no difference" | Yes. The smoke file gives the reviewer's counts exactly: operator clause right on 33 of 34 `-file`, 26 of 36 `lang`, 4 of 33 `or`. | The 95% and 5% check now runs for each operator and is printed. "No difference" needs every operator that can move to have its own interval inside -10 to +10. A new outcome was added: "pooled average small, operators differ or not settled". The `or` difference stands beside the pooled one. With two operators at the ceiling and `or` gaining 14 points, the new rule said "no difference" in 0.1% of made-up experiments. |
| 2 | Seeds are not 8 independent draws; source-frame differences were counted as noise | Yes. In our own simulation with large source-frame effects the old rule found a true 10-point gain 38% of the time, the new one 81%. | Run noise now comes from the 4 pairs of repeats, with 4 degrees of freedom. The part of item noise counted twice also comes from those pairs. The rule is the interval alone. The sign-flip test is printed but not used. The bootstrap was removed, because it had the same flaw. Source-frame effects are in `tests/sim_interval.py`, and the honest power table is in the protocol. Cost: when frames do not matter, power at 10 points falls from 83% to 73%. |
| 3 | A result "by source frame" cannot be read for one operator | Yes. The frames of the three operators always rotate together. | The rotation stays, since fault 2 needs the exact repeats. The table now shows 4 frame combinations with 2 runs each. No claim about a single frame. |
| 4 | Gate 2 scored the whole query, not the operator | Yes. On `nt_U_sym_dir_repo` the smoke file has 0 of 12 exact and 12 of 12 operator clauses right. | Gate 2 uses the operator clause, with exact match beside it. It is printed right after gate 1. If all three operators are already known, the script stops. The pooled difference without a failing operator is computed. |
| 5 | Exact match also moves when other clauses change | Yes. | Exact match stays primary. Added: four kinds of answer per arm and operator, and the arm difference in operator clause right with the same interval. The conclusion says "whole query right on new frames" unless the operator clause moves too. |
| 6 | Two close papers were missing | Yes. Both records were checked, and the text of both PDFs was read. | Cited in the protocol with what they do and do not test. The open part is stated narrowly. One detail differs from the reviewer's note: the 2x sample efficiency in Gupta et al. holds for the template splits of four of the five datasets, not COVR. |
| 7 | Number of examples and training exposure are tied together | Yes. The dry run has 44 to 45 repair slots at dose 12, 139 to 154 at dose 40 and 484 at dose 160, out of 2,000. | Not changed, because it does not touch the primary comparison. Stated in the protocol. The slots of every real run are saved and shown in the results table. The curve is called "examples mixed into a fixed 250-step run". |
| 8 | The saved-file section cannot answer its question about `or` | Yes. 0 of 569 in all six files. | Taken out of the study and out of the main command. A short appendix note remains, with no conclusion. |

## Other changes made at the same time

- `run_main.sh` is the one main command. It stops at a failed gate and ends with the analysis.
- A model step that crashes is tried again with the same seed, three times in all, and noted in `raw/retries.log`.
- `run_one.py` and `stats.py` were added to the files that may not change after the data are frozen.
- One more request check, for leaked wording such as "without extra conditions", seen once in the last smoke test.
- `run.py` now uses the same scoring code as `analyze.py` for the gates.

## Cannot be fixed, stated as limits

- With all three operators free to move, the "no difference" sentence is almost out of reach (at most 2% of made-up experiments with no true difference), because one operator has only 90 items and 4 pairs of runs. More seeds would cost more chip time.
- The effect of one source frame, and the effect of repairing one operator on another, cannot be read from this design.
- SoraniSQL is still not found by the reference indexes we asked. The Research Square page rs-11715844/v1 exists under that title, but we could not read more than the title there. The numbers come from the scout, who read the PDF. Check them once more before the paper cites them.
