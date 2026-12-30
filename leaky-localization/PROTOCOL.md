# Test plan: does filtering measure what the file name is worth?

Written 30 December 2026, before any ranking of Loc-Bench or SWE-bench Verified was made for this plan. `python src/freeze.py` locks this file, the code and the built data by hash. The Loc-Bench and Verified runners refuse to start without the lock, or if a locked file changed. An outside review changed the first draft before the freeze; `REVIEW-LOG.md` lists every change.

## 1. Question

Some issues name the file that must be changed. Benchmarks often drop these issues and call the lower score on the rest the corrected score. That is the filter. There is a more direct way: keep the same issue, delete the name, and search again. This paper puts both numbers side by side:

- the **gap**: score of named issues minus score of other issues. This is what the filter measures.
- the **effect**: score of named issues minus score of the same issues with the name deleted.

The one test asks a narrow question: **do named issues stay easier than other issues once the name is gone?** If they do, the gap holds more than the name.

**Credit first.** The argument is not new. Mills et al. 2020 (doi:10.1007/s10664-020-09823-w) removed all references to code components by hand from the same bug reports. They call this a one-to-one comparison, say that earlier studies compared separate sets of bugs and so did not control for other differences, and report a weaker impact of the hints than those studies did. They also say that the design difference makes a direct comparison of the results difficult. Those earlier studies are Kochhar et al. 2014 and Wang et al. 2015; Widyasari et al. 2022 also compares separate groups.

Both halves are also already published for SWE-bench Verified, for language models and agents, not for search. Liang et al., "The SWE-Bench Illusion" (arXiv:2506.12286, version 1, Table 3), split the 500 issues into 135 that mention a gold path and 365 that do not. The model o3, asked for the path without seeing the code, got 90.37% and 70.96%. Later versions keep the 135 and 365 split but not that table. SHERLOC (Tamoyan et al., arXiv:2606.24820, Table 5) hid the file paths in the issue: recall at 1 of the full agent went from 81.27% to 79.96%.

This paper only puts numbers on the argument of Mills et al. for one score, two retrievers and current benchmarks: gap and effect on the same issues, with an interval on their difference. The interval methods are standard. No other novelty is claimed.

Our tag gives 129 named Verified issues, not 135. Liang et al. say only that they used simple heuristics, and they publish no tag per issue in the paper, so the 6 cannot be traced. Our rule is in section 3. It does not count module paths with dots, imports, or a path that leads to another file.

## 2. Data

| | Loc-Bench V1 (primary) | SWE-bench Verified (second set) | Go/TypeScript set (exploratory) |
|---|---|---|---|
| Issues used | 552 of 560 | 500 of 500 | 311 of 311 |
| Repositories | 164 Python, 44 with both groups | 12 Python, 11 with both groups | 12, 11 with both groups |
| Code searched | each issue's own base commit | each issue's own base commit | one snapshot per repository, taken after the fixes |
| Issues that name a gold file | 179 | 129 | 135 |
| Other issues | 373 | 371 | 176 |
| Issues with one gold file | 462 | 430 | 208 |
| Systems | BM25 | BM25, dense, hybrid | BM25, dense, hybrid |

