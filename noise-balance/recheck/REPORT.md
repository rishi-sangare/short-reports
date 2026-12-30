# Independent recheck of noise-balance

30 December 2026. Own code, CPU only, no model runs. Nothing outside `recheck/` was changed.

**Verdict: the numbers are confirmed.** I compared 1,961 numbers (1,946 in `results.json` and 15 in `gates/g4.json`). There is no mismatch. The other 31 numbers in `results.json` are 25 block numbers, the bootstrap settings and the four bootstrap ends. The bootstrap ends differ only by random draws. All 14 statistics rows and all 15 rows of both per-block tables in `tables.md` match as well (in the second one, the kept counts and wrong labels).

Every pair of numbers is in `all_numbers.csv`. Scripts: `check_sets.py`, `check_runs.py`, `stats.py`, `compare.py`. Their output is in the `.out` files. `diffs.py` is the first look at the reading rule.

How independent this is: accuracy, comparisons, judge counts and set checks were computed before `results.json`, `tables.md`, `logs/` and `analyze.py` were opened. One thing was not blind. My first label reader followed the plan text literally and gave 65 failed checks: 15 set checks and 50 hash checks. I then read `common.py`, `build_sets.py` and `run.py`, changed the reader to the rule in the code, and learned what the hash covers. After that all checks passed. See "Plan and code differ", point 1.

## Main numbers

| Comparison (points) | Mine: mean, 95% t interval, SD, p | Theirs |
|---|---|---|
| C minus B, 15 blocks (primary) | +2.85, 1.30 to 4.40, 2.80, 0.0015 | same |
| Sign-flip p (32,768 patterns) | 0.0020 | same |
| Bootstrap, blocks and articles | 1.07 to 4.72 (plain), 1.09 to 4.63 (within class) | 1.05 to 4.61 (within class) |
| Bootstrap, articles only | 1.76 to 3.98 (plain), 1.82 to 3.89 (within class) | 1.80 to 3.92 (within class) |
| B minus F, blocks 0 to 9 | +3.66, 1.85 to 5.47, 2.53, 0.0013 | same |
| C minus B, blocks 0 to 9 | +3.26, 1.01 to 5.51, 3.15, 0.0096 | same |
| D minus C, blocks 0 to 9 | +2.08, -0.66 to 4.82, 3.83, 0.12 | same |
| D minus F, blocks 0 to 9 | +9.00, 6.05 to 11.95, 4.12, 0.00007 | same |
| (B-F) minus (C-B) | +0.40, -3.30 to 4.10 | same |
| (D-C) minus (C-B) | -1.18, -5.47 to 3.11 | same |
| (B-F) minus (D-C) | +1.58, -1.02 to 4.18 | same |
| C minus B, 309 test articles whose label the judge does not return | +15.53, 10.69 to 20.38 (B 47.4%, C 62.9%) | same |
| C minus B, 691 test articles whose label it returns | -2.82, -3.72 to -1.92 (B 97.3%, C 94.4%) | same |
| Recall World, C minus B | +4.27, 2.76 to 5.77 | same |
| Recall Sports | -0.27, -0.89 to 0.35 | same |
| Recall Business (named pair) | -4.99, -7.12 to -2.85 | same |
| Recall Sci/Tech (named pair) | +12.40, 3.94 to 20.86 | same |

Reading in the plan's table: **row 1, all above 0**. Not fragile by either rule. 13 of 15 blocks are above 0. The per-block differences are 1.3, 1.4, 2.3, 8.2, 3.8, 2.4, 6.0, 5.6, 4.7, -3.1, 3.1, 2.8, 0.9, 4.2, -0.8.

Mean accuracy, blocks 0 to 9: F 77.66, B 81.32, C 84.58, D 86.66. Over 15 blocks: B 81.84, C 84.69. Same as theirs. No student answer was unreadable, and all 50,000 were exactly one of the four labels.

My own extra checks, not in the plan: with any one block left out the interval stays above 0 (lowest lower end 1.03, means 2.47 to 3.28). Blocks 10 to 14 alone give +2.04, -0.42 to 4.50. Wilcoxon p 0.004.

## Judge and filter

