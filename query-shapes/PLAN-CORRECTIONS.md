# Corrections to the plan and the review log

30 December 2026. Written while the training was running, before any result of the two arms was opened. `PROTOCOL.md` and `REVIEW-LOG.md` are left as they were frozen. Nothing here changes the plan, the code or the data.

1. The review log speaks of an "independent reviewer", and the plan of a "scout". Both were separate AI agents, not people.
2. The step that writes the requests was stopped by hand at 16:39 after 2,016 rows, and started again at 18:01 from the saved rows. The other 943 rows were written then. The later batches may be grouped differently from a run without a stop. No training had started, and the writer does not know which arm a row will go to.
3. A gain from spreading would not show that variety itself is the cause. The spread arm always holds the repair frame that is closest to the unseen frames. The one-frame arm holds it in only 2 of its 8 runs for each operator. So a gain may come from one helpful frame. The plan says only that some repair frames are closer than others. The closest frames were named in the recheck before the results existed: `or_repo`, `nt_sym_repo` and `la_err`.
4. The dose curve of the one-frame arm mixes dose and frame. At 12 and 160 examples this arm has only seeds 0 and 1, so two of the four frame combinations, and the closest frame is in 1 of 2 runs for each operator. At 40 examples it has all four combinations. The gap between the arms at 12 or 160 cannot be set beside the gap at 40 as if only the dose had changed.
5. The section "What is already known" misses four papers.
   - Moisio et al. ([arXiv:2609.13144](https://arxiv.org/abs/2609.13144)) show, in small models trained from scratch, that variety among known items helps a held-out item, and more data of the same structure does not.
   - Pruthi et al. ([arXiv:2611.13498](https://arxiv.org/abs/2611.13498)) find, also in small models, that accuracy falls as the positions of known functions differ more between training and test.
   - Wilson et al. ([arXiv:2311.04900](https://arxiv.org/abs/2311.04900)) tune pretrained models on a new word in one sentence frame and test it in others, with mixed success.
   - Stengel-Eskin et al. ([arXiv:2205.12228](https://arxiv.org/abs/2205.12228)) find that a fixed number of examples for a new symbol often works less well as the rest of the training set grows.
6. The plan quotes 3.5% on unseen constructs from SoraniSQL ([doi:10.21203/rs.3.rs-11715844/v1](https://doi.org/10.21203/rs.3.rs-11715844/v1)). This is 7 of 200 questions, all from one construct. Both numbers quoted from that paper are execution accuracy, not exact match. The review log says that the paper is not in the reference indexes. By its DOI it is found there now.
7. The plan and the settings files name no revision of the two models. The README gives the revisions that were on disk.

The README lists the smaller differences between the plan and the code.
