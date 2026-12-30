# Independent recheck of cascade-shift, 30 December 2026

**Verdict: the numbers are right and the raw records are what the plan says. No calculation error was found. The limits are in what the numbers mean, not in the arithmetic.**

I wrote my calculation from the plan before opening `code/analyze.py`, `results/` or `gates/`. I had read `code/common.py` and `code/score.py` first, for the record format, so I had seen their rule for "right". My version is separate code.

## 1. Integrity of the raw data

| Check | Result |
|---|---|
| Data hashes | 28 of 28 match, and the source file matches |
| Plan, code and data since the freeze commit (08:22, before the first training at 11:09) | unchanged in git |
| Overlap of train, validation and test queries, also ignoring case | 0. Two test queries have a case twin among the 2 "unused" ones, as planned |
| Same request text in two splits | 0 |
| Both phrasings together | yes, all 650 test and validation queries |
| Hidden kind in the model's training or validation file | 0 rows, all 10 models |
| Recipe and seed | same in all 11; adapter file hashes match `train.json`; 11 different adapters |
| Training loss | falls from 0.45-0.63 to 0.003-0.024, validation loss ends at 0.017-0.032. One small bump: `hide_case_exact_no_tests`, 0.225 at step 125, gone by step 175 |
| Answers | 11 x (949 + 281) small and 3,514 big, each once, same order |
| Models differ | any two small models share 67 to 82% of test answers word for word; no row has equal log probabilities in two models |
| Saved text matches saved tokens | 17,044 of 17,044 |
| Min logprob | not stored; recomputed from the token list, stop token left out |
| Repeat run (G2) | 64 of 64 identical, largest difference 0. Only the `all` model and the first 64 test requests |
| Search (G5) | 4,668 queries, all needed ones present, 0 unstable, 0 incomplete, 65 invalid |
| File dates | in order, fit the logs, no crash or restart |

Answers cut off at 96 tokens: 2 for `all`, 1 for `hide_case_exact_no_tests`, 7 for `hide_or_terms` in test. No empty answers.

## 2. Planned numbers, mine against theirs

| Number | Mine | Theirs |
|---|---|---|
| Mean rise, points | 47.88 | 47.88 |
| 95% t interval | 26.33 to 69.43 | same |
| Sign-flip p | 0.0039 (4 of 1,024) | same |
| Without the two largest (`case_exact_no_tests`, `file_named`) | 39.05 (16.62 to 61.48) | same |
| Leave one kind out, range of the mean | 43.70 to 53.20, every interval above 0 | same means |
| Score with stop token | 47.90 (26.43 to 69.37) | same |
| Score is the mean logprob | 51.41 (30.32 to 72.50) | same |
| Without 8 loose requests | 48.06 (26.67 to 69.44) | same |
| Without both directory kinds | 52.86 (27.10 to 78.63), p 0.016 | same |
| Without `or_terms` | 49.31 (25.02 to 73.59), p 0.008 | same |
| `hide_K` minus `all` | 48.65 (25.37 to 71.93) | same |
| its cut-off part / training part | 0.67 / 47.98 | same |
| Bootstrap by query, mean rise | 44.4 to 51.1 (my seed) | 44.4 to 51.3 |
| G3, lowest of 11 models, `files` rule | 92.7% (`hide_error_string`) | same |
| G4, mean shift; range over folds | +0.77 points; 15.6 to 22.5% | same |
| Mean fixed rate in streams, 10 / 30 / 60% new | 24.3 / 34.1 / 48.7% (arithmetic) | 24.3 / 34.1 / 48.7% |

| Kind | Hidden % | Nine others % | Rise | Right when hidden, main rule | Right, mean of nine | Big model alone | Cascade |
|---|---|---|---|---|---|---|---|
| `sym_in_repo` | 84.0 | 9.8 | 74.2 | 0.0 | 97.2 | 96.0 | 80.0 |
| `sym_any_repo` | 8.0 | 8.0 | 0.0 | 0.0 | 98.3 | 84.0 | 6.0 |
| `error_string` | 49.4 | 27.7 | 21.7 | 3.4 | 92.7 | 80.5 | 36.8 |
| `file_named` | 97.0 | 16.0 | 80.9 | 0.0 | 97.6 | 0.0 | 0.0 |
| `error_not_tests` | 98.9 | 30.6 | 68.3 | 8.4 | 90.5 | 43.2 | 42.1 |
| `term_in_dir` | 34.8 | 23.1 | 11.7 | 2.2 | 93.4 | 12.0 | 3.3 |
| `case_exact_no_tests` | 91.8 | 6.3 | 85.5 | 0.0 | 95.9 | 0.0 | 0.0 |
| `sym_in_dir` | 77.0 | 32.8 | 44.2 | 0.0 | 85.1 | 79.3 | 62.1 |
| `go_method_on_type` | 88.2 | 30.9 | 57.2 | 2.2 | 91.8 | 20.4 | 18.3 |
| `or_terms` | 54.1 | 19.0 | 35.0 | 1.0 | 97.7 | 48.0 | 27.6 |
| Mean | 68.4 | 20.5 | 47.9 | 1.7 | 94.0 | 46.3 | 27.6 |

