# Second calculation of query-shapes, 30 December 2026

**Verdict: the numbers are right and the raw records match the plan. The limits are in what the numbers mean.**

Both the second calculation and this report were made by an AI assistant (Claude), not by a person. The scripts recompute.py, integrity.py, extra.py, rc.py and test_recompute.py were written and hashed at 18:20 (BLIND_HASHES.txt, commit 5fe68f0), while training was going on and before any result of a repaired run was known. Their author had seen two answer rows of the first run without repair and the gate 1 and 2 lines of that run. Their query reader was written after reading canon.py, because the plan leaves the alias list to that file. So it is a separate calculation, not a fully independent one. compare.py, label_50.py and after.py were written after the results were known.

| Check | Result |
|---|---|
| Hashes of the blind files | all match |
| Own test suite of the second calculation | 12 of 12 pass |
| Integrity (data built again, schedule, settings, models, gates, 20 queries run again) | 0 failed checks, 0 of 30 runs and baselines missing (integrity-out.txt) |
| Values compared, main against second (compare.py) | 179 of 179 equal within rounding |
| Known difference, not among the 179 values | Valid wrong answers without the operator, spread arm: 720 here, 721 in the main analysis. One answer holds `lang:` without a space after it. Zoekt accepts it, my query reader does not |
| Outcome of the rule | "spread better", the same in both; `or` at floor in both |
| My query reader against the frozen canon.py | 0 disagreements |
| Reading of 50 sampled wrong answers (label_50.py) | 0 disagreements with the "operator missing" label: 32 missing, 16 present, 2 broken. Read by the AI assistant, with the script's label in view. No person read them |

## Planned result
Spread 23.7%, one frame 12.4%, difference +11.3 points, 95% t interval with 4 degrees of freedom +2.4 to +20.2, p = 0.024. By operator: `or` +2.6 (-1.5 to 6.8), at floor; `-file` +24.9 (-4.4 to 54.2); `lang:` +6.4 (+1.3 to +11.4). Operator clause alone: +30.3 (+19.6 to +40.9).

## How firm it is (out/recompute.txt, out/extra.txt; not planned unless named in the plan)
- The sign-flip test on 8 seed differences gives p = 0.0625. The older rule, dropped before any run, would give -0.2 to +22.8. Both count differences between frame combinations as noise.
- 2 of 8 seed differences are below 0 (seeds 5 and 6, both -6.7).
- Without the combination of seeds 3 and 7, where the one-frame arm scored 0 twice: +5.7 (-7.3 to +18.7).
- Without the `-file` operator: +4.5 (+1.3 to +7.7).
- Run noise for `-file` was larger than assumed before the run: half width 29.3 points for that operator against 15 to 17 in the high-noise simulation.
- One helpful frame may explain much of the gain (extra.txt, part 2). 2 runs for each frame, operators turn together: a hint, no proof.
- At 160 examples the arms score 30.6 (spread) and 30.9 (one frame), 2 seeds each and only 2 of 4 frame combinations. No interval.

## What the wrong answers look like (out/after.txt, not planned)
- `lang:` on unseen frames: the language was written as a repository (`repo:^go$`, `repo:^typescript$`) in 331 of 720 one-frame answers and 94 of 720 spread answers.
- `lang:` with a repository, spread arm: 113 of 240 answers had the language right and dropped the repository. No training query in either arm holds both.
- `or` with three names, spread arm: 172 of 240 answers kept exactly two of the three names. Every `or` repair example has two names.
- `(sym:A or sym:B)`: 0 of 480 right in both arms, for the whole query and for the operator clause.
