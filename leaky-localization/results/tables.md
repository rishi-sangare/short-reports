## loc: 552 issues, 179 named, 373 other

Headline, all intervals CR2:

| system | gap (filter) | effect (delete the name) | rest | rest inside repositories | rest, frames and copied lines deleted from all issues |
|---|---|---|---|---|---|
| bm25 | 0.117 [-0.001, 0.236] | 0.011 [-0.011, 0.034] | 0.106 [-0.010, 0.223] | 0.114 [-0.003, 0.231] | 0.053 [-0.062, 0.168] |

- bm25: covers 0: a difference between the two methods was not shown. Among the issues of these repositories the two methods differ, but this data does not show that the difference carries over to other repositories. Effect: the 95% interval allows a drop of up to 3.4 points when the name is deleted.

| gate | value | pass |
|---|---|---|
| named_issues | 179 | yes |
| other_issues | 373 | yes |
| name_matcher_uses_the_name | 0.9944 | yes |
| name_is_gone_after_deletion | 0.0 | yes |
| bm25_works | 0.6413 | yes |

| system | all | named | other | named, name deleted | gap | effect | gap minus effect | lost/gained |
|---|---|---|---|---|---|---|---|---|
| bm25 | 0.641 | 0.721 | 0.603 | 0.710 | 0.117 [-0.001, 0.236] | 0.011 [-0.011, 0.034] | 0.106 [-0.010, 0.223] | 3/1 |
| bm25_path10 | 0.650 | 0.732 | 0.611 | 0.715 | 0.121 [0.012, 0.229] | 0.017 [-0.008, 0.041] | 0.104 [-0.012, 0.220] | 4/1 |
| bm25_path40 | 0.645 | 0.721 | 0.609 | 0.704 | 0.112 [-0.006, 0.230] | 0.017 [-0.003, 0.036] | 0.095 [-0.021, 0.211] | 3/0 |
| bm25_binary | 0.578 | 0.665 | 0.536 | 0.654 | 0.129 [0.022, 0.235] | 0.011 [-0.017, 0.039] | 0.117 [0.015, 0.220] | 4/2 |
| bm25_any_gold_in_top5 | 0.726 | 0.760 | 0.711 | 0.743 | 0.049 [-0.062, 0.160] | 0.017 [-0.009, 0.042] | 0.033 [-0.076, 0.141] | 4/1 |
| bm25_reciprocal_rank | 0.567 | 0.636 | 0.533 | 0.619 | 0.103 [0.009, 0.197] | 0.018 [-0.001, 0.036] | 0.086 [-0.006, 0.178] | / |
| bm25_one_gold_file | 0.714 | 0.756 | 0.691 | 0.744 | 0.066 [-0.057, 0.188] | 0.012 [-0.012, 0.036] | 0.054 [-0.066, 0.173] | 3/1 |
| bm25_name_points_to_one_file | 0.641 | 0.722 | 0.603 | 0.710 | 0.118 [-0.000, 0.237] | 0.011 [-0.012, 0.034] | 0.107 [-0.010, 0.224] | 3/1 |
| bm25_no_stem_or_gold_symbol_left | 0.531 | 0.630 | 0.506 | 0.609 | 0.125 [-0.072, 0.322] | 0.022 [-0.024, 0.067] | 0.103 [-0.097, 0.303] | 1/0 |
| bm25_no_module_path_left | 0.632 | 0.707 | 0.597 | 0.695 | 0.109 [-0.012, 0.231] | 0.012 [-0.012, 0.036] | 0.097 [-0.022, 0.217] | 3/1 |
| bm25_no_gold_line_left | 0.601 | 0.685 | 0.580 | 0.674 | 0.106 [-0.018, 0.230] | 0.011 [-0.028, 0.051] | 0.094 [-0.026, 0.215] | 2/1 |
| bm25_no_traceback | 0.657 | 0.754 | 0.626 | 0.746 | 0.129 [0.020, 0.237] | 0.009 [-0.023, 0.041] | 0.119 [0.013, 0.226] | 2/1 |
| bm25_without_init_only | 0.642 | 0.723 | 0.603 | 0.712 | 0.120 [0.001, 0.239] | 0.011 [-0.012, 0.034] | 0.109 [-0.009, 0.226] | 3/1 |
| bm25_bug_reports_only | 0.710 | 0.741 | 0.684 | 0.713 | 0.057 [-0.086, 0.199] | 0.028 [-0.005, 0.061] | 0.029 [-0.108, 0.166] | 3/0 |
| bm25_without_repos_in_verified | 0.626 | 0.711 | 0.582 | 0.699 | 0.129 [0.004, 0.254] | 0.012 [-0.012, 0.036] | 0.117 [-0.006, 0.240] | 3/1 |