- **Loc-Bench V1**: `czlll/Loc-Bench_V1`, revision c44cf3b7, file hash 8df0833c, from the LocAgent paper (Chen et al., arXiv:2503.09089). It has bug reports, feature requests, performance issues and security issues. Its authors left out fixes that change more than five Python files or ten functions. Eight issues are out: two whose repository is no longer public (Standard-Labs/real-intent) and six whose text is the same as an earlier issue in the set (the first id is kept). No issue, text or base commit is also in Verified. But **68 issues come from repositories that Verified also uses** (django, scikit-learn, sympy and others), so the two sets are not fully independent.
- **Verified**: `princeton-nlp/SWE-bench_Verified`, revision c104f840, file hash a45b1fe4.
- In both, issue text is `problem_statement`, unchanged. `hints_text` is never used.
- **Go/TypeScript set**: 311 issues mined by the author in an older project (public repository `rishi-sangare/sleuth`). Text is title, new line, body. HTML comments were removed and bodies cut at 4,000 characters in that project.
- **Gold files**: files changed by the fix that exist at the searched commit and are in the searched set. In Loc-Bench, 93 issues also change files that are not searched: 218 docs, configs and files in other languages, and 26 new files. In Verified this drops one new file (astropy-13398) and one `setup.cfg` (pylint-4661). Every issue keeps at least one gold file. LocAgent takes its gold files from the changed functions, so our Loc-Bench scores are not comparable with its table.
- **Searched files, Python**: every `.py` file except `tests/` directories, `test_*.py`, `*_test.py`, `conftest.py`, and `testing/` in pytest. `django/test/` and `sympy/testing/` are library code and stay in. Go/TypeScript set: the old project's source-file rules.
- Largest Loc-Bench repositories, named and other: django 5/30, yt-dlp 13/14, vllm 8/16, pandas 6/16, dask 4/16. No repository holds more than 7% of the issues.
- Verified, named and other: django 53/178, sympy 16/59, scikit-learn 15/17, matplotlib 13/21, pytest 8/11, astropy 7/15, xarray 7/15, sphinx 3/41, pylint 3/7, requests 3/5, seaborn 1/1, flask 0/1.
- Dense search covers 169,088 unique chunks on Verified and 100,512 on the Go/TypeScript set.

## 3. What counts as naming the file

An issue is **named** if its text holds the base name or a path of a gold file, ignoring case. A bare name counts for every file with that base name. A name with directories counts only if the directories agree with the gold path. Install prefixes, URLs, Windows paths and the `a/` `b/` prefixes of a pasted diff are handled. After `site-packages/` the package may sit in any folder of the repository, so `site-packages/ray/data/x.py` points at `python/ray/data/x.py`. `pkg.mod.py` is read as `pkg/mod.py`. All other issues are **other**. Weaker hints, such as the dotted module path, the stem alone, or a class name, do not make an issue named. They are recorded. An old location of a file that has since moved does not count.

## 4. Conditions (same issue each time)

1. **orig**: the text as it is.
2. **name_deleted**: every mention of a gold file is replaced by one space, with its directories, URL and line number. Other issues are unchanged by definition.
3. **frame_deleted** (all issues, key secondary): condition 2, plus
   - the whole line of every stack-frame header that points at a gold file (Python, IPython and pytest forms), which also removes the function name in it;
   - the source line under a Python header, and the numbered block under an IPython header;
   - every line, anywhere in the issue, that equals a line of a gold file at the searched commit, if it has 20 characters or more. Outer blanks, backticks and one leading line number, arrow, quote or diff sign are ignored.
4. **other_lines_deleted** (control for 3): the gold name is deleted, plus as many whole lines as condition 3 removed, none of them a copy of a gold line. Stack-frame headers of other files go first, then random lines of 20 characters or more. Seeds 1 to 5.
5. **other_name_deleted** (control for 2): as many different names of other searched files are deleted. Test files are left out because their names repeat the gold name. Seeds 1 to 5.
6. **random_words_deleted** (control for 2): as many words as condition 2 removed are deleted at random from outside all file names. Seeds 1 to 5.
7. **name_symbols_deleted** (all issues): condition 2, plus the gold file stem (4 letters or more) and every function, method or class name of 4 letters or more defined only in gold files. This also removes ordinary meaning, so it is not a clean test.

**Why condition 3 exists.** Deleting the name leaves the rest of the same leak. A traceback still shows the function name and the source line copied from the gold file, and BM25 can match those directly.

| Counts, named and other issues | Loc-Bench | Verified | Go/TypeScript |
|---|---|---|---|
| Still hold a copied gold line after the name is deleted | 90 of 179, 28 of 373 | 77 of 129, 42 of 371 | 28 of 135, 10 of 176 |
| Have a stack-frame header of a gold file | 75, 0 | 63, 0 | 5, 0 |
| Changed by condition 3 beyond the name | 100, 28 | 84, 42 | 32, 10 |
| Control 4 possible | 96, 26 | 81, 39 | 31, 10 |

Control 5 is possible for 64 Loc-Bench and 49 Verified issues, control 6 for all named issues.

## 5. Systems and settings

