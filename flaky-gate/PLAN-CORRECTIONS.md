# Corrections to the plan and the review log

30 December 2026, after the run. `PROTOCOL.md` and `REVIEW-LOG.md` are left as they were frozen. Four things in them need a correction. None changes a number.

1. They speak of an "outside review" and an "independent reviewer". The reviewer was a separate AI agent, not a person.
2. Section 14 of the plan says: "New here is only that the outcome is the end result of an agent." This is too strong, because earlier work exists.
   - Chen et al. ([arXiv:2608.22331](https://arxiv.org/abs/2608.22331)) compare reruns with harmless prompt changes for tool calls. The plan missed this paper.
   - Rabanser et al. ([arXiv:2602.16666](https://arxiv.org/abs/2602.16666)) rerun and reword whole agent tasks, as two separate scores.
   - Lin and Liu ([arXiv:2606.26356](https://arxiv.org/abs/2606.26356)) change parts of the prompt of a deployed agent.
   - Messing ([arXiv:2604.11581](https://arxiv.org/abs/2604.11581)) shows that the error from one fixed prompt does not shrink with more data.
   - The README of [evalgate](https://github.com/Kage7047/evalgate) reports, from simulation, that a gate on any drop blocks 44% of unchanged versions.

   - Kansal ([arXiv:2612.45641](https://arxiv.org/abs/2612.45641)) ran 13 changes to a benchmark shop agent, two of them meant to do nothing, ten times each at temperature 0. It appeared two days before the plan and was found after the runs. It is the closest work to the question about gates.

   What this study adds is one measurement on one toy agent: how often a merge gate blocks prompt edits meant to keep the meaning, with planted regressions beside them. The plan's "we found no earlier measurement" holds for a limited search only.
3. The plan says that Raj et al. ([arXiv:2605.10516](https://arxiv.org/abs/2605.10516)) used three repeated trials per prompt. Section 5.1 of that paper says one base trial and three changed variants. Its checklist says three trials per prompt. So no number of trials should be quoted from it.
4. Section 13 of the plan says that no regression's score had been looked at. But the wording of `bad-merge-1` comes from an old demonstration in the public agent repository, where it had already failed the gate.

The README lists the smaller differences between the plan and the code.
