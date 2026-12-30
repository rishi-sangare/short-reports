# Corrections to the plan and the review log

30 December 2026. The first three points were noted before the main run started, the others after it. `PROTOCOL.md` and `REVIEW-LOG.md` are left as they were frozen. None of the points changes a number.

1. They speak of an "independent critic". The critic was a separate AI agent, not a person. The "scout" and the "builder" in section 9 were AI agents too.
2. Section 10 of the plan ends with "What is left for this study to add". That list is too generous, because the plan missed earlier work.
   - Deininger and Slany ([doi:10.3390/jcp6050153](https://doi.org/10.3390/jcp6050153)) are closest in setting. They ran patches for JavaScript and Python cases. 8 of the 112 that removed the flaw broke the normal behaviour.
   - PatchBench ([arXiv:2609.04075](https://arxiv.org/abs/2609.04075)) adds exploit variants and checks of behaviour for C and C++.
   - Ma et al. ([arXiv:2605.28893](https://arxiv.org/abs/2605.28893)) combine several variants of each exploit with tests of function, and report the two failures apart.
   - P2Patch ([arXiv:2610.20245](https://arxiv.org/abs/2610.20245)) attacks a patch again after it has blocked the first exploit.
   - Le et al. ([arXiv:2610.10150](https://arxiv.org/abs/2610.10150)) compare the exploit check with the developer's own test.
   - BAC-Bench ([arXiv:2610.34290](https://arxiv.org/abs/2610.34290)) pairs an exploit program with a test of function for real access-control flaws in web code.

   Only the narrow setting is left: single-file Express handlers, four named local models of 7B to 8B, fixed variants and endpoint tests on the same accepted patches, five samples, intervals over flaws. The plan makes no claim of being first, and there is none.
3. Two rows of the table in section 10 are easy to misread.
   - Vul4Py ([arXiv:2608.00692](https://arxiv.org/abs/2608.00692)): the 15 of 119 patches fail tests of function. They are not surviving exploits.
   - PVBench ([arXiv:2603.06858](https://arxiv.org/abs/2603.06858)): the 42.3% are among patches that had passed tests of function as well as the exploit. So it is not a rate for exploit replay alone.
4. Section 9 says that the old patches are kept in `old_pilot/`. They are not in this package. The README says why.
5. Section 8 says that gate 3 and gate 4 come after the run. Both passed: 540 patches made and graded, and 54 of 54 repeats with the same verdicts.

The README lists the smaller differences between the plan and the code.