| | World | Sports | Business | Sci/Tech | All |
|---|---|---|---|---|---|
| Training articles: another class | 1,938 | 95 | 140 | 4,953 | 7,126 |
| Training articles: unreadable | 1,218 | 23 | 94 | 459 | 1,794 |
| Test articles: another class | 65 | 3 | 9 | 166 | 243 |
| Test articles: unreadable | 41 | 0 | 6 | 19 | 66 |
| Correct labels dropped: another class | 1,172 | 53 | 82 | 3,005 | 4,312 |
| Correct labels dropped: unreadable | 733 | 10 | 60 | 276 | 1,079 |
| Wrong labels caught, by true class | 92.3% | 99.6% | 99.3% | 77.6% | 92.2% |
| Wrong labels caught, by given label | 99.6% | 98.0% | 73.3% | 97.9% | 92.2% |

The counts equal theirs. 932 of 12,000 wrong labels stay (49 to 88 per block), 6.9% of F. 645 of the 932 are Sci/Tech articles labelled Business. Their files hold the counts behind the caught shares but not the shares, so those are mine only. Mean size of F is 902.7 (range 878 to 928). Mean class counts are World 172.5, Sports 302.1, Business 340.3, Sci/Tech 87.9. Predicted counts: 159.5, 297.1, 338.4, 88.5. G4: 16.6%.

## Design and sets: all checks hold

- Test: 1,000 different articles, 250 per class, labels equal the dataset file, none from the first report.
- 15 blocks of 2,000, 500 per class, exactly 800 wrong labels each. No article in two blocks or in block 90. Labels equal the dataset file. No training text equals a test text. Highest near-copy share is 29.8%, under the 30% mark.
- F equals the filter in every block. B, C and D have no wrong label. All four have the same size. F, B and C have the same class on every line. D is equal within 1.
- B and C share 722 to 797 articles per block. They differ in 131 to 164 lines, exactly where C has an article whose label the judge does not return.
- C behaves like a random draw: the judge misses 42.0% / 1.4% / 3.2% / 71.1% of C by class, against 42.1% / 1.6% / 3.1% / 72.2% of all articles (World, Sports, Business, Sci/Tech).
- The saved training text of all 50 runs equals the set file, line by line, with one prompt for all sets.

## Runs: all checks hold

- Exactly the 50 planned runs. Seed 100 + block for every set of a block. Same training settings in all 50 adapter files. Set hash, adapter hash, code hash and plan hash all match.
- No crash, no repeat: 32 chip jobs in the log, all with exit 0. Runs do not overlap and follow the planned order.
- Two pauses, 37 minutes before block 6 and 15 minutes before block 7. The log shows waiting for the chip lock (2,224 s and 921 s).
- mlx-lm sets the seed for the LoRA start and the batch order, and batches follow file order as the plan says. So pairing is as described.
- Plan, code, design and `analyze.py` have not changed since the freeze commit 61e92f2 (08:09:41, one second before the start).

## Plan and code differ

1. **Reading rule.** The plan says "label at the start of the answer, any letter case". The code also accepts any answer that starts with "sci", such as "Scitech" or "Science/Tech". This is the first report's rule: it matches all 500 saved readings, the literal one misses 3. It changes 191 of 30,000 training readings and 11 of 1,000 test readings. 79 articles are in F because of it. With the literal rule for the test split only, the two groups give +14.76 (9.78 to 19.74) and -2.67 (-3.54 to -1.81), so the finding stays. The effect on the training sets cannot be known without new runs. The paper should state the real rule.
2. **Bootstrap.** The code draws test articles inside each class. The plan does not say this. It makes no practical difference.
3. **Test pool.** The code also leaves out test articles whose text is repeated or appears in the training split. The plan does not say this.
4. `analyze.py` is not in the hash check of `run.py`. Git shows it did not change.

## Cautions for the paper

- D minus C includes 0. A cost of the skewed counts was not shown.
- No step can be called larger than another. All three intervals of step differences include 0.
- The gain is not even. C is better on articles the judge misses and worse on articles the judge gets right, and Business recall falls. The plan's limited wording for a positive result has to be used.
- `tables.md` prints very small p values as 0.000. Write "below 0.001".
- Recall Sci/Tech varies a lot between blocks (SD 15.3).

## Not checked

- No model was run, so I cannot say that the saved answers come from the saved adapters or the judge model.
- The judge files record package versions but not the model name. That the judge is Qwen2.5-3B rests on the code.
- Whether anyone looked at accuracy before the last run. The files cannot show it. Commit 8979f3e, made during the runs, says no result had been opened.
- The freeze time rests on a local git commit.
- The draft texts in `writing/`, the crash rules (never used), the power table, and `test_pipeline.py`.
- The blind reading of block 90 was not repeated. Its counts (33, 22, 5 and 20) come out of the saved marks with the authors' script.
- The same cached dataset file was used, so a fault in AG News itself would be shared.