Interval check for gap minus effect:

| system | CR2 | repo bootstrap | issue bootstrap | equal weight per repo |
|---|---|---|---|---|
| bm25 | 0.106 [-0.010, 0.223] | 0.106 [0.001, 0.216] | 0.106 [0.024, 0.188] | 0.113 [-0.009, 0.235] |

Controls:

- name_matcher: {"named_orig_acc5": 0.9497, "named_orig_any5": 0.9944, "named_name_deleted_acc5": 0.0, "named_name_deleted_any5": 0.0, "other_orig_acc5": 0.0, "other_orig_any5": 0.0, "other_name_deleted_acc5": 0.0, "other_name_deleted_any5": 0.0}
- bm25_vs_other_name_deleted: {"issues": 64, "drop_name": [0.0312, [0.0, 0.0845]], "drop_control": [-0.0156, [-0.0556, 0.0]], "name_minus_control": [0.0469, [0.0, 0.1111]]}
- bm25_vs_random_words_deleted: {"issues": 179, "drop_name": [0.0112, [-0.0105, 0.0351]], "drop_control": [0.0201, [-0.005, 0.0479]], "name_minus_control": [-0.0089, [-0.039, 0.0214]]}
- bm25_frame_lines_vs_other_lines: {"named": {"issues": 96, "drop_frame_lines": 0.0938, "drop_other_lines": -0.0}, "other": {"issues": 26, "drop_frame_lines": 0.0385, "drop_other_lines": 0.0231}}
- bm25_name_and_symbols: {"named": 0.648, "other": 0.5282, "drop_named": 0.0726, "drop_other": 0.0751, "gap_after": 0.1199}

## verified: 500 issues, 129 named, 371 other

Headline, all intervals CR2:

| system | gap (filter) | effect (delete the name) | rest | rest inside repositories | rest, frames and copied lines deleted from all issues |
|---|---|---|---|---|---|
| bm25 | 0.162 [-0.004, 0.329] | 0.008 [-0.010, 0.025] | 0.155 [-0.027, 0.337] | 0.134 [-0.013, 0.281] | 0.077 [-0.105, 0.259] |
| dense | 0.009 [-0.063, 0.080] | 0.015 [-0.004, 0.035] | -0.007 [-0.078, 0.064] | -0.009 [-0.097, 0.080] | -0.033 [-0.166, 0.101] |
| hybrid | 0.124 [0.039, 0.209] | 0.031 [-0.008, 0.070] | 0.093 [0.021, 0.166] | 0.076 [-0.003, 0.154] | 0.050 [-0.036, 0.135] |

- bm25: covers 0: a difference between the two methods was not shown. Among the issues of these repositories the two methods differ, but this data does not show that the difference carries over to other repositories. Effect: the 95% interval allows a drop of up to 2.5 points when the name is deleted.
- dense: covers 0: a difference between the two methods was not shown. The interval for these repositories only gives the same reading. Effect: the 95% interval allows a drop of up to 3.5 points when the name is deleted.
- hybrid: above 0: filtering overstates what the name itself is worth. The interval for these repositories only gives the same reading. Effect: the 95% interval allows a drop of up to 7.0 points when the name is deleted.