- **BM25** (main system, all three sets). One document is one file: path once, then content. k1 1.2, b 0.75, idf ln(1 + (N - df + 0.5)/(df + 0.5)). Tokens are whole identifiers in lower case plus their camelCase and snake_case parts of 2 letters or more. No stop words, no stemming. The full issue text is the query. A word that occurs n times in the query counts n times, as in Lucene. Ties go to the first path in byte order.
- BM25 variants, secondary: path written 10 or 40 times; each query word counted once.
- **Dense** (Verified and Go/TypeScript only): Qwen/Qwen3-Embedding-0.6B at revision 97b0c614, official weights, 16-bit floats, run in MLX. Python chunks: functions, methods and classes of 3 lines or more, found with `ast`. Go/TypeScript chunks: the old project's. A file with no such chunk gets one chunk with its first lines. A chunk is the path, the kind and name, and at most 60 lines or about 2,400 characters, cut at 512 tokens. Queries use the model's own default query prompt and up to 8,192 tokens, so no issue is cut. Exact cosine search. A file scores as its best chunk.
- **Hybrid**: reciprocal rank fusion of the two top-100 lists, constant 60.
- **Name matcher** (positive control): ranks only files whose names occur in the text.

All rankings are deterministic. Seeds: 1 to 5 for the controls, 20261230 for the bootstraps, 3 for the control bootstraps, 1 for the simulation.

## 6. Primary measure and primary comparison

**Measure.** Acc@5: 1 if all gold files are in the top 5, else 0. (No Loc-Bench issue and two Verified issues have more than 5 gold files. Those two always score 0.)

**Comparison.** On Loc-Bench, with BM25:

    rest = gap - effect
    gap    = Acc@5(named, orig) - Acc@5(other, orig)
    effect = Acc@5(named, orig) - Acc@5(named, name_deleted)

The original score of the named issues cancels out. So the rest is simply Acc@5(named, name_deleted) - Acc@5(other, orig): how much easier the named issues still are once the name is gone. It compares two groups of issues. It holds no measurement of the name effect. The paper and its abstract must say this in plain words.

**Headline table.** Gap and effect side by side, each with its CR2 interval, then the rest. The effect is the more precise number and may be the more useful one.

**Test and interval.** Least squares of the hit on the group, with the CR2 cluster-robust variance by repository and a Satterthwaite t interval, 95%, two-sided, alpha 0.05. One test, on one set, so no correction. Verified is a second look at the same quantity: estimate and interval, no significance claim.

**Two targets.** The primary claim is about **repositories like these**: what to expect in new ones. CR2 serves that. One more interval, an issue bootstrap inside each group, is about **these repositories only**. It never replaces the primary reading.

**Simulation.** `src/simulate.py` made up outcomes on the real group sizes, 2,000 rounds in each of 8 cases per set. No ranking was used. Coverage is of a 95% interval, lowest to highest case.

| Set | Method | Covers "repositories like these" | Covers "these only" | False alarms when the truth is 0 | Finds a true rest of 0.12 to 0.15 |
|---|---|---|---|---|---|
| Loc-Bench | CR2 | 0.946 to 0.963 | 0.948 to 0.986 | 3.7% to 5.2% | 67.6% to 88.4% |
| Loc-Bench | Repository bootstrap | 0.937 to 0.953 | 0.937 to 0.977 | 4.8% to 6.2% | 70.1% to 89.4% |
| Loc-Bench | Issue bootstrap | 0.918 to 0.952 | 0.942 to 0.973 | 5.4% to 6.8% | 74.4% to 90.2% |
| Verified | CR2 | 0.951 to 0.967 | 0.966 to 0.995 | 3.4% to 4.4% | 22.9% to 60.2% |
| Verified | Repository bootstrap | 0.891 to 0.903 | 0.891 to 0.971 | 9.8% to 10.2% | 41.9% to 78.1% |
| Verified | Issue bootstrap | 0.774 to 0.945 | 0.938 to 0.963 | 5.5% to 22.6% | 59.7% to 83.1% |

**Power, stated before the run.** On Loc-Bench the CR2 interval has about 46 degrees of freedom and an expected width of 0.18 to 0.20. With a true rest of 0.12 to 0.15 the test finds it in 68% to 88% of the simulated rounds. So an unclear result is still possible. On Verified, django holds 46% of the issues, CR2 has about 3.8 degrees of freedom, and the same rest would be found in only 23% to 60%. That is why Loc-Bench is primary. The simulation gives other issues a base rate near one half.

