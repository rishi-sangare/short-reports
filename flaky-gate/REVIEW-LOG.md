# Review log

30 December 2026. An independent reviewer read the first draft of the plan and code and named eight faults. Each was checked before anything was changed. No pilot or main conversation had been given to a model, and no score of an edited prompt had been seen. All eight are true.

| # | Fault | True? | What was done |
|---|---|---|---|
| 1 | Close prior papers are missing | Yes | Three papers read and cited. Question 1 is now called a replication |
| 2 | "More than reruns" is not what the test shows | Yes | The size is the headline. That sentence needs its own interval |
| 3 | The smallest relevant size does not fit the gate | Yes | 0.02 became 0.005, explained as lost conversations. "Fair noise estimate" is gone |
| 4 | The four development results are not four looks | Yes | Said in section 13. Power at low noise added. Wording about repeats fixed now |
| 5 | Chance can switch off a guard | Yes | Upper pilot limit is now 98% |
| 6 | Question 3 rests on single noisy runs | Yes | Temperature 0 is the main reading. No yes or no at 0.7 |
| 7 | The second model's time is overestimated | Yes | Time comes from the 3B's own speed. Runs cut to make room |
| 8 | The interval treats 50 scenarios as 100 | Yes | Scenarios are drawn, both copies together. The message overlap is stated |

## 1. Prior work

Checked: Maiti and Chowdhury 2026 and AgentDiff were read in full. Of arXiv:2605.10516 the paper itself and the appendices on runs, results and strength were read, not every proof and prompt example. In AgentAssay (arXiv:2603.02601), which the first draft left open, the parts on mutation, gates, experiments and limits were read, and the rest was searched for block rates, paired tests and prompt edits. The quote "substantially larger" is in Maiti and Chowdhury, section 5.3, about LLaMA-3-8B and Qwen2.5-7B.

Done: section 14 rewritten. The contribution is now the size in gate terms, questions 2 and 3.

## 2. What the test shows

Checked: the expected value of the measure is the squared change in pass chance, so any change at all makes it positive. In simulations with an added part of 0.02 and a rerun part of 0.07, the test was significant in over 99% of trials, while the edits added far less than the reruns.

Done: `stats.added_against_rerun` gives X (added by edits), Y (reruns), X minus Y and X / Y with intervals from the same draws. "More than reruns" is written only if the whole interval of X minus Y is above 0. In none of the simulated worlds of `power.py` was it, where edits always added less than reruns or about as much.

## 3. Smallest relevant size

Checked with new simulations: one conversation always lost by half of the edits gives X = 0.005. Under the new rule the "none found, 0.005 or more is unlikely" row came out in none of 1,200 such trials.

Done: 0.005. The block rates of harmless edits and reruns now come with an interval for their difference. The reviewer would allow "a fair noise estimate" from that comparison. We went further and never write it, because the interval is about 50 to 56 points wide in simulations and cannot carry it.

Cost: with 7% rerun disagreement, a true zero is reported as "not ruled out" in 78% of trials. This stays a limit.

## 4. Development results and low noise

Checked from the raw files: 41 and 46 shared scripts with equal seeds and equal text; 38 shared scripts with other seeds, 1 changed result.

Done: `power.py` now runs at 7%, 3% and 1% rerun disagreement, and also with lost conversations instead of spread effects. Results are in section 7. If the two pilot runs differ on 0 or 1 of 40, `PILOT.json` records it, `analyze.py` leaves out the table on repeats, and the paper uses the sentence in section 8.

## 5. Pilot limit

Checked: if the true rate is 92% and both pilot runs repeat, the chance of passing the old limit of 95% is about 16%. For the new limit it is about 4%.

Done: 98%, so at most 1 failure in 80. The arm without grounding is kept above that only.

## 6. Regressions

Done: base runs in block A cut from 8 to 6, regressions at 0.7 stay at one run and are given as a drop with an interval. The main reading is block B: how many of the same 12 harmless edits lose at least as many conversations. The flags at 0.7 are deleted from the code. The regressions were not run twice at 0.7, because the time goes to the second model.

Cost: power at X = 0.011 and 7% noise falls from 89% to 81%. Nothing can be said about types of regression.

## 7. Time for the second model

Checked: 375 against 521 ms per call in `data/timing_smoke.json`.

Done: the second base run in B and in C is now a check on 25 conversations. The time for C is block B's real time per conversation, scaled by 0.72. At 0.52, 0.565 and 0.63 s per 7B call, A, B and C together take about 150, 163 and 181 minutes, so C should start unless the machine is very busy. The limit of 170 minutes did not change. If C does not run, the title and abstract call it a one-model study.

## 8. Scenarios

Checked: 50 scenarios with 2 conversations each. 34 of 206 messages in the main set that are not a plain yes also occur in the development set. The pilot set has 12 of 79.

Done: every interval over conversations now draws scenarios. The old interval is reported beside the main one. The overlap is in sections 3 and 12. The data was not changed.

## Other changes

- `run_main.sh` runs everything. It takes the chip lock once per model step, writes `logs/main.log`, and stops on a failed port check or pilot.
- The port check now ends with an error if one raw text differs. A pilot that says stop now ends with an error too.
- `run_main.sh`, `data/timing_smoke.json` and the package versions are in the freeze.
- `tests/path_smoke.py` runs the real script in a temporary copy on development conversations.

## Still open

- Before publishing: check both Qwen licences, and correct the README line in the original repository that calls `change-product` flaky.

## Final checks

- `tests/test_all.py`: all pass. `tests/oracle.ts`: 190 of 190. Rebuilding the data and prompts gives the same files.
- `tests/path_smoke.py`, 30 December: passed, 118 s on the chip in six steps. Both repeat checks were exact. The 3B took 0.73 of the 7B's time per call, against 0.72 in the plan.
- Output of the smoke tests is deleted, so `run_main.sh` starts clean. `raw/dev-*` stays, because section 13 cites it.
