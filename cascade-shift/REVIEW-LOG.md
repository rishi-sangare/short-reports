# Review log

30 December 2026, before the freeze and before any main run. No test request has been answered by any model.

| # | Fault | True? | What was done |
|---|---|---|---|
| 1 | The `all` model cancels out of the primary mean | Yes. Checked by algebra and by a test that swaps the `all` row for random numbers. | The primary number is now the rate under `hide_K` minus the mean rate of the same requests under the nine other `hide_J` models. The mean is unchanged. `hide_K` minus `all` is secondary. False alarms in 1,000 made-up runs: 1.5 to 2.9%. PROTOCOL section 5. |
| 2 | "Same files" cannot see a missing filter | Yes. All five counts were reproduced (50, 49, 45, 35 and 27 of 50). | Every second-question number is given under three rules. `score.py` writes the left-out-filter table. **One difference from the critic's advice:** the main rule is "same files and every filter used", not "exact clauses". Exact clauses rejects other spellings of the same search. On the pilot's saved `or_terms` answers it passes 0 of 569 big-model answers, while 155 pass the main rule. Exact clauses is still reported everywhere. PROTOCOL section 4. |
| 3 | The score ignores the stop token | Yes | Two preset sensitivity checks: with the stop token, and with the mean log probability. They do not change the verdict. Section 8 item 8. |
| 4 | Loosely worded `term_in_dir` requests do not affect both conditions equally | Yes. One count was off: 8 test requests, not 10. In the other two the searched word itself is "declarations". In `sym_in_dir` training it is 297 of 322, not 300, once the symbol name is taken out. | Sentence corrected with counts. Two preset sensitivity checks added. The split was not rebuilt. |
| 5 | The two-part split does not add up to the headline | Yes | The text says what it splits, and the split is in its own table beside the difference it belongs to. |
| 6 | A failed start leaves the search server running | Yes | The server is stopped on any failed start. A busy port is refused. The process is checked again after the first search. `tests/test_pipeline.py` covers the first two. |
| 7 | arXiv 2502.04428 was unread | Yes | The text of its section 4.3 was read, and it says what the critic reported. A sentence is in section 10. Its figures were not read. The writer must still do that. |

Also added: `run_main.sh`, `code/gate.py`, and `tests/smoke_main.py`, which runs the whole script in a temporary copy.

Still open, listed in the limits: the main rule accepts a filter with a wrong value, or a shortened error text, if the files found are the same. The ten rises are not fully independent, because each model also serves as a comparison for the other kinds.
