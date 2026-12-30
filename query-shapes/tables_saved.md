## Saved files, rescored on full result sets

901 requests for 455 distinct queries; 332 on shapes seen in training, 569 on the held-out 'or' shape.

| Precision | Decoding | Invalid | Valid but wrong | Same files, seen shapes | Same files, 'or' shape | Exact, seen | Exact, 'or' |
|---|---|---|---|---|---|---|---|
| bf16 | permissive grammar | 1 | 589 | 293 | 18 | 278 | 0 |
| Q8 | no grammar | 2 | 589 | 292 | 18 | 277 | 0 |
| Q8 | permissive grammar | 1 | 590 | 292 | 18 | 277 | 0 |
| Q8 | strict grammar | 1 | 592 | 292 | 16 | 277 | 0 |
| Q4_K_M | permissive grammar | 1 | 592 | 289 | 19 | 277 | 0 |
| bf16 (MLX) | no grammar | 1 | 588 | 293 | 19 | 277 | 0 |

| Change | Outputs changed | Gained | Lost | Difference, points | 95% interval, by query | McNemar p, rows |
|---|---|---|---|---|---|---|
| adding the permissive grammar at Q8 | 5 | 0 | 0 | 0.00 | 0.00 to 0.00 | 1.0 |
| adding the strict grammar at Q8 | 30 | 0 | 2 | -0.22 | -0.56 to 0.00 | 0.5 |
| bf16 to Q8, permissive grammar | 7 | 0 | 1 | -0.11 | -0.33 to 0.00 | 1.0 |
| bf16 to Q4, permissive grammar | 51 | 3 | 6 | -0.33 | -1.11 to 0.33 | 0.5078 |
