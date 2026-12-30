SECOND CALCULATION FOR query-shapes, WRITTEN BLIND

Written 30 December 2026 from PROTOCOL.md while the training runs were going on.
Not opened: analyze.py, stats.py, results_saved.json, saved_section.py, tables_saved.md, describe.py, run_one.py.
Read: PROTOCOL.md, REVIEW-LOG.md, LEAD-NOTES.md, README.md, frames.py, schedule.py, canon.py, build.py, run.py,
raw/sim_interval.txt, the settings files (raw/meta), the smoke files.
Seen of the main run: the first two answer rows of zero-d0-s0 (format), and the gate 1 and 2 lines of the first run in logs/main.log
(86 of 90 old shapes right; operator clause right 0% for all three operators). No score of a repaired run was seen or computed.
So it is blind to the comparison of the arms, but not to the gates of the first run.
My query reader was written after reading canon.py, because the protocol leaves the list of aliases to that file.
The schedule check follows the rules in schedule.py, since the protocol does not fix the shuffling. It is new code, not a copy that is imported.

COMMANDS, in this folder, in this order, when all 28 runs, 2 baselines and raw/filesets.json are there
  PY=../../_env/.venv/bin/python
  shasum -a 256 -c BLIND_HASHES.txt     # my files are still the blind ones (comment lines give a warning, that is fine)
  $PY test_recompute.py                 # about 40 seconds, must end with ALL 12 TESTS PASS
  $PY integrity.py --zoekt 20           # exit 0 = all good, 1 = a check failed, 2 = runs missing
  $PY recompute.py                      # planned numbers, writes out/recompute.txt and out/recompute.json
  $PY extra.py                          # not planned, writes out/extra.txt and out/extra.json
Then compare out/recompute.json with the main results: diff, lo, hi for pooled and each operator, the outcome, the gates.
If a number differs, first look at the open choices below. Do not change these files after the results are known; write a new file instead.
recompute.py and extra.py stop with exit code 2 and score nothing while a run is missing.

FILES
  rc.py              shared: query reader, scoring, interval, outcome rule
  integrity.py       hashes, requests and pause, data built again, schedule, settings, models, gates 1 and 2
  recompute.py       every planned number, and sensitivity rows
  extra.py           computed after the run, not planned
  test_recompute.py  made-up answers with known truth; test_log.txt is its last output

OPEN POINTS IN THE PROTOCOL AND WHAT I CHOSE
Interval
 1. The formula is not written out, only "stats.py". Mine: variance = run part + item part - part counted twice.
    run part = mean over the 4 pairs of (seed difference a - seed difference b) squared / 2, divided by 8.
    item part = for each of the 9 frames, variance of the 30 item means (n-1) / 30, weighted with (1/9) squared.
    counted twice = the same sum with the variance of (pair member a - pair member b) per item / 2, mean of 4 pairs, divided by 8.
    t value 2.776 for all of it (4 degrees of freedom).
 2. The item part minus the part counted twice can be negative by chance. I set it to 0 then, never below. Shown as "floor used".
    A sensitivity row gives the interval without this floor.
 3. Per operator: the same formula on its 90 items and 3 frames.
 4. Sign-flip test: two-sided, mean difference, all 256 flips, equal values counted.
Outcome rule
 5. "Above", "below", "inside" are strict: exactly 95%, 5% or 10 points does not count.
 6. "Stuck" uses exact match, dose 40, unseen frames, mean over 8 seeds in each arm.
 7. "Same side" for the wording about the operator clause: its pooled interval must leave out 0 on the side of the primary result.
Scoring
 8. "First line with code marks removed": empty lines and lines with only a code fence are passed over, then backticks at both ends go.
    A sensitivity row uses the literal first line.
 9. "Known aliases" are the ones listed in canon.py.
10. "Operator clause right" = the gold operator clause is a top-level clause of the answer. An extra clause does not make it wrong.
11. "The rest right" = the other top-level clauses equal the gold ones after all operator clauses are taken out. For 'or', bare names and
    sym:names in the answer also go out, because names count as part of the operator clause.
12. An answer that uses a negative file clause without "test" in it has not used the test exclusion.
13. "Operator missing" = the query can be read and nowhere uses the operator. With filesets.json the search tool must also have accepted it.
14. Broken answers: both wrong; not counted as valid; not counted as over-use.
Gates and controls
15. Gate 3: a cell is one arm at one dose, mean over its seeds, against the mean of all four zero runs.
16. Over-use: main number on the 90 old shapes, where no operator is asked for; also on all 480 items for operators other than the asked one.
17. Gate 2: mean of the four zero runs per operator, more than 30% fails.
Exploratory
18. "Dropping the operator" from an 'or' query: I keep the first name only. The protocol does not say.
19. "Same full file set": number and hash in filesets.json, and both queries accepted.
20. The dose curve has other seeds at each dose, so I also give seeds 0 and 1 at every dose.
21. Baselines: exact match and operator clause by operator. The two baselines are one run each, no interval.
Extra
22. "Closest repair frame": LEAD-NOTES.md does not name it. I fixed it by counting parts (what is searched, dir, repo, file) that differ
    from the three unseen frames of the operator: or_repo, nt_sym_repo, la_err. All distances are printed.
Integrity
23. The protocol and the settings files name no model revision. I compare with the only copies on disk on 30 December 2026.

THINGS IN THE PLAN TO WATCH
 a. The arms differ in variety and in holding the closest frame. The spread arm always has it, the one-frame arm in 2 of 8 runs.
 b. For notest and lang the operator clause is almost a fixed text; for 'or' two of three unseen frames also need a new inner form, sym:A or sym:B.
    So the operator clause score does not mean the same thing for the three operators.
 c. At doses 12 and 160 the one-frame arm has only 2 of the 4 frame combinations. The gap between arms there cannot be set beside dose 40 as if
    only the dose had changed.
 d. The interval speaks about these four frame combinations, not about new source frames.
 e. Only 4 degrees of freedom: a lucky set of close pairs gives a very narrow interval, above all for one operator. Read the seed values too.
 f. The run noise is assumed to be equal in all four pairs.
