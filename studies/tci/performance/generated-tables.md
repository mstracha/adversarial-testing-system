# Generated TCI performance tables

| Campaign | Variable | Levels | Production launches | Delivered / accepted inputs | Target faults | Isolation residue |
|---|---|---:|---:|---:|---:|---:|
| TASK-028 ascending and descending rate sweeps | Input rate | 100-1,000 messages/s | 132 | 7,700 / 7,700 | 0 | 0 |
| TASK-029 burst, idle, and recovery | Receive-silence gap | 40, 60, 120 ms | 21 | 336 / 336 | 0 | 0 |
| TASK-030 ordered delivery jitter | Alternating jitter amplitude | 0, 5, 15 ms | 21 | 315 / 315 | 0 | 0 |
| TASK-031 sender-time skew | Sender interval at fixed 20 ms delivery | 5, 15, 20, 25, 35 ms | 35 | 525 / 525 | 0 | 0 |
| TASK-031 r2 skew-boundary reduction | Sender interval at fixed 20 ms delivery | 16-20 ms | 35 | 525 / 525 | 0 | 0 |
| TASK-032 duplicate messages | Duplicate share | 0, 12.5, 25 percent | 21 | 336 / 294 | 0 | 0 |
| TASK-033 reordered messages | Adjacent reordered pairs | 0, 2, 4 per 16 messages | 21 | 336 / 294 | 0 | 0 |
| TASK-034 r1 affinity/load calibration | Unpinned or LP31; Strata idle or generating | 4 cells | 28 | 448 / 448 | 0 | 0 |
| TASK-034 r2 corrected affinity/load | Unpinned or LP31; Strata quiescent or generating | 4 cells | 28 | 448 / 448 | 0 | 0 |
| TASK-034 r3 topology confirmation | Unpinned, P-core 2, or E-core 31; idle or generating | 6 cells | 66 | 1,056 / 1,056 | 0 | 0 |
| TASK-035 processor-attribution sweep | Unpinned or five P-core placements; Strata idle or generating | 12 cells | 84 | 1,344 / 1,344 | 0 | 0 |
| TASK-036 partial reservation control | Unpinned, shared P-core 6, or Python-listener exclusion | 4 cells | 44 | 704 / 704 | 0 | 0 |
| TASK-037 launch-time inherited exclusion | Unpinned or P-core 6; listener excludes P-core 6 before worker launch | 2 cells | 22 | 352 / 352 | 0 | 0 |
| TASK-038 worker-level enforced exclusion | Unpinned or P-core 6; monitor enforces worker exclusion | 2 cells | 22 | 352 / 352 | 0 | 0 |
| **Total observed** |  |  | **580** | **14,777 / 14,693** | **0** | **0** |

| Rate (messages/s) | Samples | Median maximum lateness | Observed maximum-lateness range | Maximum control-call duration | Runs with skipped periods |
|---:|---:|---:|---:|---:|---:|
| 100 | 10 | 1.1402 ms | 0.8182-1.9087 ms | 55.1 us | 6 |
| 300 | 10 | 0.8811 ms | 0.7319-1.7043 ms | 69.8 us | 3 |
| 500 | 10 | 0.93425 ms | 0.7745-2.7702 ms | 88.6 us | 3 |
| 700 | 10 | 0.9217 ms | 0.7703-1.2366 ms | 72.9 us | 2 |
| 900 | 10 | 0.9160 ms | 0.6915-1.6776 ms | 92.8 us | 3 |
| 1,000 | 10 | 1.02095 ms | 0.8061-1.6108 ms | 107.1 us | 5 |

| Receive-silence gap | Holding ticks | Median observed recovery latency | Recovery-latency samples | Skipped-period samples |
|---:|---|---:|---|---|
| 40 ms | 0, 0, 0 | 13.3 us | 10.8 us, 1.2029 ms, 13.3 us | 0, 0, 0 |
| 60 ms | 11, 10, 11 | 0.4915 ms | 0.9881 ms, 29.3 us, 0.4915 ms | 0, 0, 0 |
| 120 ms | 72, 72, 72 | 2.7809 ms | 2.7809, 3.0645, 2.5779 ms | 4, 1, 1 |

| Jitter amplitude | Median maximum lateness | Median p99 lateness | Median skipped periods | Maximum observed skipped periods |
|---:|---:|---:|---:|---:|
| 0 ms | 0.9949 ms | 0.8120 ms | 0 | 2 |
| 5 ms | 0.9962 ms | 0.8845 ms | 0 | 1 |
| 15 ms | 0.9748 ms | 0.7475 ms | 0 | 1 |