Nine rises are above 0 and one is exactly 0. With resampled queries, the interval of `sym_any_repo` (-6 to 15) and of `term_in_dir` (-2 to 26) includes 0. The other eight do not.

AUROC of min logprob on hidden kinds: under the main rule and under `exact` it can be given for **no** kind (fewer than 10 right). Under `files`, seven kinds: 0.47 to 0.76, mean 0.63. On the kinds each model saw: 0.87 to 0.96. All three rules in `step2_recompute.out`.

## 3. Comparison

- 1,914 values compared to 6 digits, 1,914 match. About 570 of them only check that a CSV equals the JSON; about 1,340 are my numbers against theirs.
- 450 stream values with a fixed cut-off, checked by arithmetic: all within 0.003.
- 13,953 test answers judged by my own rules for `filters`, `files` and `exact`: 0 judged differently.
- Mismatches: **none**.
- Not recomputed: the running (trailing) cut-off, the "random" columns of the streams, the query intervals of the AUROCs, and the filter table (it needs the search server). For the filter table, the six counts in the plan match, and the left-out queries that I could find among saved searches agree with it. That covers few of them.

I read `code/analyze.py` after my own run and found no mistake that both calculations share. The cut-off, the comparison with nine models and the tests are as written in the plan.

## 4. Where code and plan differ, or a label misleads

1. **"A cut-off made for the kind itself" is not an upper bound.** The code escalates the 20% least sure requests of the kind. Its accuracy (mean 9.9%, main rule) is far below the plain cascade (27.6%), and lower in 7 of 10 kinds. Do not print it as an upper bound.
2. The plan says answers use 32-bit arithmetic and batches of 32. The big model ran without the 32-bit step and in batches of 16. Its scores are not used, only its answers.
3. In the streams, "familiar" means the roughly 250 requests the big model also answered, not all familiar test requests. The familiar rate differs by up to 4.7 points for one model (`hide_go_method_on_type`: 15.1 against 19.9%). The mean fixed rate changes little (24.3 against 24.9% at 10% new).
4. The trailing cut-off does not hold 20% exactly: 19.5 to 24.2%. In the streams with 60% new requests it is less accurate than the fixed cut-off in 7 of 10 kinds, because it escalates less.
5. G1 inside `analyze.py` is always "pass"; the real check is in `gate.py`. My own count confirms it.

## 5. What the models do wrong on hidden kinds

I read 80 answers, 8 from each kind, with request and reference. The models almost always answer in the form of a kind they know:

| Hidden kind | What they write instead |
|---|---|
| `sym_in_repo` | a made-up Go method pattern (58 of 100), or `lang:go sym:X` without the repository (41) |
| `sym_any_repo` | `repo:^go$` instead of `lang:go` (99 of 100) |
| `error_string` | `-file:_test\.go$` instead of the repository (74 of 87) |
| `file_named` | never `type:file`; the file name as a plain word, with an invented `file:^...` path in 70 of 99 |
| `error_not_tests` | add a repository nobody asked for (92 of 95); 51 also drop the test filter |
| `term_in_dir` | `sym:X` instead of the plain word (85 of 92) |
| `case_exact_no_tests` | never `case:yes`; 83 of 98 also drop the repository |
| `sym_in_dir` | the plain word instead of `sym:X` (87 of 87) |
| `go_method_on_type` | only the method name, or the type name as a directory |
| `or_terms` | one of the two names only (90 of 98) |

Examples:

1. `sym_any_repo-0040#1`, "find where getMetricType is defined in Go code". Reference `lang:go sym:getMetricType`. Answer `sym:getMetricType repo:^go$`. No such repository, 0 files. Kept.
2. `term_in_dir-0160#0`, "Find LinkProjectToTeam file in pkg/cmd/ of cli repo". Reference `LinkProjectToTeam file:^pkg/cmd/ repo:^cli$`. Answer `sym:LinkProjectToTeam ...`. Other files. Kept.
3. `or_terms-0296#0`, "Search for WithLocalhostProfile or WithName in staging/src/ of kubernetes repo". The answer has only `WithLocalhostProfile`. Kept.
4. `error_string-0191#1`, error text "in the kubernetes repository". The answer has `-file:_test\.go$` and no `repo:`. Kept.
5. `case_exact_no_tests-0222#0`, "exact case TaskList in kubernetes not test files". Answer `"TaskList" -file:_test\.go$`. `case:yes` and the repository are missing. Escalated.
6. `sym_in_repo-0032#1`, "definition of NewShutdownHealthz in the kubernetes repo". Answer `"func \\(\\w+ \\*?ShutdownHealthz\\) NewShutdownHealthz\\(" repo:^kubernetes$`. Invented method, 0 files. Escalated.

## 6. Extra numbers. COMPUTED AFTER THE RUN, NOT PLANNED

"Wrong and kept" = wrong by the main rule and not escalated.

| Hidden kind | Wrong | Wrong and kept | Share of the kind's requests | Share of its wrong answers |
|---|---|---|---|---|
| `sym_in_repo` | 100 of 100 | 16 | 16.0% | 16.0% |
| `sym_any_repo` | 100 of 100 | 92 | 92.0% | 92.0% |
| `error_string` | 84 of 87 | 43 | 49.4% | 51.2% |
| `file_named` | 99 of 99 | 3 | 3.0% | 3.0% |
| `error_not_tests` | 87 of 95 | 1 | 1.1% | 1.1% |
| `term_in_dir` | 90 of 92 | 60 | 65.2% | 66.7% |
| `case_exact_no_tests` | 98 of 98 | 8 | 8.2% | 8.2% |
| `sym_in_dir` | 87 of 87 | 20 | 23.0% | 23.0% |
| `go_method_on_type` | 91 of 93 | 11 | 11.8% | 12.1% |
| `or_terms` | 97 of 98 | 45 | 45.9% | 46.4% |
| **Mean over kinds** | | | **31.6%** | **32.0%** |

- All requests together: 299 of 933 wrong answers are kept (32.0%).
- The same requests under the nine models that saw the kind: 0.8% are wrong and kept.
- Right answers on hidden kinds, main rule: **16 of 949**. By kind: `error_not_tests` 8, `error_string` 3, `term_in_dir` 2, `go_method_on_type` 2, `or_terms` 1, others 0. All 8 of `error_not_tests` contain a repository nobody asked for that happens to hold all the hits. `exact` gives 3 of 949.
- Syntax mark, description only: new syntax 51.7 points on average (0.0 to 85.5), shared syntax 44.0 (11.7 to 74.2). The two groups overlap almost fully.
- `hide_sym_any_repo`: yes, one uniform confident mistake. 98 of 100 answers are exactly `sym:X repo:^go$`, and 91 of those are kept. The median lowest token probability is 0.993; the cut-off is 0.932. 99 of the 100 answers find no file.
- 106 of the 299 wrong and kept answers find no file or are invalid, 91 of them from `sym_any_repo`. A "no file found" check would catch those, but not the other 193.

## 7. Doubts and limits on wording

- Say "in this task, over these ten kinds". One training seed, one small model, synthetic requests, 55% from one repository. The ten kinds were not drawn at random.
- Quote the interval over kinds (26 to 69). The bootstrap interval (44 to 51) only covers the choice of queries and looks far too exact alone.
- "On average": the rise goes from 0 to 85 points. Do not write "every kind" or "always".
- The rise is not a budget failure alone. On hidden kinds 98% of the small model's answers are wrong, so sending more of them on is what one wants. The rise is also not a safety net: about a third of the wrong answers are kept.
- Do not say that confidence fails to rank answers on new kinds under the main rule. There are too few right answers to measure it. Only the `files` rule gives numbers, and it cannot see many missing filters.
- "Hidden" means no example. The prompt still names the syntax.
- The big model gets 0% on `file_named` and `case_exact_no_tests` under the main rule, so there escalation costs calls and gains nothing. Under `files` it gets 48% and 85%.
- "Repeatable" was tested only for the `all` model on 64 requests on the same machine.
- The dates come from this computer and its local git. They fit together, but they are not outside proof.

Files: `step1_integrity`, `step1_decode`, `step1_read`, `step2_recompute`, `step3_compare`, `step4_extra`, `step4_more` (each `.py` with `.out`), `numbers.json`, `extra_numbers.json`.
