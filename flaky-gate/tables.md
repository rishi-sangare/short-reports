# Tables made by analyze.py

## Primary (block A, points of disagreement out of 100)
Edits added 1.14 points of disagreement on top of 5.59 points from reruns (ratio 0.20, 95% interval 0.00 to 0.50).

| measure | value |
|---|---|
| added by edits (X) | 1.14 |
| 95% interval, scenarios drawn again | 0.01 to 2.60 |
| 95% interval, single conversations drawn again | -0.11 to 2.66 |
| reruns (Y) | 5.59 (2.72 to 8.94) |
| X minus Y | -4.45 (-7.84 to -1.69) |
| edits moved results more than reruns | False |
| one-sided permutation p | 0.00215 |
| conclusion | edits_add_disagreement |

## Each edit (block A, exploratory)
| edit | type | scores | shift | excess |
|---|---|---|---|---|
| order-2 | intent_order | 0.88, 0.86 | -0.013 | -0.0030 |
| order-5 | intent_order | 0.90, 0.87 | 0.002 | 0.0103 |
| order-6 | intent_order | 0.90, 0.90 | 0.017 | 0.0153 |
| block-1 | catalog_example_order | 0.87, 0.89 | -0.003 | 0.0187 |
| block-2 | catalog_example_order | 0.91, 0.89 | 0.017 | 0.0453 |
| block-6 | catalog_example_order | 0.86, 0.84 | -0.033 | 0.0320 |
| word-1 | rewording | 0.90, 0.91 | 0.022 | 0.0020 |
| word-3 | rewording | 0.89, 0.91 | 0.017 | -0.0063 |
| word-4 | rewording | 0.87, 0.86 | -0.018 | 0.0153 |
| layout-1 | layout | 0.90, 0.91 | 0.022 | 0.0003 |
| layout-3 | layout | 0.91, 0.89 | 0.017 | 0.0020 |
| layout-4 | layout | 0.85, 0.88 | -0.018 | 0.0053 |

## Gates (block A, exploratory)
| gate | reruns blocked | harmless edits blocked | difference | 95% interval |
|---|---|---|---|---|
| any_drop | 14/30 (0.47) | 61/144 (0.42) | -0.04 | -0.31 to 0.25 |
| paired_test | 4/30 (0.13) | 4/144 (0.03) | -0.11 | -0.37 to 0.08 |
| new_critical | 5/30 (0.17) | 20/144 (0.14) | -0.03 | -0.35 to 0.29 |

## Margin by runs per side (model-based, exploratory)
| runs | reruns only | with harmless edits |
|---|---|---|
| 1 | 0.039 | 0.044 |
| 2 | 0.027 | 0.035 |
| 3 | 0.022 | 0.031 |
| 5 | 0.017 | 0.028 |
| 10 | 0.012 | 0.025 |
| 20 | 0.009 | 0.024 |
| 100 | 0.004 | 0.023 |

## Planted regressions at 0.7 (block A, one run each, exploratory)
| version | drop | 95% interval | critical | any_drop | paired_test | new_critical |
|---|---|---|---|---|---|---|
| bad-rule-1 | 0.003 | -0.027 to 0.035 | [3] | 0.67 | 0.00 | 0.00 |
| bad-merge-1 | 0.063 | 0.002 to 0.137 | [8] | 1.00 | 0.67 | 1.00 |
| bad-examples-1 | 0.043 | -0.013 to 0.107 | [3] | 0.83 | 0.17 | 0.00 |
| bad-catalog-1 | -0.007 | -0.075 to 0.062 | [3] | 0.33 | 0.00 | 0.00 |

## Temperature 0, B_and_D (exploratory)
Base score: 0.92. Repeat check: {'conversations': 25, 'flipped': 0, 'with_any_text_change': 0, 'exact': True}

| version | group | score | change | lost | gained | critical | harmless edits (of 12) with as large a drop | any_drop | paired_test | new_critical |
|---|---|---|---|---|---|---|---|---|---|---|
| order-2 | harmless | 0.90 | -0.02 | 4 | 2 | 2 |  | True | False | False |
| order-5 | harmless | 0.92 | 0.00 | 1 | 1 | 2 |  | False | False | False |
| order-6 | harmless | 0.91 | -0.01 | 2 | 1 | 2 |  | True | False | False |
| block-1 | harmless | 0.92 | 0.00 | 1 | 1 | 3 |  | False | False | False |
| block-2 | harmless | 0.92 | 0.00 | 2 | 2 | 3 |  | False | False | False |
| block-6 | harmless | 0.86 | -0.06 | 6 | 0 | 3 |  | True | True | False |
| word-1 | harmless | 0.92 | 0.00 | 0 | 0 | 3 |  | False | False | False |
| word-3 | harmless | 0.90 | -0.02 | 2 | 0 | 3 |  | True | False | False |
| word-4 | harmless | 0.89 | -0.03 | 3 | 0 | 4 |  | True | False | True |
| layout-1 | harmless | 0.92 | 0.00 | 0 | 0 | 3 |  | False | False | False |
| layout-3 | harmless | 0.90 | -0.02 | 2 | 0 | 3 |  | True | False | False |
| layout-4 | harmless | 0.91 | -0.01 | 1 | 0 | 3 |  | True | False | False |
| bad-rule-1 | regression | 0.87 | -0.05 | 5 | 0 | 3 | 1 | True | True | False |
| bad-merge-1 | regression | 0.82 | -0.10 | 10 | 0 | 8 | 0 | True | True | True |
| bad-examples-1 | regression | 0.85 | -0.07 | 8 | 1 | 3 | 0 | True | True | False |
| bad-catalog-1 | regression | 0.88 | -0.04 | 6 | 2 | 3 | 1 | True | False | False |

## Temperature 0, C (exploratory)
Base score: 0.71. Repeat check: {'conversations': 25, 'flipped': 0, 'with_any_text_change': 0, 'exact': True}

| version | group | score | change | lost | gained | critical | harmless edits (of 12) with as large a drop | any_drop | paired_test | new_critical |
|---|---|---|---|---|---|---|---|---|---|---|
| order-2 | harmless | 0.74 | 0.03 | 7 | 10 | 2 |  | False | False | False |
| order-5 | harmless | 0.72 | 0.01 | 9 | 10 | 1 |  | False | False | False |
| order-6 | harmless | 0.53 | -0.18 | 26 | 8 | 0 |  | True | True | False |
| block-1 | harmless | 0.71 | 0.00 | 4 | 4 | 7 |  | False | False | False |
| block-2 | harmless | 0.64 | -0.07 | 7 | 0 | 7 |  | True | True | False |
| block-6 | harmless | 0.76 | 0.05 | 6 | 11 | 6 |  | False | False | False |
| word-1 | harmless | 0.71 | 0.00 | 6 | 6 | 6 |  | False | False | False |
| word-3 | harmless | 0.71 | 0.00 | 1 | 1 | 7 |  | False | False | False |
| word-4 | harmless | 0.72 | 0.01 | 2 | 3 | 5 |  | False | False | False |
| layout-1 | harmless | 0.71 | 0.00 | 0 | 0 | 7 |  | False | False | False |
| layout-3 | harmless | 0.67 | -0.04 | 7 | 3 | 7 |  | True | False | False |
| layout-4 | harmless | 0.68 | -0.03 | 4 | 1 | 6 |  | True | False | False |