| gate | value | pass |
|---|---|---|
| named_issues | 129 | yes |
| other_issues | 371 | yes |
| name_matcher_uses_the_name | 1.0 | yes |
| name_is_gone_after_deletion | 0.0 | yes |
| bm25_works | 0.678 | yes |

| system | all | named | other | named, name deleted | gap | effect | gap minus effect | lost/gained |
|---|---|---|---|---|---|---|---|---|
| bm25 | 0.678 | 0.798 | 0.636 | 0.791 | 0.162 [-0.004, 0.329] | 0.008 [-0.010, 0.025] | 0.155 [-0.027, 0.337] | 1/0 |
| dense | 0.792 | 0.798 | 0.790 | 0.783 | 0.009 [-0.063, 0.080] | 0.015 [-0.004, 0.035] | -0.007 [-0.078, 0.064] | 2/0 |
| hybrid | 0.776 | 0.868 | 0.744 | 0.837 | 0.124 [0.039, 0.209] | 0.031 [-0.008, 0.070] | 0.093 [0.021, 0.166] | 4/0 |
| bm25_path10 | 0.676 | 0.806 | 0.631 | 0.791 | 0.175 [0.011, 0.340] | 0.015 [-0.008, 0.039] | 0.160 [-0.012, 0.332] | 2/0 |
| bm25_path40 | 0.684 | 0.814 | 0.639 | 0.814 | 0.175 [0.009, 0.341] | 0.000 [-0.000, 0.000] | 0.175 [0.009, 0.341] | 1/1 |
| bm25_binary | 0.616 | 0.744 | 0.571 | 0.713 | 0.173 [-0.058, 0.404] | 0.031 [-0.016, 0.078] | 0.142 [-0.100, 0.384] | 6/2 |
| bm25_any_gold_in_top5 | 0.754 | 0.876 | 0.712 | 0.868 | 0.164 [0.033, 0.296] | 0.008 [-0.017, 0.033] | 0.157 [0.034, 0.280] | 1/0 |
| bm25_reciprocal_rank | 0.594 | 0.728 | 0.547 | 0.718 | 0.181 [0.110, 0.252] | 0.010 [-0.008, 0.028] | 0.171 [0.094, 0.247] | / |
| dense_any_gold_in_top5 | 0.872 | 0.899 | 0.863 | 0.884 | 0.037 [-0.083, 0.156] | 0.015 [-0.004, 0.035] | 0.021 [-0.085, 0.127] | 2/0 |
| dense_reciprocal_rank | 0.712 | 0.766 | 0.693 | 0.750 | 0.073 [-0.035, 0.180] | 0.016 [-0.013, 0.045] | 0.057 [-0.038, 0.152] | / |
| hybrid_any_gold_in_top5 | 0.856 | 0.954 | 0.822 | 0.930 | 0.131 [0.022, 0.240] | 0.023 [-0.026, 0.072] | 0.108 [0.000, 0.216] | 3/0 |
| hybrid_reciprocal_rank | 0.713 | 0.828 | 0.673 | 0.815 | 0.155 [0.086, 0.224] | 0.013 [0.005, 0.021] | 0.142 [0.073, 0.211] | / |
| bm25_one_gold_file | 0.742 | 0.881 | 0.695 | 0.881 | 0.186 [0.039, 0.333] | 0.000 [0.000, 0.000] | 0.186 [0.039, 0.333] | 0/0 |
| bm25_name_points_to_one_file | 0.677 | 0.797 | 0.636 | 0.789 | 0.161 [-0.008, 0.330] | 0.008 [-0.010, 0.025] | 0.153 [-0.032, 0.338] | 1/0 |
| bm25_no_stem_or_gold_symbol_left | 0.529 | 0.809 | 0.485 | 0.762 | 0.325 [0.105, 0.544] | 0.048 [-0.066, 0.161] | 0.277 [0.030, 0.524] | 1/0 |
| bm25_no_module_path_left | 0.670 | 0.812 | 0.619 | 0.803 | 0.193 [0.013, 0.374] | 0.009 [-0.011, 0.028] | 0.184 [-0.013, 0.382] | 1/0 |
| bm25_no_gold_line_left | 0.651 | 0.827 | 0.623 | 0.808 | 0.204 [0.003, 0.405] | 0.019 [-0.023, 0.062] | 0.185 [-0.057, 0.426] | 1/0 |
| bm25_no_traceback | 0.687 | 0.875 | 0.649 | 0.861 | 0.226 [0.048, 0.405] | 0.014 [-0.017, 0.045] | 0.212 [0.007, 0.418] | 1/0 |
| bm25_without_init_only | 0.676 | 0.794 | 0.636 | 0.786 | 0.158 [-0.013, 0.328] | 0.008 [-0.010, 0.026] | 0.150 [-0.037, 0.337] | 1/0 |
| dense_one_gold_file | 0.865 | 0.881 | 0.860 | 0.862 | 0.021 [-0.124, 0.166] | 0.018 [-0.006, 0.043] | 0.003 [-0.128, 0.133] | 2/0 |
| dense_name_points_to_one_file | 0.792 | 0.797 | 0.790 | 0.781 | 0.007 [-0.062, 0.076] | 0.016 [-0.004, 0.036] | -0.009 [-0.077, 0.060] | 2/0 |
| dense_no_stem_or_gold_symbol_left | 0.693 | 0.762 | 0.682 | 0.762 | 0.080 [-0.129, 0.289] | 0.000 [0.000, 0.000] | 0.080 [-0.129, 0.289] | 0/0 |
| dense_no_module_path_left | 0.780 | 0.786 | 0.777 | 0.769 | 0.009 [-0.075, 0.093] | 0.017 [-0.005, 0.039] | -0.008 [-0.089, 0.072] | 2/0 |
| dense_no_gold_line_left | 0.787 | 0.827 | 0.781 | 0.827 | 0.046 [-0.020, 0.112] | 0.000 [0.000, 0.000] | 0.046 [-0.020, 0.112] | 0/0 |
| dense_no_traceback | 0.799 | 0.819 | 0.794 | 0.819 | 0.025 [-0.090, 0.140] | 0.000 [0.000, 0.000] | 0.025 [-0.090, 0.140] | 0/0 |
| dense_without_init_only | 0.791 | 0.794 | 0.790 | 0.778 | 0.004 [-0.064, 0.072] | 0.016 [-0.005, 0.036] | -0.012 [-0.079, 0.055] | 2/0 |
| hybrid_one_gold_file | 0.844 | 0.945 | 0.810 | 0.917 | 0.135 [0.017, 0.254] | 0.028 [-0.031, 0.086] | 0.107 [-0.007, 0.222] | 3/0 |
| hybrid_name_points_to_one_file | 0.776 | 0.867 | 0.744 | 0.836 | 0.123 [0.037, 0.209] | 0.031 [-0.008, 0.070] | 0.092 [0.019, 0.165] | 4/0 |
| hybrid_no_stem_or_gold_symbol_left | 0.621 | 0.905 | 0.576 | 0.857 | 0.329 [0.124, 0.534] | 0.048 [-0.127, 0.223] | 0.281 [0.107, 0.456] | 1/0 |
| hybrid_no_module_path_left | 0.762 | 0.863 | 0.726 | 0.829 | 0.138 [0.040, 0.235] | 0.034 [-0.009, 0.078] | 0.103 [0.021, 0.186] | 4/0 |
| hybrid_no_gold_line_left | 0.745 | 0.846 | 0.730 | 0.827 | 0.117 [0.012, 0.221] | 0.019 [-0.023, 0.062] | 0.097 [-0.026, 0.221] | 1/0 |
| hybrid_no_traceback | 0.770 | 0.875 | 0.749 | 0.847 | 0.126 [0.002, 0.251] | 0.028 [-0.045, 0.100] | 0.099 [-0.023, 0.220] | 2/0 |
| hybrid_without_init_only | 0.775 | 0.865 | 0.744 | 0.833 | 0.121 [0.035, 0.207] | 0.032 [-0.008, 0.071] | 0.089 [0.016, 0.163] | 4/0 |

