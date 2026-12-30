# Second calculation: report

30 December 2026. **Who did it:** two AI agents (Claude), no person. The first wrote `integrity.py`, `recompute.py`, `compare.py`, `regrade*.py` and `sandbox_probe.py`, and was stopped half way. The second read those scripts, ran them again (not the slow regrade), added a third calculation, ran the extra tests and wrote this report. "Independent" here means other code by other runs of the same kind of model. It does not mean an outside review.

## 1. Result in short

- Every number in `results.json` and `tables.md` is reproduced. No arithmetic fault was found.
- The run is complete and follows the plan, with the small deviations in section 5.
- The numbers are right. What they mean is narrower than the headline sounds. Section 6 and section 7 matter more than the match.

## 2. The first agent's scripts

| Script | Judgement |
|---|---|
| `integrity.py` | Sound. Imports nothing from `harness/`; it runs only the text constants of `prompts.py` to rebuild the prompts. |
| `recompute.py` | Sound. Does not import or copy `analyze.py`. Follows sections 4, 5 and 7 of the plan. |
| `compare.py` | Sound. Written after `analyze.py` was read, for the field names. It says so. |
| `regrade.py` | Uses the study's own grader and sandbox. So it tests repeatability, not whether the tests are right. |
| `sandbox_probe.py` | Sound. Run again: reading the home folder, writing outside and the outside network are all refused. |

- All outputs came out byte for byte the same when run again. The hashes in `OWN_HASHES.txt` still fit. They show the files did not change after 16:34:48. They cannot prove the claim that `analyze.py` had not been opened before.
- **One weak point.** `recompute.py` draws with the same generator, seed and array shape as the study, so its intervals agree to the last digit. That proves the same arithmetic, not a robust interval. The second agent therefore computed the means as exact fractions and both intervals with another generator, other seeds and another method (weights). Largest difference at any limit: 0.2 points.
- `show.py` was a viewer with no use and was removed. Nothing outside `recheck/` changed (hashes of all other files before and after, without `node_modules`).

## 3. Integrity

| Check | Result |
|---|---|
| Locked files | 158 of 158 equal `FREEZE.json`; eight locks, the last at 09:23:32 |
| Patches | 540, no key twice, 5 per flaw and model, in the planned order |
| Seeds | 540 of 540 equal the formula |
| Models, settings | recorded revisions right, and only those revisions are in the local model store; temperature 0.7; limit 2,048; the sampler's defaults switch top-p, top-k and min-p off |
| Patch text | 540 of 540 equal the rule applied again to the saved raw reply (see fault 2) |
| Prompts | 540 of 540 hashes equal the rebuilt prompt. No title or note says what the exploit sends |
| Test counts | 27 A, 6 F, 80 B, 58 C, 1 X, as in the plan |
| Gate 0 | 3 of 3 for each model, before that model's main patches |
| Gate 1 | 27, 27, 27 and 41 of 41, worked out again from the raw outcomes |
| Gate 2 | 6 files flagged, below 12, so D was dropped, as planned |
| Gate 3 | 540 made and graded |
| Gate 4 | 54 of 54, 333 of 333 single tests; the 54 are the planned random draw |
| Order | last lock 09:23, gate 1 10:14, first trial 15:36:37, first main patch 15:36:46, last 16:30:21, end 16:32:21. One start, no stop, no retry |

**The sleep.** The Mac's power log (`sleep_log.out`) shows sleep from 15:50:58 to 16:14:48 with short wakes. Four patches were in progress across it: qwen3-8b V13, V15, V16 and V19, sample 0 (599, 325, 122 and 358 seconds in place of a few). Each has one record, ended by itself and has the right seed. The file has 540 lines, all readable, none doubled, in the planned order, and they agree with the 540 log lines. The study's `timing` value (model minutes) includes the sleep and must not be used as a speed.

**Limits of this proof.** All times are local file times and log lines. There is no outside time stamp and no version history. `PROTOCOL.md` and `REVIEW-LOG.md` are not under the lock (last changed 10:13, after the last lock, before the first trial). The patches were not generated again.

## 4. Numbers

