# Argus-V-emp learning process

Reconstruction of the saved resplit-1117/run01 experiment. No training was run.
At epoch *e*, the 36 EM members use their saved epoch-*e* scores. P3 and P5 remain fixed. Each member is ranked against its own epoch-*e* validation scores, then the original EMP 1/3 + 1/3 + 1/3 mixing rule is applied.

The shared fit set contains 5204 train calls, including 26 violations. Validation contains 3217 calls, including 7 visible and 26 total violations. The fit set contains only visible violations and sampled normal calls; its AUROC is not population-wide train performance.

| Epoch | Train visible AUROC | Validation visible AUROC | Validation all AUROC |
| ---: | ---: | ---: | ---: |
| 1 | 0.984 | 0.952 | 0.836 |
| 10 | 0.989 | 0.956 | 0.845 |
| 40 | 0.989 | 0.959 | 0.846 |
| 67 | 0.991 | 0.958 | 0.837 |
| 100 | 0.992 | 0.958 | 0.832 |

Fixed P3/P5 validation AUROC: visible 0.878; all violations 0.809.
At epoch 67, reconstructed test scores match saved EMP predictions within 0.00000050 (CSV rounding). Test scores were used only for this reproduction check and are not drawn or used to select an epoch.

EMP has no trainable joint loss. The graph tracks its score while only EM members advance. It is not an end-to-end EMP training loss curve. Existing resplit-1117 test informed the original EMP combination choice; use a new held-out scenario set for fresh generalization claims.

See `emp_learning_process.svg` for the plot and `epoch_metrics.csv` for all 100 points.