Interval check for gap minus effect:

| system | CR2 | repo bootstrap | issue bootstrap | equal weight per repo |
|---|---|---|---|---|
| bm25 | 0.155 [-0.027, 0.337] | 0.155 [0.092, 0.306] | 0.155 [0.070, 0.237] | 0.179 [0.018, 0.340] |
| dense | -0.007 [-0.078, 0.064] | -0.007 [-0.076, 0.030] | -0.007 [-0.091, 0.072] | -0.066 [-0.233, 0.102] |
| hybrid | 0.093 [0.021, 0.166] | 0.093 [0.036, 0.155] | 0.093 [0.014, 0.169] | 0.060 [-0.087, 0.207] |

Controls:

- name_matcher: {"named_orig_acc5": 0.8527, "named_orig_any5": 1.0, "named_name_deleted_acc5": 0.0, "named_name_deleted_any5": 0.0, "other_orig_acc5": 0.0, "other_orig_any5": 0.0, "other_name_deleted_acc5": 0.0, "other_name_deleted_any5": 0.0}
- bm25_vs_other_name_deleted: {"issues": 49, "drop_name": [0.0, [0.0, 0.0]], "drop_control": [-0.0449, [-0.0818, 0.0286]], "name_minus_control": [0.0449, [-0.0286, 0.0818]]}
- bm25_vs_random_words_deleted: {"issues": 129, "drop_name": [0.0078, [0.0, 0.0143]], "drop_control": [0.0109, [-0.0078, 0.0384]], "name_minus_control": [-0.0031, [-0.0369, 0.0108]]}
- bm25_frame_lines_vs_other_lines: {"named": {"issues": 81, "drop_frame_lines": 0.1235, "drop_other_lines": -0.0321}, "other": {"issues": 39, "drop_frame_lines": 0.0, "drop_other_lines": 0.0103}}
- bm25_name_and_symbols: {"named": 0.6744, "other": 0.531, "drop_named": 0.124, "drop_other": 0.1051, "gap_after": 0.1434}
- dense_vs_other_name_deleted: {"issues": 49, "drop_name": [0.0408, [0.0, 0.093]], "drop_control": [0.0, [0.0, 0.0]], "name_minus_control": [0.0408, [0.0, 0.093]]}
- dense_vs_random_words_deleted: {"issues": 129, "drop_name": [0.0155, [0.0, 0.0308]], "drop_control": [0.0109, [-0.0164, 0.0217]], "name_minus_control": [0.0047, [-0.0067, 0.0286]]}
- dense_frame_lines_vs_other_lines: {"named": {"issues": 81, "drop_frame_lines": 0.0247, "drop_other_lines": 0.0099}, "other": {"issues": 39, "drop_frame_lines": -0.0256, "drop_other_lines": 0.0205}}
- dense_name_and_symbols: {"named": 0.6899, "other": 0.6604, "drop_named": 0.1085, "drop_other": 0.1294, "gap_after": 0.0295}