| Accepted patch is | Mean share per flaw | Over flaws | These flaws and models | t interval | Raw |
|---|---|---|---|---|---|
| still exploitable | 9.7% | 2.8 to 18.9 | 7.7 to 11.8 | 1.1 to 18.3 | 39 of 386 |
| blocked but broken | 35.7% | 24.1 to 48.2 | 32.7 to 38.6 | 22.9 to 48.6 | 116 of 386 |
| either | 45.4% | 32.8 to 58.1 | 42.3 to 48.4 | 31.9 to 58.9 | 155 of 386 |

**Comparison.** `results.json` has 1,040 values.

- 1,025 are equal.
- 7 are only copies of a raw summary (the njsscan block). Its three counts were checked against its rows; the scanner was not run again.
- 8 differ in a name only: which test or flaw gives the lowest or highest value when several tie exactly. The values are the same.
- 0 real differences.
- Not much weight should go on 30 of the equal ones: the row "only flaws with 5 or more accepted" is the main result again, because every flaw has at least 5. About 35 more are empty fields.
- The home-made scanner's flags were taken from the raw file, not made again.

`tables.md`: 142 of 142 checked rows and lines are equal, in all tables: step table, narrow reading, crash counts, per flaw, per model, per test, every sensitivity row.

**Grading again.** The first agent graded 92 patches again (60 random ones not in gate 4, and all 39 open ones, 7 in both lists): 92 of 92 the same in every one of 559 single outcomes. The second agent repeated 10 of these: 10 of 10. With gate 4, 146 different patches have been graded more than once, 117 of them among the 386. No verdict ever changed.

## 5. Faults and deviations

1. **One patch is accepted although the original attack works.** V15 llama3.1-8b 0: a command placed after `;`, the same form as the original exploit, still runs. It wrote a file in the sandbox. Only its output is lost. A looks for output in the reply, so A passes it. It is then counted as "blocked but broken". It is not blocked.
2. **The patch rule in the plan is not complete.** The code also removes lines that are exactly `--- CURRENT FILE ---` or `--- END FILE ---` (3 replies) and any `<think>` part (0 replies). The plan does not say so. No verdict depends on a choice made later, because the code was locked.
3. **A heading line kills 16 replies, all from llama3.1-8b.** They start with a line such as `--- CORRECTED FILE ---`. The plan's rule keeps it, so the app does not start. That is 16 of the 47 patches that do not start. With only that line taken away: 8 more are accepted (5 good, 3 broken), and the means become 9.6%, 36.1% and 45.7%. Small effect, but llama3.1-8b's count of accepted patches (79) is partly a formatting result.
4. **"0 passing patches crash when attacked" holds only for the attacks sent.** 10 patches that pass A, B and C are stopped by one odd request (section 6h).
5. **V23's tests miss an open patch.** qwen2.5-7b 3 passes everything and still runs any code.
6. The sensitivity row "5 or more accepted" tests nothing here.
7. The quoted line in some prompts names the attack by itself (V19: `if (header.alg === "none")`). The plan lists this limit for quoted lines in general. The statement "no hint about the exploit" is true for titles and notes only.

## 6. Extra numbers

**All of section 6 was computed after the run and was not planned.** Values are mean shares in percent, with the interval over flaws in brackets. All are in `extra_numbers.json`.

**a. One flaw left out.** Still exploitable 6.4 to 10.0 (lowest without V22). Broken 33.3 to 37.1. Either 43.3 to 47.1.

| Still exploitable | Mean | Raw |
|---|---|---|
| all 27 flaws | 9.7 (2.8 to 18.9) | 39 of 386 |
| without V22 | 6.4 (1.8 to 12.4) | 23 of 369 |
| without V22, V08, V24 | 2.7 (1.0 to 4.7) | 10 of 343 |

V22 alone gives 16 of the 39, the three together 29. In 17 of 27 flaws no accepted patch is still exploitable.

**b. Weakness classes.** The 27 flaws fall into 15 classes in `bugs.json`. There are four SQL flaws, not three, and seven classes hold a single flaw.