**Key secondary, named in advance.** Acc@5(named, frame_deleted) - Acc@5(other, frame_deleted), with a CR2 interval, printed next to the rest, on both sets.

## 7. Reading the results, fixed now

**The rest (the one test, Loc-Bench, BM25)**

| 95% CR2 interval | What the paper says |
|---|---|
| Wholly above 0 | In repositories like these, with BM25, named issues stay easier once the name is gone. The name alone does not explain the gap, so filtering overstates what the name itself is worth. |
| Covers 0 | It was not shown that the two methods differ. Give the interval and the sizes it leaves open. Do not say the methods agree. |
| Wholly below 0 | Named issues are harder than others once the name is gone. Filtering understates what the name is worth. |

**The effect.** "Deleting the name changed Acc@5 by X points. The 95% interval allows a drop of up to Y points." Y is the upper end of the CR2 interval. No significance claim.

**The rest after frame_deleted.** It shows how much of the rest is leftover leak and how much is other difference. If it is much smaller than the rest, say that copied frames and source lines carry that part, and check it against control 4. If it is about the same, say that these lines do not explain the rest. It is an estimate, not a second test. Copied lines shorter than 20 characters, edited code and symbols remain, so it is never called leak-free.

**These repositories only.** If the issue bootstrap excludes 0 and CR2 does not, the paper says: "Among the issues of these repositories the two methods differ, but this data does not show that the difference carries over to other repositories."

**Verified.** Same quantities. Say whether its estimate has the same sign and lies inside the Loc-Bench interval. If the two sets disagree, the abstract says so.

All outcomes are published. If the repository bootstrap, the estimate inside repositories or the equal-weight estimate would give another reading, the abstract says so. The primary reading stays with CR2. The result never shows that leakage is harmless, and never shows what makes named issues easier.

## 8. Gates, fixed now

`run_main.sh` checks the gates after BM25 and before any GPU time. It prints pass or fail, never a score, and stops on a fail. All gates apply to Loc-Bench and to Verified.

| Gate | Pass mark | If it fails |
|---|---|---|
| Enough issues (already counted) | at least 60 named, 100 other | stop |
| The name holds the answer: name matcher, any gold file in top 5, named issues, orig | at least 0.50 | the deletion test is not informative on that set; report it as a failed test |
| The name is gone: same matcher after deletion | exactly 0 | fix the bug, list it as a change |
| BM25 works: Acc@5 on all issues, orig | at least 0.30 | report BM25 as too weak to answer the question on that set |
| All rankings present, other issues unchanged by name deletion | all | `analyze.py` stops |
| Reading check: named issues with a gold name left, or broken text | at most 1 of 50 | fix the rule before the freeze |

If the second or fourth gate fails, `analyze.py --no-dense` writes the BM25 tables for the report and the GPU steps are not run. The pass marks do not move.

**Reading check**, done on 30 December by Claude, not by a person.
- Verified and Go/TypeScript: 50 and 25 named issues, up to 4 deletions each, plus 16 Verified edits for each other condition then planned and 36 other issues. Four faults were fixed: a pasted diff path `a/axis.py` was missed; control 5 deleted test files named after the gold file; control 5 could delete a file with the gold base name; a tag for dotted module paths was missing.
- Loc-Bench: 50 named issues, up to 3 deletions each, and a search of all 552 texts for left-over gold base names. It found issues where an installed path did not match because the package sits in a subfolder of the repository, a dotted path, and a name in Markdown italics. The rules in section 3 were extended. Six issues moved from other to named (173 to 179) and three named issues lost more text. No tag or name deletion on the other two sets changed. The 12 texts that still hold the letters of a gold base name were read: 9 point at another file, 3 at an old location of the gold file (litellm-6563, pandas-19074, sopel-2285).
- Condition 3: the deleted lines of 28 Verified and 30 Loc-Bench issues, up to 9 lines each, and of 22 more Loc-Bench issues, up to 3 lines each. One fault was fixed: headers behind a log prefix such as `[rank0]:` were missed. Some deleted lines are common ones, such as `from django.db import models`. The rule deletes them because they equal a gold line.