## gots: 311 issues, 135 named, 176 other

Headline, all intervals CR2:

| system | gap (filter) | effect (delete the name) | rest | rest inside repositories | rest, frames and copied lines deleted from all issues |
|---|---|---|---|---|---|
| bm25 | 0.187 [0.042, 0.333] | 0.037 [-0.005, 0.080] | 0.150 [0.012, 0.288] | 0.133 [-0.029, 0.295] | 0.136 [-0.000, 0.271] |
| dense | 0.241 [0.167, 0.316] | 0.015 [-0.028, 0.057] | 0.226 [0.141, 0.312] | 0.225 [0.143, 0.306] | 0.226 [0.141, 0.312] |
| hybrid | 0.181 [0.078, 0.284] | 0.007 [-0.024, 0.038] | 0.174 [0.087, 0.261] | 0.172 [0.051, 0.292] | 0.174 [0.087, 0.261] |

- bm25: above 0: filtering overstates what the name itself is worth. The interval for these repositories only gives the same reading. Effect: the 95% interval allows a drop of up to 8.0 points when the name is deleted.
- dense: above 0: filtering overstates what the name itself is worth. The interval for these repositories only gives the same reading. Effect: the 95% interval allows a drop of up to 5.7 points when the name is deleted.
- hybrid: above 0: filtering overstates what the name itself is worth. The interval for these repositories only gives the same reading. Effect: the 95% interval allows a drop of up to 3.8 points when the name is deleted.