| Sender interval | Final cumulative sender skew | Probe-off final states | Median first Holding time | Median Holding ticks |
|---:|---:|---|---:|---:|
| 5 ms | -210 ms | Holding, Holding, Holding | 66.0721 ms | 217 |
| 15 ms | -70 ms | Holding, Holding, Holding | 75.8619 ms | 193 |
| 20 ms | 0 ms | Running, Running, Running | not observed | 0 |
| 25 ms | +70 ms | Running, Running, Running | not observed | 0 |
| 35 ms | +210 ms | Running, Running, Running | not observed | 0 |

| Sender interval | Probe-off final states | Holding ticks | Median first Holding time |
|---:|---|---|---:|
| 16 ms | Holding, Holding, Holding | 184, 179, 177 | 77.1491 ms |
| 17 ms | Holding, Holding, Holding | 165, 164, 171 | 77.0709 ms |
| 18 ms | Holding, Holding, Holding | 127, 129, 130 | 78.9096 ms |
| 19 ms | Running, Running, Running | 74, 55, 59 | 99.0342 ms |
| 20 ms | Running, Running, Running | 0, 0, 3 | 140.2225 ms when observed |

| Statistic | Inter-tick gap |
|---|---:|
| Median | 1.0283 ms |
| p95 | 1.2874 ms |
| p99 | 1.5810 ms |
| p99.9 | 2.4124 ms |
| Maximum | 3.2296 ms |
| At or below 2 ms | 9,835 / 9,869 (99.655%) |
| Above 2 ms | 34 / 9,869 (0.345%) |

| Duplicate share | Injected per stream | Duplicate decisions | Final states | Holding ticks |
|---:|---:|---|---|---|
| 0 percent | 0 | 0 rejected in every run | Running, Running, Running | 0, 0, 0 |
| 12.5 percent | 2 | 2 rejected in every run | Running, Running, Running | 75, 75, 77 |
| 25 percent | 4 | 4 rejected in every run | Running, Running, Running | 0, 0, 3 |

| Reordered share | Adjacent swaps | Stale decisions | Final states | Holding ticks |
|---:|---:|---|---|---|
| 0 percent | 0 | 0 rejected in every run | Running, Running, Running | 0, 0, 0 |
| 12.5 percent | 2 | 2 rejected in every run | Running, Running, Running | 40, 36, 43 |
| 25 percent | 4 | 4 rejected in every run | Running, Running, Running | 0, 0, 0 |

| Affinity / load | Maximum lateness samples | Median maximum lateness | p99 lateness samples | Skipped periods |
|---|---|---:|---|---|
| Unpinned / idle | 1.0539, 1.7470, 1.1810 ms | 1.1810 ms | 0.7382, 0.7884, 0.8080 ms | 1, 1, 1 |
| Unpinned / generating | 0.7691, 1.1758, 1.1997 ms | 1.1758 ms | 0.6225, 0.6497, 0.6092 ms | 0, 1, 1 |
| LP31 / idle | 1.6940, 0.9912, 1.7697 ms | 1.6940 ms | 0.9840, 0.8939, 0.9329 ms | 3, 0, 2 |
| LP31 / generating | 2.0982, 4.4580, 18.3996 ms | 4.4580 ms | 1.8628, 1.7150, 4.4635 ms | 9, 9, 51 |

| Affinity / load | All-launch maximum-lateness range | All-launch median | All-launch skipped periods |
|---|---:|---:|---:|
| Unpinned / idle | 0.9548-1.3783 ms | 1.0842 ms | 15 |
| Unpinned / generating | 0.6495-1.1873 ms | 0.8976 ms | 3 |
| E-core 31 / idle | 1.0454-1.8493 ms | 1.4627 ms | 40 |
| E-core 31 / generating | 0.7491-2.7503 ms | 1.3861 ms | 13 |
| P-core 2 / idle | 0.9234-6.7490 ms | 1.1926 ms | 35 |
| P-core 2 / generating | 12.7271-35.8508 ms | 31.2913 ms | 675 |