## 9. Secondary measures, no significance claims

- The key secondary of section 6, and frame lines against control 4 (drop beyond the name, by group).
- **Inside repositories.** The rest from least squares with one level per repository, CR2 interval. Pooled rest minus this is reported as the part that comes from the mix of repositories.
- Equal weight per repository with a t interval, only repositories with at least 3 named and 3 other issues (22 in Loc-Bench, 10 in Verified).
- Gap, effect and rest for dense and hybrid, for the BM25 variants, for any-gold Acc@5 and for reciprocal rank.
- Lost and gained issues for each name deletion.
- Name deletion against controls 5 and 6, repository bootstrap interval.
- Subsets: one gold file; name points to one file; no gold stem or gold-only symbol left; no dotted module path left; no copied gold line left; no traceback; no issues named only by `__init__.py`; on Loc-Bench also bug reports only, and without the repositories that Verified uses.
- Whole-benchmark units: score on all issues minus score on other issues (the filter), against score on all issues before and after deletion.
- Leave one repository out; the three interval methods side by side.
- Everything on the Go/TypeScript set, which is exploratory.

## 10. Seen before this plan

- The old project's results on the 311 issues (BM25 with at most 12 query terms, dense, hybrid).
- A scouting pilot on the 311 issues with BM25: gap 0.184, effect 0.015, rest 0.169.
- The final BM25 code on the 311 issues: Acc@5 0.756 named, 0.568 other, 0.719 named with the name deleted. Gap 0.187, effect 0.037 (7 lost, 2 gained), rest 0.150, CR2 [0.012, 0.288], equal weight per repository 0.117 [-0.030, 0.264]. This differs from the pilot because all source files are now searched and repeated query words count. That choice was made because it is the Lucene behaviour and scored higher on this open set (0.649 against 0.576 on all issues).
- In the same run, 28 named issues with no gold stem or symbol left had an effect of 0.143 and a rest of 0.005. This suggests the name matters more when nothing else points to the file. It is a guess to look at on Verified, not a planned claim.
- In that run the equal-weight estimate used every repository with at least one issue per group. The rule is now at least three.
- Verified: issue texts, gold files and the counts above. No accuracy. The BM25 runner was timed on 40 Verified issues; that output was deleted unopened.
- Loc-Bench: issue texts, gold files, group sizes and the counts above. No ranking was made.
- frame_deleted: the counts in section 4. In smoke tests, the whole path ran on 41 of the open Go/TypeScript issues; only pass or fail and timing were read.
- Published work on this benchmark was known, including reports that masking paths changes an agent's recall little.

## 11. Known limits

- Loc-Bench issues were picked by its authors with date and keyword searches, so they are not a random sample. Performance and security issues are over-represented. 120 of the 164 repositories have only named or only other issues, so the pooled rest leans on comparisons across repositories. The estimate inside repositories uses the other 44.
- Verified has twelve popular repositories, one of them nearly half the data. The code may be in the embedding model's training data.
- Dense search is not run on Loc-Bench, so dense results have no primary set behind them.
- Named issues differ in other ways. Their median length is 252 words against 163 on Loc-Bench, and 221 against 134 on Verified. 69 of 179 named Loc-Bench issues have a traceback, against 28 of 373 others.
- Deleting the name leaves other hints. After name deletion 109 of 179 named Loc-Bench issues still hold a gold-only symbol and 71 the file stem (Verified: 97 and 52 of 129). Copied gold lines are counted in section 4. The effect is for the name and its path only. Condition 3 removes frames and exact copies, not symbols, edited code or short lines.
- Condition 3 also deletes common lines that happen to equal a gold line, and it shortens tracebacks. Control 4 checks the length, not the meaning.
- Among other issues, 18 on Loc-Bench and 43 on Verified spell out a gold module path with dots, and a few link to documentation pages built from it. They count as other, which makes the gap smaller.
- A name deletion also shortens the text and removes directory words. The random-word control checks the first point only.
- The Go/TypeScript set searches code after the fix. Many of its issues are recent and state the cause in detail.
- The reading checks were done by a language model.
- The claims cover these retrievers, not agents that can open a path.

## 12. Changes after the freeze

None yet.