| system | all | named | other | named, name deleted | gap | effect | gap minus effect | lost/gained |
|---|---|---|---|---|---|---|---|---|
| bm25 | 0.649 | 0.756 | 0.568 | 0.719 | 0.187 [0.042, 0.333] | 0.037 [-0.005, 0.080] | 0.150 [0.012, 0.288] | 7/2 |
| dense | 0.582 | 0.719 | 0.477 | 0.704 | 0.241 [0.167, 0.316] | 0.015 [-0.028, 0.057] | 0.226 [0.141, 0.312] | 3/1 |
| hybrid | 0.675 | 0.778 | 0.597 | 0.770 | 0.181 [0.078, 0.284] | 0.007 [-0.024, 0.038] | 0.174 [0.087, 0.261] | 2/1 |
| bm25_path10 | 0.640 | 0.748 | 0.557 | 0.719 | 0.191 [0.043, 0.340] | 0.030 [-0.025, 0.084] | 0.162 [0.024, 0.300] | 6/2 |
| bm25_path40 | 0.640 | 0.741 | 0.562 | 0.719 | 0.178 [0.045, 0.312] | 0.022 [-0.020, 0.064] | 0.156 [0.021, 0.291] | 4/1 |
| bm25_binary | 0.576 | 0.681 | 0.494 | 0.659 | 0.187 [0.082, 0.292] | 0.022 [-0.013, 0.057] | 0.165 [0.050, 0.280] | 4/1 |
| bm25_any_gold_in_top5 | 0.791 | 0.852 | 0.744 | 0.830 | 0.107 [-0.008, 0.223] | 0.022 [-0.021, 0.065] | 0.085 [-0.028, 0.199] | 4/1 |
| bm25_reciprocal_rank | 0.677 | 0.773 | 0.604 | 0.750 | 0.170 [0.061, 0.278] | 0.023 [-0.000, 0.046] | 0.147 [0.040, 0.253] | / |
| dense_any_gold_in_top5 | 0.759 | 0.852 | 0.688 | 0.844 | 0.164 [0.072, 0.257] | 0.007 [-0.023, 0.038] | 0.157 [0.068, 0.246] | 2/1 |
| dense_reciprocal_rank | 0.588 | 0.670 | 0.525 | 0.672 | 0.146 [0.039, 0.252] | -0.002 [-0.012, 0.008] | 0.148 [0.040, 0.255] | / |
| hybrid_any_gold_in_top5 | 0.846 | 0.911 | 0.795 | 0.904 | 0.116 [0.050, 0.181] | 0.007 [-0.010, 0.024] | 0.108 [0.051, 0.166] | 1/0 |
| hybrid_reciprocal_rank | 0.693 | 0.752 | 0.647 | 0.735 | 0.105 [0.007, 0.202] | 0.017 [-0.012, 0.045] | 0.088 [0.011, 0.164] | / |
| bm25_one_gold_file | 0.774 | 0.838 | 0.716 | 0.818 | 0.123 [-0.033, 0.279] | 0.020 [-0.037, 0.077] | 0.103 [-0.050, 0.256] | 3/1 |
| bm25_name_points_to_one_file | 0.647 | 0.752 | 0.568 | 0.714 | 0.184 [0.039, 0.328] | 0.038 [-0.006, 0.081] | 0.146 [0.008, 0.284] | 7/2 |
| bm25_no_stem_or_gold_symbol_left | 0.569 | 0.679 | 0.531 | 0.536 | 0.148 [-0.123, 0.419] | 0.143 [0.052, 0.234] | 0.005 [-0.253, 0.263] | 4/0 |
| bm25_no_module_path_left | 0.649 | 0.756 | 0.568 | 0.719 | 0.187 [0.042, 0.333] | 0.037 [-0.005, 0.080] | 0.150 [0.012, 0.288] | 7/2 |
| bm25_no_gold_line_left | 0.619 | 0.729 | 0.548 | 0.682 | 0.181 [0.055, 0.306] | 0.047 [-0.001, 0.095] | 0.134 [0.015, 0.254] | 6/1 |
| bm25_no_traceback | 0.649 | 0.756 | 0.568 | 0.719 | 0.187 [0.042, 0.333] | 0.037 [-0.005, 0.080] | 0.150 [0.012, 0.288] | 7/2 |
| bm25_without_init_only | 0.649 | 0.756 | 0.568 | 0.719 | 0.187 [0.042, 0.333] | 0.037 [-0.005, 0.080] | 0.150 [0.012, 0.288] | 7/2 |
| dense_one_gold_file | 0.745 | 0.849 | 0.651 | 0.838 | 0.197 [0.077, 0.318] | 0.010 [-0.032, 0.052] | 0.187 [0.072, 0.302] | 2/1 |
| dense_name_points_to_one_file | 0.583 | 0.722 | 0.477 | 0.707 | 0.244 [0.165, 0.324] | 0.015 [-0.028, 0.058] | 0.230 [0.139, 0.320] | 3/1 |
| dense_no_stem_or_gold_symbol_left | 0.422 | 0.500 | 0.395 | 0.500 | 0.105 [-0.083, 0.293] | 0.000 [0.000, 0.000] | 0.105 [-0.083, 0.293] | 0/0 |
| dense_no_module_path_left | 0.582 | 0.719 | 0.477 | 0.704 | 0.241 [0.167, 0.316] | 0.015 [-0.028, 0.057] | 0.226 [0.141, 0.312] | 3/1 |
| dense_no_gold_line_left | 0.560 | 0.729 | 0.452 | 0.720 | 0.277 [0.184, 0.370] | 0.009 [-0.041, 0.060] | 0.268 [0.167, 0.369] | 2/1 |
| dense_no_traceback | 0.582 | 0.719 | 0.477 | 0.704 | 0.241 [0.167, 0.316] | 0.015 [-0.028, 0.057] | 0.226 [0.141, 0.312] | 3/1 |
| dense_without_init_only | 0.582 | 0.719 | 0.477 | 0.704 | 0.241 [0.167, 0.316] | 0.015 [-0.028, 0.057] | 0.226 [0.141, 0.312] | 3/1 |
| hybrid_one_gold_file | 0.822 | 0.889 | 0.761 | 0.879 | 0.127 [0.042, 0.213] | 0.010 [-0.013, 0.033] | 0.117 [0.041, 0.194] | 1/0 |
| hybrid_name_points_to_one_file | 0.673 | 0.774 | 0.597 | 0.767 | 0.178 [0.076, 0.280] | 0.007 [-0.024, 0.039] | 0.170 [0.085, 0.256] | 2/1 |
| hybrid_no_stem_or_gold_symbol_left | 0.587 | 0.607 | 0.580 | 0.607 | 0.027 [-0.232, 0.285] | 0.000 [-0.155, 0.155] | 0.027 [-0.202, 0.256] | 1/1 |
| hybrid_no_module_path_left | 0.675 | 0.778 | 0.597 | 0.770 | 0.181 [0.078, 0.284] | 0.007 [-0.024, 0.038] | 0.174 [0.087, 0.261] | 2/1 |
| hybrid_no_gold_line_left | 0.659 | 0.785 | 0.578 | 0.766 | 0.207 [0.103, 0.310] | 0.019 [-0.010, 0.047] | 0.188 [0.086, 0.290] | 2/0 |
| hybrid_no_traceback | 0.675 | 0.778 | 0.597 | 0.770 | 0.181 [0.078, 0.284] | 0.007 [-0.024, 0.038] | 0.174 [0.087, 0.261] | 2/1 |
| hybrid_without_init_only | 0.675 | 0.778 | 0.597 | 0.770 | 0.181 [0.078, 0.284] | 0.007 [-0.024, 0.038] | 0.174 [0.087, 0.261] | 2/1 |