| Affinity / load | Probe-off maximum-lateness samples | Median maximum lateness | Probe-off skipped periods | Selected-processor median busy |
|---|---|---:|---:|---:|
| Unpinned / idle | 0.9434, 1.4850, 1.0197 ms | 1.0197 ms | 0, 2, 1 | Not applicable |
| Unpinned / generating | 0.7552, 0.7299, 1.0019 ms | 0.7552 ms | 0, 0, 1 | Not applicable |
| P-core 0 / generating | 24.8410, 1.0222, 1.1878 ms | 1.1878 ms | 25, 1, 2 | 98.31 percent |
| P-core 2 / generating | 2.9743, 23.9993, 27.7172 ms | 23.9993 ms | 4, 25, 39 | 96.23 percent |
| P-core 6 / generating | 7.2706, 32.1007, 31.5382 ms | 31.5382 ms | 11, 85, 69 | 94.74 percent |
| P-core 10 / generating | 10.3806, 19.4990, 23.3406 ms | 19.4990 ms | 10, 36, 63 | 100.00 percent |
| P-core 14 / generating | 19.4871, 31.8739, 30.8352 ms | 30.8352 ms | 20, 67, 52 | 94.00 percent |

| Condition | Probe-off maximum-lateness range | Median maximum lateness | Skipped periods |
|---|---:|---:|---:|
| Unpinned control | 0.6526-1.1165 ms | 1.0334 ms | 0, 1, 1, 1, 1 |
| P-core 6 shared A | 21.1239-32.9536 ms | 31.9085 ms | 28, 32, 39, 59, 116 |
| P-core 6 partial reservation | 24.6274-33.6971 ms | 30.6279 ms | 33, 43, 51, 54, 191 |
| P-core 6 shared B | 21.7543-32.9613 ms | 32.1467 ms | 23, 52, 84, 92, 102 |

| Condition | Probe-off maximum-lateness samples | Median maximum lateness | Skipped periods | Processor-6 median busy |
|---|---|---:|---|---:|
| Unpinned with launch-time exclusion | 0.9061, 0.6861, 0.7072, 0.8998, 2.3226 ms | 0.8998 ms | 0, 0, 0, 0, 2 | Not applicable |
| P-core 6 with launch-time exclusion | 29.6679, 25.8989, 56.9638, 31.8140, 32.1878 ms | 31.8140 ms | 52, 27, 75, 67, 67 | 82.35 percent |

| Condition | Probe-off maximum-lateness samples | Median maximum lateness | Skipped periods | Processor-6 median busy |
|---|---|---:|---|---:|
| Unpinned with worker exclusion active | 0.7774, 0.9302, 0.7765, 0.9730, 0.9172 ms | 0.9172 ms | 0, 0, 0, 0, 0 | Not applicable |
| P-core 6 with worker exclusion active | 0.7233, 0.9382, 1.4116, 2.1795, 0.8351 ms | 0.9382 ms | 0, 0, 2, 10, 0 | 1.79 percent |

| Workload | Corrected-build observation |
| --- | --- |
| 100, 300, and 500 messages/s | All scheduled deliveries in the admitted rate runs were accepted and the runs ended Running. The original off-first 300 messages/s timing signal did not meet the preregistered same-sign rule in both probe orders. |
| 40, 60, and 120 ms idle | Holding occurred in 0/7, 7/7, and 7/7 runs, respectively. The 60 and 120 ms cases recovered to Running. All 18 runs in the counterbalanced 120 ms follow-up reproduced Holding and recovery. Timing direction by probe mode was mixed. |
| 0, 5, and 15 ms ordered jitter | All 450 deliveries were accepted. All runs ended Running without fault. Transient Holding occurred in 2/10, 10/10, and 10/10 runs. Maximum observed receive-gap ranges were 20.1483–20.5370, 25.1737–25.6568, and 35.1055–35.7188 ms. Endpoint Holding is consistent with an exhausted interpolation window below the 100 ms receive-Hold threshold. |
| 0, 2, and 4 adjacent swaps | All per-index verdicts matched. Of 480 deliveries, 420 were accepted and 60 were expected stale rejections. All 36 Holding episodes recovered to Running, all 60 fresh inputs after stale inputs were accepted, and all 30 runs ended Running without fault. |
| Short sustained ingress | One excluded 1 s qualification and four measured 1/2/2/1 s runs at 100 messages/s with a 500 Hz controller admitted all 740 deliveries. Runs recovered after idle and finished in endpoint Holding without faults. Across the measured probe-off runs, p99 controller lateness ranged from 0.5946 to 0.7367 ms, with 0, 2, 0, and 0 skipped periods in order. |
| Quiet versus loaded | The per-processor counter guard refused before either the bridge or the load worker started. Corrected-build contention and affinity effects remain unsupported on this host. |
