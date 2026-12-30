# Review log

30 December 2026, before the freeze. A separate reviewer (Claude) read the first plan and code and found seven faults. Another Claude agent checked each one and fixed it. No ranking of Loc-Bench or Verified was made during this work.

| # | Fault | True? | What was done |
|---|---|---|---|
| 1 | The one test on Verified was close to a coin flip | Yes. The simulation gives CR2 3.8 degrees of freedom and 23% to 60% power | Loc-Bench V1 is now the primary set, BM25 only: 552 issues, 164 repositories, 179 named. CR2 has 45.9 degrees of freedom and 68% to 88% power for the same rest. Verified is the second set. Dense stays on Verified and Go/TypeScript |
| 2 | Deleting the name leaves the stack frame and copied source lines | Yes. After name deletion 77 of 129 named and 42 of 371 other Verified issues still hold a copied gold line (the reviewer counted 75 and 42). Loc-Bench: 90 of 179 and 28 of 373 | New condition `frame_deleted` for all issues, a per-issue count `gold_line_left`, a control that deletes as many other lines, and one key secondary named in advance. Reading rules in section 7 |
| 3 | The test holds no measurement of the name effect | Yes, by algebra | Section 1 asks the narrow question. Gap and effect stand side by side in the headline table with CR2 intervals. A fixed reading for the effect interval, no significance claim |
| 4 | The interval and the wording had different targets | Yes | Both targets are named. The claim is about repositories like these. The issue bootstrap is reported as "these repositories only", with a fixed sentence for a split result. The simulation now scores coverage for both |
| 5 | Credit was too weak | Yes. The text of Mills et al. (section 3.3.1 and 4.1.1) and of arXiv:2506.12286 were read | Both are credited in section 1. The 90.37% and 70.96% are in version 1 only; versions 2 to 4 have the 135 and 365 split as a count. SHERLOC's 81.27% and 79.96% were checked in its Table 5 |
| 6 | Part of the rest is the mix of repositories | Yes | New secondary: the rest with one level per repository, CR2. Pooled minus this is reported as the mix part. Equal weight now needs 3 issues per group |
| 7 | The lock had holes | Yes | It now covers every file in `src/`, all `.pkl` files, the raw data, the model, the simulation and `run_main.sh`. `--out` and `--limit` are gone from `rank_bm25.py` |

## Where the fix differs from what the reviewer asked

- **Whole line with the name (fault 2).** The reviewer asked to delete every line that holds the gold name. Many issues hold a whole paragraph in one line, so that would delete ordinary meaning. Only stack-frame headers lose the whole line. Elsewhere only the name goes.
- **One line more.** The source line under a Python header is deleted even if it does not equal a line at the base commit, because reporters often run another version.
- **Function names (fault 2).** They go with the frame header. The same name elsewhere in the text stays; `name_symbols_deleted` covers that case.
- **Why 129 and not 135 (fault 5).** Liang et al. publish no tag per issue in the paper and say only that they used simple heuristics. The difference cannot be traced issue by issue. The plan says so.

## Found while fixing

- Loc-Bench: two issues of `Standard-Labs/real-intent` cannot be built because the repository is no longer public. Six issues repeat the text of another issue in the set. All eight are out.
- Installed paths such as `site-packages/ray/data/x.py` did not match `python/ray/data/x.py`. The rule was fixed; six Loc-Bench issues became named. The tags of the other two sets did not change.
- Stack-frame headers behind a log prefix such as `[rank0]:` were missed. Fixed.
- `analyze.py` would have skipped the dense tables without a word if the dense rankings were missing. It now stops.
- The plan and code are checked by 23 tests, and by `tests/smoke.py`, which runs `run_main.sh` from start to end on 41 open issues. It also checks the stop at a failed gate, the refusal after a changed file, and the same result after a break.

## Not fixed, now in the limits

- Most Loc-Bench repositories have issues of one group only, so the primary number leans on comparisons across repositories.
- Loc-Bench issues were picked by keyword and date. 68 come from repositories that Verified also uses.
- Copies shorter than 20 characters, edited code and symbols remain after `frame_deleted`.
- One Go/TypeScript issue (etcd#20773) keeps a Go module path of the gold file with `/v3/` in it.
- All reading checks were done by a language model. A person should still read some edits.