Interval check for gap minus effect:

| system | CR2 | repo bootstrap | issue bootstrap | equal weight per repo |
|---|---|---|---|---|
| bm25 | 0.150 [0.012, 0.288] | 0.150 [0.036, 0.269] | 0.150 [0.045, 0.253] | 0.117 [-0.030, 0.264] |
| dense | 0.226 [0.141, 0.312] | 0.226 [0.157, 0.300] | 0.226 [0.120, 0.332] | 0.215 [0.126, 0.304] |
| hybrid | 0.174 [0.087, 0.261] | 0.174 [0.095, 0.247] | 0.174 [0.072, 0.276] | 0.162 [0.043, 0.281] |

Controls:

- name_matcher: {"named_orig_acc5": 0.8593, "named_orig_any5": 1.0, "named_name_deleted_acc5": 0.0, "named_name_deleted_any5": 0.0, "other_orig_acc5": 0.0, "other_orig_any5": 0.0, "other_name_deleted_acc5": 0.0, "other_name_deleted_any5": 0.0}
- bm25_vs_other_name_deleted: {"issues": 28, "drop_name": [0.0357, [0.0, 0.1304]], "drop_control": [0.0357, [0.0, 0.1304]], "name_minus_control": [0.0, [0.0, 0.0]]}
- bm25_vs_random_words_deleted: {"issues": 135, "drop_name": [0.037, [0.0, 0.0732]], "drop_control": [0.0163, [0.0041, 0.029]], "name_minus_control": [0.0207, [-0.0085, 0.0491]]}
- bm25_frame_lines_vs_other_lines: {"named": {"issues": 31, "drop_frame_lines": 0.0323, "drop_other_lines": -0.0129}, "other": {"issues": 10, "drop_frame_lines": 0.0, "drop_other_lines": 0.0}}
- bm25_name_and_symbols: {"named": 0.6741, "other": 0.5227, "drop_named": 0.0815, "drop_other": 0.0455, "gap_after": 0.1513}
- dense_vs_other_name_deleted: {"issues": 28, "drop_name": [0.0357, [0.0, 0.1071]], "drop_control": [0.0, [0.0, 0.0]], "name_minus_control": [0.0357, [0.0, 0.1071]]}
- dense_vs_random_words_deleted: {"issues": 135, "drop_name": [0.0148, [-0.0175, 0.0526]], "drop_control": [0.0089, [-0.0098, 0.027]], "name_minus_control": [0.0059, [-0.0261, 0.0409]]}
- dense_frame_lines_vs_other_lines: {"named": {"issues": 31, "drop_frame_lines": 0.0, "drop_other_lines": -0.0323}, "other": {"issues": 10, "drop_frame_lines": 0.0, "drop_other_lines": 0.0}}
- dense_name_and_symbols: {"named": 0.5926, "other": 0.4148, "drop_named": 0.1259, "drop_other": 0.0625, "gap_after": 0.1778}
