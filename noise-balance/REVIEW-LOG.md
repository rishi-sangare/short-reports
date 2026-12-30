# Review log

30 December 2026. An independent reviewer read the first draft of the plan and code and named eight faults. Each was checked before anything was changed. At that time no judge answer and no training run existed for blocks 0 to 14 or for the test set. "Checked" says what was done to test the claim.

| # | Fault | True? | What was done |
|---|---|---|---|
| 1 | The main comparison has too little power, and 10 runs go to a side question | Yes | Set E dropped. Five more blocks with B and C only |
| 2 | B and C share a seed but little else | Yes | C is now built from B in place |
| 3 | Accuracy can hide the effect | Yes | One key secondary measure named, one judge pass over the test articles added |
| 4 | The wording "lost variety" does not fit the articles | Mostly | Reading rule for a positive result added. The blind reading gave a more mixed picture than the reviewer's |
| 5 | Unreadable answers are counted as wrong ones | Yes | Counted apart per class. Wording changed |
| 6 | Nothing says what happens if t interval and bootstrap disagree | Yes | Rule added |
| 7 | The three-crash rule is not in the code, and versions are not checked | Yes | Both are in the code now |
| 8 | Two close papers are missing | Yes, but one title was wrong | Both read and cited. One is closer than the reviewer said |

## 1. Power

Checked: the table was recomputed with the noncentral t distribution. At SD 4.5, 10 blocks give 47% for 3 points and 24% for 2 points, as the reviewer said. 15 blocks give 67% and 36%, and the half width falls from 3.2 to 2.5 points.

Done: blocks 10 to 14 added from unused articles. The files of blocks 0 to 9, block 90 and the test set kept their hashes. Still 50 runs. A test now simulates the power table with the t-test that is used on the data. The study can still miss 2 or 3 points. This cannot be fixed within the time and stays in the limits.

## 2. Pairing of B and C

Checked: mlx-lm sorts by `len` of the raw chat row, which is the same for every row, so batches follow the file order. With the first draft's code and made-up judge answers, B and C had the same class on 27% to 32% of lines and shared 53% to 59% of articles.

Done as proposed. Now 100% of lines have the same class and about 83% have the same article. Asserts check both. A test makes 1,500 sets and confirms that C still behaves like a plain random sample of each class: every article is equally likely, and the share the judge misses has the spread it should have. D is not coupled to C. Whether the coupling lowers the SD is not known, so the power table does not count on it.

## 3. Accuracy can hide the effect

Checked in the first report's saved predictions. On the 154 test articles whose label the judge does not return, the filtered students scored 39.0%, 39.6% and 41.6%, and the clean students of the same size 75.3%, 78.6% and 83.8%. The claim is right.

Done as proposed. Accuracy stays the only primary measure. A test plants an effect that cancels in accuracy and checks that the key secondary measure finds it. The conclusion table now says that a null on accuracy does not mean equal behaviour.

## 4. What the judge-missed articles are

Checked by a blind reading of 60 such articles from C, mixed with 20 controls. It used spare block 90 and not the study blocks, so that it could be finished before any student result existed. Result: 33 clearly the dataset's class, 22 mixed, 5 dataset mistakes. All 20 controls were clear. The reviewer is right that few are mistakes and that the judge draws the line elsewhere. But about a third are truly mixed, so "another boundary" is not the whole story either.

Done: section 7 fixes how a positive result may be worded, and says that the study cannot separate the two kinds. The conclusion is limited to a judge whose class boundary differs from that of the label source. The reader was an AI assistant, in one pass. This is a limit.

## 5. Unreadable answers

Checked: the counts are exact. In the 1,000 saved answers, 45 of 110 missed World articles and 9 of 175 missed Sci/Tech articles had an unreadable answer.

Done: counts by class for all training articles, for the dropped correct ones, for C and for the test articles. The reading rule is unchanged. A forced choice of one label might give another result. That is in the limits.

## 6. Bootstrap rule

Done as proposed, in the plan and in `verdict`. The rule works one way only: a bootstrap that excludes 0 cannot rescue a t interval that includes 0.

## 7. Crash rule and version checks

Checked: true, the old script would have stopped at the same block for ever.

Done: `failures.py` and `run_main.sh`. Added beyond the proposal: if a second block is lost, the script stops, because a full disk or a similar fault would otherwise use up every block in minutes. `load_runs` now refuses runs with different code or plan hashes, another set file or another number of examples. `run.py` also compares code, plan and package versions with those at the gates before each step, so that a change is noticed early and not after the last run.

Tested in a copy with stub models: failed gate, stop by hand and resume, one run that always kills its process, an edited plan, a second lost block, and a restart after that. All did what the plan says.

## 8. Prior work

Checked: the main text of both papers was read. The later appendices of arXiv:2502.08227 were only skimmed, and figures were not seen. The writer should look at them. arXiv:2502.08227 is as described. arXiv:2311.01108 has another title than the reviewer gave: "Noise-Robust Fine-Tuning of Pretrained Language Models via External Guidance". It is also closer than the reviewer said. Its "Easy Clean" rule, LLM label equals given label, is the filter studied here, and it uses AG News.

Done: section 1 of the plan now says this and keeps the claim small. For the writer: the other papers in the scout's memo marked "abstract only" or "automated read" still have to be read before they are cited.

## Found while fixing

- The new table of unreadable answers was wrong at first, because two lists were in different orders. It was seen in the dry run with made-up data and fixed, and a test now covers it.
- The first draft saved the hash of the plan with every run, but nothing compared the hashes.