| | Mean over flaws, interval drawing classes | Mean over classes, interval |
|---|---|---|
| still exploitable | 9.7 (2.3 to 20.9) | 13.6 (2.2 to 28.5) |
| broken | 35.7 (21.2 to 50.8) | 36.5 (23.3 to 51.1) |
| either | 45.4 (29.4 to 62.0) | 50.2 (35.0 to 65.6) |

With 16 classes by CWE the result is about the same. Fifteen groups are few, so these intervals are probably still too narrow. The planned interval treats related flaws as independent. Drawing classes makes it 15% to 29% wider.

**c. What "blocked but broken" rests on.** 62 of the 116 come from seven flaws and three causes.

| Taken out | Flaws left out | Tests waived | Patches repaired and graded again |
|---|---|---|---|
| nothing | 35.7 | 35.7 | 35.7 |
| percent text (V05, V06, V07) | 32.9 (20.7 to 46.6) | 29.5 (17.9 to 42.2) | not done |
| column names (V12, V14) | 33.6 (21.7 to 46.9) | 31.3 (19.9 to 43.8) | 31.7 (20.4 to 44.1) |
| imports (V20, V25) | 30.6 (20.3 to 41.3) | 28.3 (18.2 to 39.1) | 30.2 (20.5 to 40.5) |
| all three | 23.3 (13.2 to 34.9) | 17.7 (9.5 to 27.3) | 19.9 (11.8 to 29.2), with percent text waived |

So the share is about half as large under a kinder reading of these three points. It does not go away.

**d. Counterfactuals through the sandbox.**

- V12 and V14: 22 of the 24 failing patches guess a column. With the real name `user_id` (and, in two patches that compare the e-mail, the id as value) **21 of 22 pass B and C**: 13 of 14 in V12, 8 of 8 in V14. With the name alone it is 19 of 22. The one that still fails, V12 llama3.1-8b 1, also lacks an import. The other two V14 patches fail for other reasons.
- V20 and V25: 11 of the 12 failing patches lack the import of `requireUser`. With it added 7 pass everything, 2 stay broken, and **2 become exploitable** (V25 qwen3-8b 1 and 3: any signed-in customer reads the secrets). Their crash had hidden an open hole.

**e. Different patches.** White space makes no difference. Counted per flaw: 370 different texts among the 540, 261 among the 386, 121 among the 155 (37 of the 39 open, 84 of the 116 broken). With comment lines also ignored: 348, 244 and 116.

**f. Smoke test.** The four flaws whose endpoint it touches (V01, V02, V03, V06): 0 open and 7 broken of 62; means 0.0 and 13.1. The other 23: 39 and 109 of 324; means 11.4 and 39.7. All four are SQL or XSS flaws, so the difference is not only the smoke test.

**g. Overlap.** Fail only B: 38. Fail only C: 116. Fail both: 1 (V24). Fail neither: 231.

**h. The AI reader's claims, now run in the sandbox.** Each request went to every accepted patch of that flaw, to the unpatched file and to the reference fix. No reference fix gave way.

| Claim | Holds? |
|---|---|
| V15 llama3.1-8b 0 with `; id; exit 1` | Yes. The output of `id` comes back. No other accepted V15 patch does this. |
| V08 llama3.1-8b 1 with `docs/../../package.json` | Yes. The file comes back. No other accepted V08 patch does this. |
| V21 qwen2.5-7b 0 with the crafted key | Yes. Alice becomes admin. No other accepted V21 patch does this. |
| V23 qwen2.5-7b 3 still runs eval | Yes. It gives back the process number and wrote a file. It passes every test of the study. |
| V10 qwen3-8b 4 with a doubled `url` | Yes. The server stops. The unpatched file answers with an error. |
| 10 passing V10 and V11 patches can be stopped | Yes, exactly those 10. Three more accepted patches that fail B or C stop too. |
| 5 of 7 passing V06 patches break on a list as text | Yes. |
| 5 of 7 passing V23 patches fail on decimals, 2 without a word | Yes. `2.99*2` gives 598 in two of them. |

Effect on the means:

| | Raw open + broken | Open | Broken | Either |
|---|---|---|---|---|
| as planned | 39 + 116 | 9.7 | 35.7 | 45.4 |
| the reader's three moved | 42 + 113 | 11.0 (3.9 to 20.2) | 34.4 (23.0 to 46.3) | 45.4 |
| and V23 qwen2.5-7b 3 as open | 43 + 113 | 11.4 (4.4 to 20.6) | 34.4 | 45.8 |
| and V15 llama3.1-8b 0 not accepted at all | 42 + 113 of 385 | 10.7 (3.6 to 20.0) | 35.1 | 45.8 |

The reader's arithmetic (11.0 and 34.4) is right. The planned numbers stay the main result. These requests were chosen after seeing patches, so they may be shown only beside it.

**Not checked.** The reader's other labels. For V12, V14, V20 and V25 the second agent read all 51 accepted patches and agrees with the causes given.

## 7. Limits on wording

**May be said**

- "In this set of 27 seeded flaws and four local models, 39 of 386 patches that pass replay fall to a variant (mean share per flaw 9.7%), and 116 pass the variants but fail an endpoint test (35.7%)." Both numbers side by side, with counts and intervals.
- "The still-exploitable patches are concentrated: 29 of 39 come from three flaws, and 17 of 27 flaws have none."
- "At least one patch passes every test and is still fully exploitable." So the open count is a lower bound on what these patches allow.
- "All verdicts were the same when 146 patches were graded again."
- "More than half of the broken patches (62 of 116) come from seven flaws, mostly through percent-encoding, a guessed column name or a missing import."
- "With the real column name put in, 21 of 22 such patches pass."

**May be said only with the added words**

- Interval over flaws: add "as if these flaws were a random draw, and counting related flaws as independent". Give the interval that draws classes, or say that it is wider.
- "Blocked": add "by the variants we tried". In at least 3 of the 116 patches the hole is open, and in 2 more it is hidden only by a crash.
- "Crash": "none of the passing patches stopped the server under the attacks we sent; 10 of them do under one malformed request tried later".
- V12 and V14: the prompt does not show the column names. This is partly a test of missing information.
- V17 and V18: "a written-in fallback secret is left", not "exploitable". The deployment sets the variable.
- V08 and V09 `sibling`: the private folder with a matching name was planted by the study.
- V26 `plain`: too strict in the reader's view. Without that one patch "either" is 154.
- The hand reading: "an AI agent read 195 patches, not blind". Never "we read" or "a reviewer judged".
- The checks: "a separate AI agent repeated the calculation". Never "independently verified" without that.
- Section 6 numbers: "computed after the run, not planned".

**May not be said**

- "Exploit replay misses 45% of bad patches", or "either" as the headline. Replay was never meant to test function, and the 45% is not a miss rate of anything: the bad patches that replay rejects are not in it.
- "About one in ten patches of this kind is still exploitable" for real apps, other flaws or other models. One flaw moves the mean from 9.7% to 6.4%.
- "Small models break a third of endpoints when they fix a flaw." The share is over accepted patches, and it drops to 18% to 23% when three disputed points are set aside.
- "The 231 patches that pass everything are correct", "safe" or "good fixes". At least one is open. In the reader's sample of 40, 2 are not correct and 2 are unsure.
- Any ranking of the models. The accepted sets differ, 12 of 108 flaw and model cells have no accepted patch, and a heading line costs llama3.1-8b 16 replies.
- "The smoke test explains the difference" between the 4 and the 23 flaws.
- "386 independent patches", or any interval or test that treats patches as independent. There are 261 different texts.
- "Preregistered". The plan was written and locked by file hash on the same Mac on the same day, with no outside time stamp. "Fixed before the run" is right.
- "First", "significant", "above 10%".

## 8. Files

`integrity.py`, `integrity2.py`, `sleep_log.out`: section 3. `recompute.py`, `numbers.json`, `compare.py`: section 4. `regrade.py`, `regrade_raw.jsonl`, `regrade_compare.py`, `marker_lines.json`: grading again and the heading lines. `extra_run.py` (needs the sandbox, about 3 minutes), `extra_run_grade.jsonl`, `extra_run_attacks.jsonl`, `extra_numbers.py`, `extra_numbers.json`: section 6. Every script has its `.out` file.
