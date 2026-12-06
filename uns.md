Last login: Sun Dec  6 02:59:57 on ttys000









































 .c/o/opencode.json+                                                                                                                ◀◀ buffers
10:03:57 Decode step costs of 4 lanes as an earlier start measured them: 4:8:36.373958 8:8:39.065709 9:8:43.945625 16:8:50.152417 17:8:54.407083 24:8:59.820666 25:8:67.403584 32:8:71.707209 32:16:74.40675 33:16:91.886916 48:16:100.847875 49:16:119.536083 64:16:127.425792
10:03:57 Warming up · 0 of 14 steps
10:04:01 Warming up · 1 of 14 steps
10:04:01 Warming up · 2 of 14 steps
10:04:01 Warming up · 3 of 14 steps
10:04:01 Warming up · 4 of 14 steps
10:04:01 Warming up · 5 of 14 steps
10:04:01 Warming up · 6 of 14 steps
10:04:01 Warming up · 7 of 14 steps
10:04:02 Warming up · 8 of 14 steps
10:04:02 Warming up · 9 of 14 steps
10:04:02 Decode step costs as an earlier start measured them, checked: a step of 16 rows over 1 lane takes 54.35 52.32 54.59 ms, the table's 39.20 ms
10:04:02 Warming up · 10 of 14 steps
10:04:02 Warming up · 11 of 14 steps
10:04:02 Warming up · 12 of 14 steps
10:04:03 Warming up · 13 of 14 steps
10:04:03 Warming up · 14 of 14 steps
10:04:03 Runtime precision on GPU family 9 with 20 cores: weights original, as their files store them (--weights), KV cache int8 (--kv-format), cached states int8 (--cached-states), activations bf16 (--activations).
10:04:03 Ready · unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M · context 1024K · http://127.0.0.1:8001
10:04:23 Started · request 1 · input 6,596 · cached 0 · reuse ended: nothing matched · effort none · thinking off
10:04:40 Started · request 2 · input 13,623 · cached 0 · reuse ended: nothing matched · effort xhigh · thinking on
10:04:47 TTFT of request 1: 23707.2 ms: own prefill 23705.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.46483
10:04:47 Done · request 1 · input 6,596 · cached 0 · output 16 · TTFT 23.7s · 28.6 tok/s · 3.8 tok/cycle
10:05:25 TTFT of request 2: 62367.5 ms: own prefill 44652.7, claim wait 0, decode 524.138, other prefill 17187.7, unit wait 0, rest 2.95179
10:05:30 Done · request 2 · input 13,623 · cached 0 · output 164 · tools 12·873d59e0 · TTFT 62.4s · 37.0 tok/s · 2.7 tok/cycle
10:05:30 Started · request 3 · input 13,967 · cached 13,600 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:05:31 TTFT of request 3: 1063.58 ms: own prefill 1063.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.377209
10:05:36 Done · request 3 · input 13,967 · cached 13,600 · deduplicated 160 · output 231 · tools 12·873d59e0 · TTFT 1.1s · 51.8 tok/s · 4.0 tok/cycle
10:05:36 Started · request 4 · input 15,435 · cached 13,952 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:05:39 TTFT of request 4: 3651.47 ms: own prefill 3651, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.467083
10:05:45 Done · request 4 · input 15,435 · cached 13,952 · deduplicated 224 · output 279 · tools 12·873d59e0 · TTFT 3.7s · 47.2 tok/s · 3.5 tok/cycle
10:05:45 Started · request 5 · input 16,266 · cached 15,424 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
10:05:47 TTFT of request 5: 2139.5 ms: own prefill 2139.23, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.266834
10:05:56 Done · request 5 · input 16,266 · cached 15,424 · deduplicated 288 · output 415 · tools 12·873d59e0 · TTFT 2.1s · 48.2 tok/s · 3.8 tok/cycle
10:05:56 Started · request 6 · input 17,354 · cached 16,256 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
10:05:59 TTFT of request 6: 2751.38 ms: own prefill 2751.08, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.303667
10:06:01 Done · request 6 · input 17,354 · cached 16,256 · deduplicated 416 · output 114 · tools 12·873d59e0 · TTFT 2.8s · 45.7 tok/s · 3.4 tok/cycle
10:06:02 Started · request 7 · input 17,743 · cached 17,344 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:06:03 TTFT of request 7: 1163.86 ms: own prefill 1163.52, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.340833
10:06:06 Done · request 7 · input 17,743 · cached 17,344 · deduplicated 96 · output 154 · tools 12·873d59e0 · TTFT 1.2s · 52.2 tok/s · 3.9 tok/cycle
10:06:06 Started · request 8 · input 18,115 · cached 17,728 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:06:07 TTFT of request 8: 1217.61 ms: own prefill 1216.73, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.878
10:06:09 Done · request 8 · input 18,115 · cached 17,728 · deduplicated 160 · output 131 · tools 12·873d59e0 · TTFT 1.2s · 52.4 tok/s · 3.9 tok/cycle
10:06:10 Started · request 9 · input 18,924 · cached 18,080 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:06:12 TTFT of request 9: 2172.76 ms: own prefill 2172.45, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.308625
10:06:46 Done · request 9 · input 18,924 · cached 18,080 · deduplicated 160 · output 1,457 · tools 12·873d59e0 · TTFT 2.2s · 42.8 tok/s · 3.3 tok/cycle
10:06:46 Started · request 10 · input 46,548 · cached 18,912 · reuse ended: KV matched 1,440 tokens past the last state · effort xhigh · thinking on
10:07:40 TTFT of request 10: 53806.8 ms: own prefill 53804.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.17658
10:07:40 Done · request 10 · input 46,548 · cached 18,912 · deduplicated 1,440 · output 69 · tools 12·873d59e0 · TTFT 53.8s · 99.7 tok/s · 3.6 tok/cycle
10:07:40 Started · request 11 · input 61,298 · cached 46,528 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
10:08:00 TTFT of request 11: 19304.2 ms: own prefill 19303.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.14379
10:08:01 Done · request 11 · input 61,298 · cached 46,528 · deduplicated 64 · output 155 · tools 12·873d59e0 · TTFT 19.3s · 102.0 tok/s · 3.9 tok/cycle
10:08:01 Started · request 12 · input 66,415 · cached 61,280 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:08:08 TTFT of request 12: 6794.97 ms: own prefill 6794.52, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.449124
10:08:10 Done · request 12 · input 66,415 · cached 61,280 · deduplicated 160 · output 228 · tools 12·873d59e0 · TTFT 6.8s · 96.7 tok/s · 3.4 tok/cycle
10:08:11 Started · request 13 · input 67,450 · cached 66,400 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:08:12 TTFT of request 13: 1427.52 ms: own prefill 1427.18, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.340417
10:08:14 Done · request 13 · input 67,450 · cached 66,400 · deduplicated 224 · output 199 · tools 12·873d59e0 · TTFT 1.4s · 84.5 tok/s · 3.0 tok/cycle
10:08:14 Started · request 14 · input 73,723 · cached 67,424 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:08:23 TTFT of request 14: 8299.55 ms: own prefill 8298.83, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.72025
10:08:24 Done · request 14 · input 73,723 · cached 67,424 · deduplicated 224 · output 110 · tools 12·873d59e0 · TTFT 8.3s · 88.7 tok/s · 3.1 tok/cycle
10:08:24 Started · request 15 · input 76,311 · cached 73,696 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:08:28 TTFT of request 15: 3509.35 ms: own prefill 3508.89, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.460959
10:08:29 Done · request 15 · input 76,311 · cached 73,696 · deduplicated 128 · output 202 · tools 12·873d59e0 · TTFT 3.5s · 109.8 tok/s · 4.1 tok/cycle
10:08:29 Started · request 16 · input 81,930 · cached 76,288 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:08:37 TTFT of request 16: 7407.88 ms: own prefill 7407.33, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.546459
10:08:38 Done · request 16 · input 81,930 · cached 76,288 · deduplicated 224 · output 115 · tools 12·873d59e0 · TTFT 7.4s · 87.5 tok/s · 3.3 tok/cycle
10:08:38 Started · request 17 · input 89,737 · cached 81,920 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:08:49 TTFT of request 17: 10331 ms: own prefill 10330, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.946167
10:08:50 Done · request 17 · input 89,737 · cached 81,920 · deduplicated 96 · output 154 · tools 12·873d59e0 · TTFT 10.3s · 105.5 tok/s · 3.8 tok/cycle
10:08:50 Started · request 18 · input 98,123 · cached 89,728 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:09:01 TTFT of request 18: 11197.3 ms: own prefill 11196.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.25721
10:09:02 Done · request 18 · input 98,123 · cached 89,728 · deduplicated 160 · output 90 · tools 12·873d59e0 · TTFT 11.2s · 112.5 tok/s · 4.2 tok/cycle
10:09:02 Started · request 19 · input 107,649 · cached 98,112 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:09:15 TTFT of request 19: 12788.6 ms: own prefill 12787.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.821
10:09:16 Done · request 19 · input 107,649 · cached 98,112 · deduplicated 96 · output 89 · tools 12·873d59e0 · TTFT 12.8s · 96.5 tok/s · 4.0 tok/cycle
10:09:16 Started · request 20 · input 118,524 · cached 107,616 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:09:31 TTFT of request 20: 14818.4 ms: own prefill 14817.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.27721
10:09:31 Done · request 20 · input 118,524 · cached 107,616 · deduplicated 96 · output 85 · tools 12·873d59e0 · TTFT 14.8s · 124.4 tok/s · 5.2 tok/cycle
10:09:31 Started · request 21 · input 129,067 · cached 118,496 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:09:46 TTFT of request 21: 14632.2 ms: own prefill 14630.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.26308
10:11:06 Done · request 21 · input 129,067 · cached 118,496 · deduplicated 96 · output 6,283 · tools 12·873d59e0 · TTFT 14.6s · 79.1 tok/s · 2.8 tok/cycle
10:11:06 Started · request 22 · input 137,216 · cached 129,056 · reuse ended: KV matched 928 tokens past the last state · effort xhigh · thinking on
10:11:16 TTFT of request 22: 10674.8 ms: own prefill 10674.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.659
10:11:19 Done · request 22 · input 137,216 · cached 129,056 · deduplicated 928 · output 201 · tools 12·873d59e0 · TTFT 10.7s · 84.7 tok/s · 3.2 tok/cycle
10:11:19 Started · request 23 · input 141,447 · cached 137,184 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:11:25 TTFT of request 23: 6052.22 ms: own prefill 6051.28, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.9365
10:11:27 Done · request 23 · input 141,447 · cached 137,184 · deduplicated 224 · output 199 · tools 12·873d59e0 · TTFT 6.1s · 91.8 tok/s · 3.2 tok/cycle
10:11:27 Started · request 24 · input 143,185 · cached 141,440 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
10:11:29 TTFT of request 24: 2450.81 ms: own prefill 2450.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.408542
10:11:31 Done · request 24 · input 143,185 · cached 141,440 · deduplicated 192 · output 129 · tools 12·873d59e0 · TTFT 2.5s · 101.2 tok/s · 4.0 tok/cycle
10:11:31 Started · request 25 · input 148,763 · cached 143,168 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:11:39 TTFT of request 25: 7768.58 ms: own prefill 7768.02, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.563625
10:11:40 Done · request 25 · input 148,763 · cached 143,168 · deduplicated 128 · output 156 · tools 12·873d59e0 · TTFT 7.8s · 107.8 tok/s · 4.3 tok/cycle
10:11:40 Started · request 26 · input 153,763 · cached 148,736 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:11:47 TTFT of request 26: 6997.5 ms: own prefill 6996.62, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.881958
10:11:48 Done · request 26 · input 153,763 · cached 148,736 · deduplicated 160 · output 128 · tools 12·873d59e0 · TTFT 7.0s · 82.4 tok/s · 3.1 tok/cycle
10:11:49 Started · request 27 · input 159,011 · cached 153,728 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:11:56 TTFT of request 27: 7340.79 ms: own prefill 7340.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.598126
10:11:57 Done · request 27 · input 159,011 · cached 153,728 · deduplicated 160 · output 92 · tools 12·873d59e0 · TTFT 7.3s · 89.3 tok/s · 3.5 tok/cycle
10:11:57 Started · request 28 · input 165,442 · cached 158,976 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:12:13 TTFT of request 28: 16252.5 ms: own prefill 16251.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.885707
10:12:17 Done · request 28 · input 165,442 · cached 158,976 · deduplicated 96 · output 170 · tools 12·873d59e0 · TTFT 16.3s · 44.2 tok/s · 3.4 tok/cycle
10:12:17 Started · request 29 · input 168,046 · cached 165,408 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
10:12:23 TTFT of request 29: 5986.63 ms: own prefill 5986.03, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.596584
10:12:25 Done · request 29 · input 168,046 · cached 165,408 · deduplicated 192 · output 132 · tools 12·873d59e0 · TTFT 6.0s · 90.5 tok/s · 3.4 tok/cycle
10:12:25 Started · request 30 · input 173,406 · cached 168,032 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:12:32 TTFT of request 30: 7473.81 ms: own prefill 7473.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.620624
10:12:33 Done · request 30 · input 173,406 · cached 168,032 · deduplicated 128 · output 116 · tools 12·873d59e0 · TTFT 7.5s · 82.6 tok/s · 3.1 tok/cycle
10:12:34 Started · request 31 · input 177,166 · cached 173,376 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:12:39 TTFT of request 31: 5319.41 ms: own prefill 5318.84, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.562001
10:12:41 Done · request 31 · input 177,166 · cached 173,376 · deduplicated 128 · output 222 · tools 12·873d59e0 · TTFT 5.3s · 94.4 tok/s · 3.5 tok/cycle
10:12:41 Started · request 32 · input 187,682 · cached 177,152 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:12:56 TTFT of request 32: 14991.9 ms: own prefill 14990.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.81288
10:12:58 Done · request 32 · input 187,682 · cached 177,152 · deduplicated 224 · output 187 · tools 12·873d59e0 · TTFT 15.0s · 108.3 tok/s · 4.0 tok/cycle
10:12:58 Started · request 33 · input 190,899 · cached 187,648 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
10:13:03 TTFT of request 33: 4698.71 ms: own prefill 4698.13, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.575459
10:13:04 Done · request 33 · input 190,899 · cached 187,648 · deduplicated 192 · output 112 · tools 12·873d59e0 · TTFT 4.7s · 105.2 tok/s · 4.2 tok/cycle
10:13:04 Started · request 34 · input 194,596 · cached 190,880 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:13:09 TTFT of request 34: 5323.09 ms: own prefill 5321.73, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.35938
10:13:11 Done · request 34 · input 194,596 · cached 190,880 · deduplicated 128 · output 97 · tools 12·873d59e0 · TTFT 5.3s · 69.9 tok/s · 2.6 tok/cycle
10:13:11 Started · request 35 · input 202,993 · cached 194,592 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:13:23 TTFT of request 35: 12119.3 ms: own prefill 12117.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.33775
10:13:25 Done · request 35 · input 202,993 · cached 194,592 · deduplicated 96 · output 254 · tools 12·873d59e0 · TTFT 12.1s · 95.5 tok/s · 3.5 tok/cycle
10:13:26 Started · request 36 · input 204,961 · cached 202,976 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
10:13:28 TTFT of request 36: 2861.62 ms: own prefill 2861.06, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.567875
10:14:11 Thermal state: nominal → fair
10:15:35 Done · request 36 · input 204,961 · cached 202,976 · deduplicated 256 · output 9,390 · tools 12·873d59e0 · TTFT 2.9s · 74.1 tok/s · 2.6 tok/cycle
10:15:35 Started · request 37 · input 220,235 · cached 204,928 · reuse ended: KV matched 9,408 tokens past the last state · effort xhigh · thinking on
10:15:56 TTFT of request 37: 21271.3 ms: own prefill 21268.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.50733
10:15:59 Done · request 37 · input 220,235 · cached 204,928 · deduplicated 9,408 · output 290 · tools 12·873d59e0 · TTFT 21.3s · 102.8 tok/s · 3.9 tok/cycle
10:15:59 Started · request 38 · input 225,225 · cached 220,224 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
10:16:07 TTFT of request 38: 7265.99 ms: own prefill 7265.29, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.701291
10:16:10 Done · request 38 · input 225,225 · cached 220,224 · deduplicated 288 · output 323 · tools 12·873d59e0 · TTFT 7.3s · 98.3 tok/s · 3.7 tok/cycle
10:16:10 Started · request 39 · input 227,009 · cached 225,216 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
10:16:13 TTFT of request 39: 2697.36 ms: own prefill 2696.81, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.547918
10:16:15 Done · request 39 · input 227,009 · cached 225,216 · deduplicated 320 · output 161 · tools 12·873d59e0 · TTFT 2.7s · 83.6 tok/s · 3.1 tok/cycle
10:16:15 Started · request 40 · input 227,255 · cached 226,976 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
10:16:15 TTFT of request 40: 531.33 ms: own prefill 530.811, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.519501
10:16:17 Done · request 40 · input 227,255 · cached 226,976 · deduplicated 192 · output 131 · tools 12·873d59e0 · TTFT 0.5s · 80.7 tok/s · 2.9 tok/cycle
10:16:17 Started · request 41 · input 227,442 · cached 227,232 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:16:18 TTFT of request 41: 425.657 ms: own prefill 425.167, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.49
10:16:19 Done · request 41 · input 227,442 · cached 227,232 · deduplicated 128 · output 161 · tools 12·873d59e0 · TTFT 0.4s · 107.2 tok/s · 4.2 tok/cycle
10:16:19 Started · request 42 · input 229,033 · cached 227,424 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:16:22 TTFT of request 42: 2408.46 ms: own prefill 2407.92, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.5395
10:16:23 Done · request 42 · input 229,033 · cached 227,424 · deduplicated 160 · output 176 · tools 12·873d59e0 · TTFT 2.4s · 110.4 tok/s · 4.2 tok/cycle
10:16:23 Started · request 43 · input 229,230 · cached 229,024 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:16:24 TTFT of request 43: 428.104 ms: own prefill 427.593, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.511
10:16:24 Memory: growth paused; waiting=0; suspended=0
10:16:25 Done · request 43 · input 229,230 · cached 229,024 · deduplicated 160 · output 100 · tools 12·873d59e0 · TTFT 0.4s · 124.7 tok/s · 5.4 tok/cycle
10:17:21 Thermal state: fair → nominal
10:20:15 Started · request 44 · input 229,364 · cached 229,216 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:20:15 TTFT of request 44: 382.47 ms: own prefill 381.896, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.5745
10:20:17 Done · request 44 · input 229,364 · cached 229,216 · deduplicated 96 · output 135 · tools 12·873d59e0 · TTFT 0.4s · 104.8 tok/s · 4.2 tok/cycle
10:20:33 Started · request 45 · input 229,533 · cached 229,344 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:20:33 TTFT of request 45: 419.694 ms: own prefill 419.114, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.579667
10:20:37 Done · request 45 · input 229,533 · cached 229,344 · deduplicated 128 · output 252 · tools 12·873d59e0 · TTFT 0.4s · 75.5 tok/s · 2.7 tok/cycle
10:23:08 TTFT of request 49: 22656.3 ms: own prefill 22653.5, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.82204
10:23:20 Done · request 49 · input 262,822 · cached 252,032 · deduplicated 2,336 · output 925 · tools 12·873d59e0 · TTFT 22.7s · 80.4 tok/s · 2.9 tok/cycle
10:23:20 Started · request 50 · input 265,232 · cached 262,816 · reuse ended: KV matched 928 tokens past the last state · effort xhigh · thinking on
10:23:24 TTFT of request 50: 3656.53 ms: own prefill 3655.69, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.843043
10:23:25 Done · request 50 · input 265,232 · cached 262,816 · deduplicated 928 · output 166 · tools 12·873d59e0 · TTFT 3.7s · 86.9 tok/s · 3.4 tok/cycle
10:23:26 Started · request 51 · input 267,041 · cached 265,216 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:23:28 TTFT of request 51: 2816.55 ms: own prefill 2814.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.35717
10:24:09 Memory: in-service claim of request 51 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:24:34 Memory: host claim needs 84.1 MiB: met, took cache 0.0 (98.8 MiB now, 0.0 later)
10:24:40 Done · request 51 · input 267,041 · cached 265,216 · deduplicated 160 · output 5,792 · tools 12·873d59e0 · TTFT 2.8s · 80.5 tok/s · 2.9 tok/cycle
10:24:40 Started · request 52 · input 274,492 · cached 267,008 · reuse ended: KV matched 5,824 tokens past the last state · effort xhigh · thinking on
10:24:51 TTFT of request 52: 10664.2 ms: own prefill 10660.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.31638
10:24:53 Memory: host claim needs 63.2 MiB: met, took cache 0.0 (79.0 MiB now, 0.0 later)
10:25:21 Memory: host claim needs 124.8 MiB: met, took cache 0.0 (138.2 MiB now, 0.0 later)
10:25:40 Memory: in-service claim of request 52 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:25:43 Memory: host claim needs 4.7 MiB: met, took cache 0.0 (19.8 MiB now, 0.0 later)
10:26:12 Memory: host claim needs 59.1 MiB: met, took cache 0.0 (59.2 MiB now, 0.0 later)
10:26:16 Memory: host claim needs 53.7 MiB: met, took cache 0.0 (59.2 MiB now, 0.0 later)
10:26:17 Memory: host claim needs 154.9 MiB: met, took cache 0.0 (158.0 MiB now, 0.0 later)
10:26:18 Memory: host claim needs 214.1 MiB: met, took cache 0.0 (217.2 MiB now, 0.0 later)
10:26:31 Memory: growth available; resource wait cleared
10:27:14 Memory: host claim needs 256.8 MiB: met, took cache 0.0 (256.8 MiB now, 0.0 later)
10:27:14 Memory: growth paused; waiting=0; suspended=0
10:27:21 Memory: in-service claim of request 52 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:27:37 Memory: growth available; resource wait cleared
10:27:50 Done · request 52 · input 274,492 · cached 267,008 · deduplicated 5,824 · output 14,388 · tools 12·873d59e0 · TTFT 10.7s · 80.3 tok/s
· 3.1 tok/cycle
10:27:50 Started · request 53 · input 290,182 · cached 274,464 · reuse ended: KV matched 14,400 tokens past the last state · effort xhigh · thinking on
10:27:53 Memory: growth paused; waiting=0; suspended=0
10:28:13 TTFT of request 53: 22370.7 ms: own prefill 22362.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 8.28046
10:28:16 Done · request 53 · input 290,182 · cached 274,464 · deduplicated 14,400 · output 255 · tools 12·873d59e0 · TTFT 22.4s · 76.3 tok/s · 3.0 tok/cycle
10:28:16 Started · request 54 · input 292,360 · cached 290,176 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
10:28:20 TTFT of request 54: 3662.98 ms: own prefill 3662.02, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.96071
10:28:36 Memory: growth available; resource wait cleared
10:29:48 Done · request 54 · input 292,360 · cached 290,176 · deduplicated 256 · output 7,340 · tools 12·873d59e0 · TTFT 3.7s · 83.0 tok/s · 3.2 tok/cycle
10:29:48 Memory: host claim needs 19.8 MiB: met, took cache 0.0 (19.8 MiB now, 0.0 later)
10:29:48 Memory: growth paused; waiting=0; suspended=0
10:29:49 Started · request 55 · input 300,138 · cached 292,352 · reuse ended: prompt parts from the cache at 292,352 · effort xhigh · thinking on
10:30:00 TTFT of request 55: 11093.2 ms: own prefill 11089.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.31233
10:30:01 Done · request 55 · input 300,138 · cached 292,352 · output 85 · tools 12·873d59e0 · TTFT 11.1s · 78.4 tok/s · 3.4 tok/cycle
10:30:01 Started · request 56 · input 301,793 · cached 300,128 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
10:30:03 TTFT of request 56: 2604.94 ms: own prefill 2604.14, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.797583
10:30:05 Memory: growth available; resource wait cleared
10:30:18 Memory: growth paused; waiting=0; suspended=0
10:30:19 Memory: growth available; resource wait cleared
10:31:04 Memory: growth paused; waiting=0; suspended=0
10:31:11 Memory: growth available; resource wait cleared
10:31:15 Done · request 56 · input 301,793 · cached 300,128 · deduplicated 64 · output 5,370 · tools 12·873d59e0 · TTFT 2.6s · 75.3 tok/s · 2.9 tok/cycle
10:31:15 Started · request 57 · input 307,215 · cached 301,760 · reuse ended: KV matched 5,376 tokens past the last state · effort xhigh · thinking on
10:31:23 TTFT of request 57: 8017.26 ms: own prefill 8016.08, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.17692
10:31:33 Memory: growth paused; waiting=0; suspended=0
10:32:09 Memory: in-service claim of request 57 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:33:08 Done · request 57 · input 307,215 · cached 301,760 · deduplicated 5,376 · output 9,265 · tools 12·873d59e0 · TTFT 8.0s · 88.3 tok/s · 3.3 tok/cycle
10:33:08 Started · request 58 · input 317,426 · cached 307,200 · reuse ended: KV matched 9,248 tokens past the last state · effort xhigh · thinking on
10:33:23 TTFT of request 58: 14678 ms: own prefill 14674, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.94042
10:33:46 Memory: in-service claim of request 58 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:33:52 Done · request 58 · input 317,426 · cached 307,200 · deduplicated 9,248 · output 2,463 · tools 12·873d59e0 · TTFT 14.7s · 84.9 tok/s ·
 3.1 tok/cycle
10:33:52 Started · request 59 · input 320,146 · cached 317,408 · reuse ended: KV matched 2,464 tokens past the last state · effort xhigh · thinking on
10:33:56 TTFT of request 59: 4059.59 ms: own prefill 4058.78, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.809626
10:33:59 Done · request 59 · input 320,146 · cached 317,408 · deduplicated 2,464 · output 223 · tools 12·873d59e0 · TTFT 4.1s · 83.9 tok/s · 3.3 tok/cycle
10:33:59 Started · request 60 · input 320,391 · cached 320,128 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:33:59 TTFT of request 60: 546.399 ms: own prefill 545.393, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.006
10:34:02 Done · request 60 · input 320,391 · cached 320,128 · deduplicated 224 · output 274 · tools 12·873d59e0 · TTFT 0.5s · 92.7 tok/s · 3.6 tok/cycle
10:34:02 Memory: host claim needs 7.7 MiB: met, took cache 0.0 (19.8 MiB now, 0.0 later)
10:34:02 Started · request 61 · input 320,687 · cached 320,384 · reuse ended: prompt parts from the cache at 320,384 · effort xhigh · thinking on
10:34:03 TTFT of request 61: 580.86 ms: own prefill 580.179, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.681167
10:34:05 Done · request 61 · input 320,687 · cached 320,384 · output 281 · tools 12·873d59e0 · TTFT 0.6s · 115.8 tok/s · 5.0 tok/cycle
10:34:06 Started · request 62 · input 320,990 · cached 320,672 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
10:34:06 TTFT of request 62: 605.779 ms: own prefill 605.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.738833
10:34:13 Done · request 62 · input 320,990 · cached 320,672 · deduplicated 288 · output 656 · tools 12·873d59e0 · TTFT 0.6s · 91.9 tok/s · 3.5 tok/cycle
10:34:13 Started · request 63 · input 321,974 · cached 320,960 · reuse ended: KV matched 672 tokens past the last state · effort xhigh · thinking on
10:34:15 TTFT of request 63: 1576.42 ms: own prefill 1575.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.716458
10:34:17 Done · request 63 · input 321,974 · cached 320,960 · deduplicated 672 · output 166 · tools 12·873d59e0 · TTFT 1.6s · 70.8 tok/s · 2.7 tok/cycle
10:34:17 Started · request 64 · input 322,331 · cached 321,952 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:34:18 TTFT of request 64: 663.939 ms: own prefill 663.219, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.720583
10:34:19 Done · request 64 · input 322,331 · cached 321,952 · deduplicated 160 · output 121 · tools 12·873d59e0 · TTFT 0.7s · 105.0 tok/s · 4.3 tok/cycle
10:34:19 Started · request 65 · input 322,683 · cached 322,304 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:34:20 TTFT of request 65: 688.07 ms: own prefill 687.467, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.603208
10:34:44 Done · request 65 · input 322,683 · cached 322,304 · deduplicated 128 · output 2,809 · tools 12·873d59e0 · TTFT 0.7s · 116.6 tok/s · 4.6 tok/cycle
10:34:44 Started · request 66 · input 325,514 · cached 322,656 · reuse ended: KV matched 2,816 tokens past the last state · effort xhigh · thinking on
10:34:49 TTFT of request 66: 4264.33 ms: own prefill 4263.53, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.805083
10:34:50 Done · request 66 · input 325,514 · cached 322,656 · deduplicated 2,816 · output 134 · tools 12·873d59e0 · TTFT 4.3s · 80.7 tok/s · 3.1 tok/cycle
10:34:50 Started · request 67 · input 327,384 · cached 325,504 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:34:53 TTFT of request 67: 2872.86 ms: own prefill 2872.12, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.743709
10:34:54 Done · request 67 · input 327,384 · cached 325,504 · deduplicated 128 · output 89 · tools 12·873d59e0 · TTFT 2.9s · 83.3 tok/s · 3.3 tok/cycle
10:34:54 Started · request 68 · input 328,145 · cached 327,360 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:34:54 Memory: in-service claim of request 68 needs 86.2 MiB, 17 pages: met past the host (0.0 MiB now, 0.0 later)
10:34:56 TTFT of request 68: 1272.86 ms: own prefill 1272.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.820207
10:35:07 Done · request 68 · input 328,145 · cached 327,360 · deduplicated 96 · output 1,510 · tools 12·873d59e0 · TTFT 1.3s · 130.3 tok/s · 5.3 tok/cycle
10:35:07 Started · request 69 · input 329,677 · cached 328,128 · reuse ended: KV matched 1,504 tokens past the last state · effort xhigh · thinking on
10:35:10 TTFT of request 69: 2292.4 ms: own prefill 2291.66, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.743833
10:35:11 Done · request 69 · input 329,677 · cached 328,128 · deduplicated 1,504 · output 243 · tools 12·873d59e0 · TTFT 2.3s · 145.5 tok/s · 6.5 tok/cycle
10:35:11 Started · request 70 · input 329,942 · cached 329,664 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:35:12 TTFT of request 70: 561.037 ms: own prefill 560.326, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.711416
10:35:13 Done · request 70 · input 329,942 · cached 329,664 · deduplicated 224 · output 118 · tools 12·873d59e0 · TTFT 0.6s · 82.2 tok/s · 3.2 tok/cycle
10:35:13 Started · request 71 · input 331,342 · cached 329,920 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
10:35:16 TTFT of request 71: 2267.44 ms: own prefill 2266.64, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.79875
10:35:17 Done · request 71 · input 331,342 · cached 329,920 · deduplicated 128 · output 106 · tools 12·873d59e0 · TTFT 2.3s · 89.3 tok/s · 3.4 tok/cycle
10:35:17 Started · request 72 · input 331,552 · cached 331,328 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:35:18 TTFT of request 72: 459.113 ms: own prefill 458.407, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.70625
10:35:19 Done · request 72 · input 331,552 · cached 331,328 · deduplicated 96 · output 87 · tools 12·873d59e0 · TTFT 0.5s · 85.7 tok/s · 3.4 tok/cycle
10:35:19 Started · request 73 · input 332,130 · cached 331,520 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:35:20 TTFT of request 73: 1028.33 ms: own prefill 1027.57, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.761917
10:35:25 Done · request 73 · input 332,130 · cached 331,520 · deduplicated 96 · output 626 · tools 12·873d59e0 · TTFT 1.0s · 112.2 tok/s · 4.5 tok/cycle
10:35:25 Started · request 74 · input 332,778 · cached 332,096 · reuse ended: KV matched 640 tokens past the last state · effort xhigh · thinking on
10:35:26 TTFT of request 74: 1114.24 ms: own prefill 1113.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.755333
10:35:28 Done · request 74 · input 332,778 · cached 332,096 · deduplicated 640 · output 96 · tools 12·873d59e0 · TTFT 1.1s · 85.6 tok/s · 3.5 tok/cycle
10:35:28 Started · request 75 · input 334,551 · cached 332,768 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:35:30 TTFT of request 75: 2742.76 ms: own prefill 2741.96, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.800666
10:35:44 Memory: in-service claim of request 75 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:35:53 Done · request 75 · input 334,551 · cached 332,768 · deduplicated 96 · output 2,654 · tools 12·873d59e0 · TTFT 2.7s · 115.7 tok/s · 4.7 tok/cycle
10:35:54 Started · request 76 · input 337,227 · cached 334,528 · reuse ended: KV matched 2,656 tokens past the last state · effort xhigh · thinking on
10:35:58 TTFT of request 76: 4070.4 ms: own prefill 4069.51, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.887084
10:36:11 Done · request 76 · input 337,227 · cached 334,528 · deduplicated 2,656 · output 1,256 · tools 12·873d59e0 · TTFT 4.1s · 92.3 tok/s · 3.6 tok/cycle
10:36:11 Started · request 77 · input 339,185 · cached 337,216 · reuse ended: KV matched 1,248 tokens past the last state · effort xhigh · thinking on
10:36:14 TTFT of request 77: 3010.74 ms: own prefill 3009.59, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.15321
10:36:15 Done · request 77 · input 339,185 · cached 337,216 · deduplicated 1,248 · output 81 · tools 12·873d59e0 · TTFT 3.0s · 99.7 tok/s · 4.2 tok/cycle
10:36:15 Started · request 78 · input 339,873 · cached 339,168 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:36:16 TTFT of request 78: 1209.67 ms: own prefill 1208.87, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.804668
10:36:29 Done · request 78 · input 339,873 · cached 339,168 · deduplicated 96 · output 1,753 · tools 12·873d59e0 · TTFT 1.2s · 137.4 tok/s · 6.0 tok/cycle
10:36:29 Started · request 79 · input 341,648 · cached 339,840 · reuse ended: KV matched 1,760 tokens past the last state · effort xhigh · thinking on
10:36:32 TTFT of request 79: 2821.13 ms: own prefill 2819.86, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.27321
10:36:35 Done · request 79 · input 341,648 · cached 339,840 · deduplicated 1,760 · output 187 · tools 12·873d59e0 · TTFT 2.8s · 66.4 tok/s · 2.7 tok/cycle
10:36:35 Started · request 80 · input 343,322 · cached 341,632 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
10:36:38 TTFT of request 80: 2751.04 ms: own prefill 2750.07, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.976167
10:36:43 Done · request 80 · input 343,322 · cached 341,632 · deduplicated 192 · output 396 · tools 12·873d59e0 · TTFT 2.8s · 83.2 tok/s · 3.3 tok/cycle
10:36:50 Started · request 81 · input 343,749 · cached 343,296 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
10:36:51 TTFT of request 81: 811.261 ms: own prefill 810.178, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.08292
10:36:53 Done · request 81 · input 343,749 · cached 343,296 · deduplicated 288 · output 171 · tools 12·873d59e0 · TTFT 0.8s · 89.1 tok/s · 3.7 tok/cycle
10:36:53 Started · request 82 · input 344,856 · cached 343,744 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:36:53 Memory: in-service claim of request 82 needs 86.2 MiB, 29 pages: met past the host (0.0 MiB now, 0.0 later)
10:36:55 TTFT of request 82: 1853.85 ms: own prefill 1852.94, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.908167
10:36:56 Done · request 82 · input 344,856 · cached 343,744 · deduplicated 160 · output 97 · tools 12·873d59e0 · TTFT 1.9s · 82.7 tok/s · 3.4 tok/cycle
10:36:56 Started · request 83 · input 345,363 · cached 344,832 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:36:57 TTFT of request 83: 953.51 ms: own prefill 952.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.829625
10:36:58 Done · request 83 · input 345,363 · cached 344,832 · deduplicated 96 · output 72 · tools 12·873d59e0 · TTFT 1.0s · 91.6 tok/s · 3.7 tok/cycle
10:36:58 Started · request 84 · input 345,586 · cached 345,344 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
10:36:58 TTFT of request 84: 522.259 ms: own prefill 520.869, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.39075
10:37:04 Done · request 84 · input 345,586 · cached 345,344 · deduplicated 64 · output 502 · tools 12·873d59e0 · TTFT 0.5s · 89.6 tok/s · 3.8 tok/cycle
10:37:04 Started · request 85 · input 346,112 · cached 345,568 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
10:37:05 TTFT of request 85: 916.489 ms: own prefill 915.469, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.01996
10:37:06 Done · request 85 · input 346,112 · cached 345,568 · deduplicated 512 · output 96 · tools 12·873d59e0 · TTFT 0.9s · 98.5 tok/s · 4.1 tok/cycle
10:36:53 Started · request 82 · input 344,856 · cached 343,744 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:36:53 Memory: in-service claim of request 82 needs 86.2 MiB, 29 pages: met past the host (0.0 MiB now, 0.0 later)
10:36:55 TTFT of request 82: 1853.85 ms: own prefill 1852.94, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.908167
10:36:56 Done · request 82 · input 344,856 · cached 343,744 · deduplicated 160 · output 97 · tools 12·873d59e0 · TTFT 1.9s · 82.7 tok/s · 3.4 tok/cycle
10:36:56 Started · request 83 · input 345,363 · cached 344,832 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:36:57 TTFT of request 83: 953.51 ms: own prefill 952.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.829625
10:36:58 Done · request 83 · input 345,363 · cached 344,832 · deduplicated 96 · output 72 · tools 12·873d59e0 · TTFT 1.0s · 91.6 tok/s · 3.7 tok/cycle
10:36:58 Started · request 84 · input 345,586 · cached 345,344 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
10:36:58 TTFT of request 84: 522.259 ms: own prefill 520.869, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.39075
10:37:04 Done · request 84 · input 345,586 · cached 345,344 · deduplicated 64 · output 502 · tools 12·873d59e0 · TTFT 0.5s · 89.6 tok/s · 3.8 tok/cycle
10:37:04 Started · request 85 · input 346,112 · cached 345,568 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
10:37:05 TTFT of request 85: 916.489 ms: own prefill 915.469, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.01996
10:37:06 Done · request 85 · input 346,112 · cached 345,568 · deduplicated 512 · output 96 · tools 12·873d59e0 · TTFT 0.9s · 98.5 tok/s · 4.1 tok/cycle
10:37:44 Started · request 86 · input 346,239 · cached 346,080 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:37:44 TTFT of request 86: 425.046 ms: own prefill 423.908, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.13767
10:38:26 Done · request 86 · input 346,239 · cached 346,080 · deduplicated 96 · output 4,082 · tools 12·873d59e0 · TTFT 0.4s · 96.7 tok/s · 3.8 tok/cycle
10:38:26 Started · request 87 · input 350,344 · cached 346,208 · reuse ended: KV matched 4,096 tokens past the last state · effort xhigh · thinking on
10:38:33 TTFT of request 87: 6344.42 ms: own prefill 6342.03, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.39308
10:38:56 Memory: in-service claim of request 87 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:39:06 Done · request 87 · input 350,344 · cached 346,208 · deduplicated 4,000 · output 3,086 · tools 12·873d59e0 · TTFT 6.3s · 94.0 tok/s · 3.7 tok/cycle
10:39:06 Started · request 88 · input 353,453 · cached 350,336 · reuse ended: KV matched 3,072 tokens past the last state · effort xhigh · thinking on
10:39:10 TTFT of request 88: 4731.19 ms: own prefill 4730.22, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.975793
10:40:16 Done · request 88 · input 353,453 · cached 350,336 · deduplicated 3,072 · output 5,924 · tools 12·873d59e0 · TTFT 4.7s · 90.8 tok/s · 3.4 tok/cycle
10:40:16 Started · request 89 · input 359,399 · cached 353,440 · reuse ended: KV matched 5,920 tokens past the last state · effort xhigh · thinking on
10:40:25 TTFT of request 89: 8662.46 ms: own prefill 8658.61, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.85017
10:40:36 Memory: in-service claim of request 89 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:41:00 Done · request 89 · input 359,399 · cached 353,440 · deduplicated 4,960 · output 3,654 · tools 12·873d59e0 · TTFT 8.7s · 102.4 tok/s ·
 3.9 tok/cycle
10:41:00 Started · request 90 · input 363,076 · cached 359,392 · reuse ended: KV matched 3,648 tokens past the last state · effort xhigh · thinking on
10:41:06 TTFT of request 90: 5382.46 ms: own prefill 5381.39, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.07154
10:41:39 Done · request 90 · input 363,076 · cached 359,392 · deduplicated 3,648 · output 3,061 · tools 12·873d59e0 · TTFT 5.4s · 93.4 tok/s · 3.5 tok/cycle
10:41:39 Started · request 91 · input 366,160 · cached 363,072 · reuse ended: KV matched 3,040 tokens past the last state · effort xhigh · thinking on
10:41:43 TTFT of request 91: 4585.16 ms: own prefill 4584.17, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.991041
10:42:11 Memory: in-service claim of request 91 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:42:17 Done · request 91 · input 366,160 · cached 363,072 · deduplicated 3,040 · output 2,879 · tools 12·873d59e0 · TTFT 4.6s · 86.6 tok/s · 3.2 tok/cycle
10:42:17 Started · request 92 · input 370,058 · cached 366,144 · reuse ended: KV matched 2,880 tokens past the last state · effort xhigh · thinking on
10:42:23 TTFT of request 92: 5829.76 ms: own prefill 5828.85, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.916124
10:42:30 Done · request 92 · input 370,058 · cached 366,144 · deduplicated 2,880 · output 611 · tools 12·873d59e0 · TTFT 5.8s · 87.0 tok/s · 3.3 tok/cycle
10:42:30 Started · request 93 · input 371,118 · cached 370,048 · reuse ended: KV matched 608 tokens past the last state · effort xhigh · thinking on
10:42:31 TTFT of request 93: 1675.87 ms: own prefill 1675.03, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.847833
10:42:45 Done · request 93 · input 371,118 · cached 370,048 · deduplicated 608 · output 1,145 · tools 12·873d59e0 · TTFT 1.7s · 82.5 tok/s · 3.0 tok/cycle
10:42:45 Started · request 94 · input 372,886 · cached 371,104 · reuse ended: KV matched 1,152 tokens past the last state · effort xhigh · thinking on
10:42:48 TTFT of request 94: 2686.93 ms: own prefill 2686.06, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.870709
10:42:49 Done · request 94 · input 372,886 · cached 371,104 · deduplicated 1,152 · output 96 · tools 12·873d59e0 · TTFT 2.7s · 72.5 tok/s · 3.0 tok/cycle
10:42:50 Started · request 95 · input 374,191 · cached 372,864 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:42:52 TTFT of request 95: 2116.8 ms: own prefill 2115.82, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.980416
10:43:23 Memory: in-service claim of request 95 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:43:37 Done · request 95 · input 374,191 · cached 372,864 · deduplicated 96 · output 3,800 · tools 12·873d59e0 · TTFT 2.1s · 84.4 tok/s · 3.3 tok/cycle
10:43:37 Started · request 96 · input 378,711 · cached 374,176 · reuse ended: KV matched 3,808 tokens past the last state · effort xhigh · thinking on
10:43:44 TTFT of request 96: 7177.46 ms: own prefill 7175.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.09
10:44:02 Done · request 96 · input 378,711 · cached 374,176 · deduplicated 3,808 · output 1,799 · tools 12·873d59e0 · TTFT 7.2s · 100.9 tok/s ·
 4.2 tok/cycle
10:44:02 Started · request 97 · input 380,532 · cached 378,688 · reuse ended: KV matched 1,792 tokens past the last state · effort xhigh · thinking on
10:44:05 TTFT of request 97: 2930.5 ms: own prefill 2929.67, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.827417
10:44:55 Done · request 97 · input 380,532 · cached 378,688 · deduplicated 1,792 · output 4,037 · tools 12·873d59e0 · TTFT 2.9s · 81.2 tok/s · 3.2 tok/cycle
10:44:55 Started · request 98 · input 384,699 · cached 380,512 · reuse ended: KV matched 3,072 tokens past the last state · effort xhigh · thinking on
10:45:01 TTFT of request 98: 6460.42 ms: own prefill 6458.63, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.78592
10:45:05 Memory: in-service claim of request 98 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:46:10 Done · request 98 · input 384,699 · cached 380,512 · deduplicated 2,464 · output 5,245 · tools 12·873d59e0 · TTFT 6.5s · 76.8 tok/s · 3.0 tok/cycle
10:46:10 Started · request 99 · input 391,391 · cached 384,672 · reuse ended: KV matched 5,248 tokens past the last state · effort xhigh · thinking on
10:46:21 TTFT of request 99: 10654.5 ms: own prefill 10651.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.26308
10:46:44 Memory: in-service claim of request 99 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:47:02 Done · request 99 · input 391,391 · cached 384,672 · deduplicated 5,248 · output 3,235 · tools 12·873d59e0 · TTFT 10.7s · 77.3 tok/s ·
 3.0 tok/cycle
10:47:03 Started · request 100 · input 394,718 · cached 391,360 · reuse ended: KV matched 3,264 tokens past the last state · effort xhigh · thinking on
10:47:08 TTFT of request 100: 5221.16 ms: own prefill 5220.21, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.959042
10:48:37 Memory: in-service claim of request 100 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:48:58 Done · request 100 · input 394,718 · cached 391,360 · deduplicated 3,264 · output 8,437 · tools 12·873d59e0 · TTFT 5.2s · 76.5 tok/s ·
 3.0 tok/cycle
10:48:58 Started · request 101 · input 403,653 · cached 394,688 · reuse ended: KV matched 8,448 tokens past the last state · effort xhigh · thinking on
10:49:12 TTFT of request 101: 14262 ms: own prefill 14254.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 7.4765
10:50:08 Memory: in-service claim of request 101 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:50:20 Done · request 101 · input 403,653 · cached 394,688 · deduplicated 8,448 · output 7,336 · tools 12·873d59e0 · TTFT 14.3s · 108.6 tok/s · 4.5 tok/cycle
10:50:20 Started · request 102 · input 411,012 · cached 403,648 · reuse ended: KV matched 7,328 tokens past the last state · effort xhigh · thinking on
10:50:32 TTFT of request 102: 11745.3 ms: own prefill 11744, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.28921
10:50:39 Done · request 102 · input 411,012 · cached 403,648 · deduplicated 7,328 · output 571 · tools 12·873d59e0 · TTFT 11.7s · 78.4 tok/s · 3.1 tok/cycle
10:50:39 Started · request 103 · input 411,668 · cached 411,008 · reuse ended: KV matched 544 tokens past the last state · effort xhigh · thinking on
10:50:41 TTFT of request 103: 1177.46 ms: own prefill 1176.35, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.11442
10:50:42 Done · request 103 · input 411,668 · cached 411,008 · deduplicated 544 · output 104 · tools 12·873d59e0 · TTFT 1.2s · 103.7 tok/s · 4.7 tok/cycle
10:50:42 Started · request 104 · input 411,795 · cached 411,648 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:50:42 TTFT of request 104: 400.278 ms: own prefill 399.239, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.03854
10:50:44 Done · request 104 · input 411,795 · cached 411,648 · deduplicated 96 · output 189 · tools 12·873d59e0 · TTFT 0.4s · 97.7 tok/s · 4.2 tok/cycle
10:50:44 Started · request 105 · input 412,007 · cached 411,776 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
10:50:45 TTFT of request 105: 513.731 ms: own prefill 512.795, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.936083
10:50:47 Done · request 105 · input 412,007 · cached 411,776 · deduplicated 192 · output 342 · tools 12·873d59e0 · TTFT 0.5s · 144.0 tok/s · 7.2 tok/cycle
10:50:47 Started · request 106 · input 412,372 · cached 412,000 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
10:50:48 TTFT of request 106: 727.378 ms: own prefill 726.35, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.02746
10:50:50 Done · request 106 · input 412,372 · cached 412,000 · deduplicated 320 · output 222 · tools 12·873d59e0 · TTFT 0.7s · 136.8 tok/s · 6.5 tok/cycle
10:50:50 Started · request 107 · input 412,617 · cached 412,352 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:50:50 TTFT of request 107: 579.793 ms: own prefill 578.715, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.078
10:50:52 Done · request 107 · input 412,617 · cached 412,352 · deduplicated 224 · output 263 · tools 12·873d59e0 · TTFT 0.6s · 140.8 tok/s · 6.9 tok/cycle
10:50:52 Started · request 108 · input 412,903 · cached 412,608 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
10:50:53 TTFT of request 108: 613.973 ms: own prefill 612.991, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.9825
10:50:58 Done · request 108 · input 412,903 · cached 412,608 · deduplicated 256 · output 587 · tools 12·873d59e0 · TTFT 0.6s · 113.5 tok/s · 4.8 tok/cycle
10:50:58 Started · request 109 · input 413,513 · cached 412,896 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
10:51:00 TTFT of request 109: 1091.35 ms: own prefill 1090.28, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.07762
10:51:03 Done · request 109 · input 413,513 · cached 412,896 · deduplicated 576 · output 241 · tools 12·873d59e0 · TTFT 1.1s · 76.7 tok/s · 3.1 tok/cycle
10:51:03 Started · request 110 · input 413,768 · cached 413,504 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:51:04 TTFT of request 110: 565.166 ms: own prefill 564.095, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.07071
10:51:05 Done · request 110 · input 413,768 · cached 413,504 · deduplicated 224 · output 166 · tools 12·873d59e0 · TTFT 0.6s · 85.6 tok/s · 3.5 tok/cycle
10:51:06 Started · request 111 · input 413,951 · cached 413,760 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:51:06 TTFT of request 111: 452.477 ms: own prefill 451.499, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.977583
10:51:57 Memory: in-service claim of request 111 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:52:09 Done · request 111 · input 413,951 · cached 413,760 · deduplicated 160 · output 4,817 · tools 12·873d59e0 · TTFT 0.5s · 76.2 tok/s · 3.0 tok/cycle
10:52:09 Started · request 112 · input 420,127 · cached 413,920 · reuse ended: KV matched 4,832 tokens past the last state · effort xhigh · thinking on
10:52:19 TTFT of request 112: 9943.49 ms: own prefill 9939.02, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 4.47446
10:52:51 Done · request 112 · input 420,127 · cached 413,920 · deduplicated 4,832 · output 2,579 · tools 12·873d59e0 · TTFT 9.9s · 81.5 tok/s ·
 3.2 tok/cycle
10:52:51 Started · request 113 · input 422,729 · cached 420,096 · reuse ended: KV matched 2,592 tokens past the last state · effort xhigh · thinking on
10:52:55 TTFT of request 113: 4233.17 ms: own prefill 4232.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.12908
10:52:57 Done · request 113 · input 422,729 · cached 420,096 · deduplicated 2,592 · output 179 · tools 12·873d59e0 · TTFT 4.2s · 93.1 tok/s · 4.1 tok/cycle
10:52:58 Started · request 114 · input 422,931 · cached 422,720 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:52:58 TTFT of request 114: 489.952 ms: own prefill 488.844, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.10833
10:53:03 Done · request 114 · input 422,931 · cached 422,720 · deduplicated 160 · output 588 · tools 12·873d59e0 · TTFT 0.5s · 116.8 tok/s · 5.0 tok/cycle
10:53:03 Started · request 115 · input 423,542 · cached 422,912 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
10:53:04 TTFT of request 115: 1100.57 ms: own prefill 1099.36, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.20529
10:53:05 Done · request 115 · input 423,542 · cached 422,912 · deduplicated 576 · output 92 · tools 12·873d59e0 · TTFT 1.1s · 86.5 tok/s · 3.6 tok/cycle
10:53:06 Started · request 116 · input 423,646 · cached 423,520 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:53:06 TTFT of request 116: 334.591 ms: own prefill 333.151, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.44029
10:53:25 Memory: in-service claim of request 116 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:53:40 Done · request 116 · input 423,646 · cached 423,520 · deduplicated 96 · output 4,287 · tools 12·873d59e0 · TTFT 0.3s · 125.1 tok/s · 4.9 tok/cycle
10:53:41 Started · request 117 · input 427,955 · cached 423,616 · reuse ended: KV matched 4,288 tokens past the last state · effort xhigh · thinking on
10:53:47 TTFT of request 117: 6448.66 ms: own prefill 6447.41, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.24863
10:53:52 Done · request 117 · input 427,955 · cached 423,616 · deduplicated 4,288 · output 612 · tools 12·873d59e0 · TTFT 6.4s · 112.7 tok/s · 4.2 tok/cycle
10:53:53 Started · request 118 · input 428,589 · cached 427,936 · reuse ended: KV matched 608 tokens past the last state · effort xhigh · thinking on
10:53:54 TTFT of request 118: 1127.44 ms: own prefill 1126.39, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.05096
10:53:56 Done · request 118 · input 428,589 · cached 427,936 · deduplicated 608 · output 266 · tools 12·873d59e0 · TTFT 1.1s · 122.6 tok/s · 5.1 tok/cycle
10:53:56 Started · request 119 · input 428,877 · cached 428,576 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
10:53:57 TTFT of request 119: 593.55 ms: own prefill 592.513, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.03712
10:54:00 Done · request 119 · input 428,877 · cached 428,576 · deduplicated 256 · output 314 · tools 12·873d59e0 · TTFT 0.6s · 96.8 tok/s · 3.7 tok/cycle
10:54:00 Started · request 120 · input 430,220 · cached 428,864 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
10:54:02 TTFT of request 120: 2112.86 ms: own prefill 2111.94, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.920292
10:54:04 Done · request 120 · input 430,220 · cached 428,864 · deduplicated 320 · output 221 · tools 12·873d59e0 · TTFT 2.1s · 120.1 tok/s · 4.9 tok/cycle
10:54:04 Started · request 121 · input 430,463 · cached 430,208 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
10:54:05 TTFT of request 121: 513.029 ms: own prefill 511.948, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.081
10:54:11 Done · request 121 · input 430,463 · cached 430,208 · deduplicated 224 · output 571 · tools 12·873d59e0 · TTFT 0.5s · 84.5 tok/s · 3.0 tok/cycle
10:54:11 Started · request 122 · input 432,293 · cached 430,432 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
10:54:14 TTFT of request 122: 2770.84 ms: own prefill 2769.79, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.05408
10:54:22 Done · request 122 · input 432,293 · cached 430,432 · deduplicated 576 · output 1,492 · tools 12·873d59e0 · TTFT 2.8s · 183.0 tok/s · 8.1 tok/cycle
10:54:23 Started · request 123 · input 433,807 · cached 432,288 · reuse ended: KV matched 1,472 tokens past the last state · effort xhigh · thinking on
10:54:25 TTFT of request 123: 2285.53 ms: own prefill 2284.46, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.07117
10:54:26 Done · request 123 · input 433,807 · cached 432,288 · deduplicated 352 · output 91 · tools 12·873d59e0 · TTFT 2.3s · 87.6 tok/s · 3.5 tok/cycle
10:54:26 Started · request 124 · input 434,431 · cached 433,792 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:54:26 Memory: in-service claim of request 124 needs 86.2 MiB, 10 pages: met past the host (0.0 MiB now, 0.0 later)
10:54:27 TTFT of request 124: 1061.02 ms: own prefill 1059.93, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.09062
10:54:28 Done · request 124 · input 434,431 · cached 433,792 · deduplicated 96 · output 161 · tools 12·873d59e0 · TTFT 1.1s · 123.6 tok/s · 5.2 tok/cycle
10:54:28 Started · request 125 · input 434,614 · cached 434,400 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
10:54:29 TTFT of request 125: 472.006 ms: own prefill 470.963, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.04242
10:54:32 Done · request 125 · input 434,614 · cached 434,400 · deduplicated 160 · output 360 · tools 12·873d59e0 · TTFT 0.5s · 115.3 tok/s · 4.5 tok/cycle
10:54:32 Started · request 126 · input 434,996 · cached 434,592 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
10:54:33 TTFT of request 126: 741.852 ms: own prefill 740.778, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.07425
10:54:34 Done · request 126 · input 434,996 · cached 434,592 · deduplicated 352 · output 94 · tools 12·873d59e0 · TTFT 0.7s · 118.1 tok/s · 4.7 tok/cycle
10:54:34 Started · request 127 · input 435,216 · cached 434,976 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
10:54:35 TTFT of request 127: 516.767 ms: own prefill 515.772, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.995042
10:54:48 Done · request 127 · input 435,216 · cached 434,976 · deduplicated 96 · output 1,114 · tools 12·873d59e0 · TTFT 0.5s · 85.1 tok/s · 3.1 tok/cycle
10:54:48 Started · request 128 · input 436,714 · cached 435,200 · reuse ended: KV matched 1,120 tokens past the last state · effort xhigh · thinking on
10:54:50 TTFT of request 128: 2335.24 ms: own prefill 2334.15, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.09421
10:55:10 Done · request 128 · input 436,714 · cached 435,200 · deduplicated 1,120 · output 2,390 · tools 12·873d59e0 · TTFT 2.3s · 122.8 tok/s
· 4.8 tok/cycle
10:55:10 Started · request 129 · input 439,127 · cached 436,704 · reuse ended: KV matched 2,368 tokens past the last state · effort xhigh · thinking on
10:55:14 TTFT of request 129: 3735.97 ms: own prefill 3734.87, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.09379
10:55:30 Done · request 129 · input 439,127 · cached 436,704 · deduplicated 2,368 · output 1,376 · tools 12·873d59e0 · TTFT 3.7s · 83.5 tok/s ·
 3.1 tok/cycle
10:55:35 Started · request 130 · input 440,708 · cached 439,104 · reuse ended: KV matched 1,376 tokens past the last state · effort xhigh · thinking on
10:55:37 TTFT of request 130: 2427.66 ms: own prefill 2426.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.06604
10:55:56 Memory: in-service claim of request 130 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:56:00 Done · request 130 · input 440,708 · cached 439,104 · deduplicated 1,376 · output 1,946 · tools 12·873d59e0 · TTFT 2.4s · 85.5 tok/s ·
 3.1 tok/cycle
10:56:00 Started · request 131 · input 444,137 · cached 440,704 · reuse ended: KV matched 1,920 tokens past the last state · effort xhigh · thinking on
10:56:05 TTFT of request 131: 5154.38 ms: own prefill 5152.47, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.90658
10:56:21 Done · request 131 · input 444,137 · cached 440,704 · deduplicated 1,920 · output 1,307 · tools 12·873d59e0 · TTFT 5.2s · 83.8 tok/s ·
 3.0 tok/cycle
10:56:21 Started · request 132 · input 446,922 · cached 444,128 · reuse ended: KV matched 1,312 tokens past the last state · effort xhigh · thinking on
10:56:25 TTFT of request 132: 4266.22 ms: own prefill 4264.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.02954
10:57:02 Done · request 132 · input 446,922 · cached 444,128 · deduplicated 1,312 · output 3,084 · tools 12·873d59e0 · TTFT 4.3s · 82.5 tok/s ·
 2.9 tok/cycle
10:57:02 Started · request 133 · input 450,896 · cached 446,912 · reuse ended: KV matched 3,072 tokens past the last state · effort xhigh · thinking on
10:57:05 Memory: in-service claim of request 133 needs 86.2 MiB, 10 pages: met past the host (0.0 MiB now, 0.0 later)
10:57:08 TTFT of request 133: 5918.42 ms: own prefill 5916.51, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.90812
10:58:41 Memory: in-service claim of request 133 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
10:58:55 Done · request 133 · input 450,896 · cached 446,912 · deduplicated 1,600 · output 9,075 · tools 12·873d59e0 · TTFT 5.9s · 84.9 tok/s ·
 3.0 tok/cycle
10:58:55 Started · request 134 · input 460,354 · cached 450,880 · reuse ended: KV matched 9,088 tokens past the last state · effort xhigh · thinking on
10:59:09 TTFT of request 134: 13918.1 ms: own prefill 13912.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 5.90725
10:59:14 Done · request 134 · input 460,354 · cached 450,880 · deduplicated 9,088 · output 458 · tools 12·873d59e0 · TTFT 13.9s · 93.2 tok/s · 3.4 tok/cycle
10:59:14 Started · request 135 · input 461,554 · cached 460,320 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
10:59:16 TTFT of request 135: 1959.85 ms: own prefill 1958.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.16546
10:59:30 Done · request 135 · input 461,554 · cached 460,320 · deduplicated 480 · output 1,290 · tools 12·873d59e0 · TTFT 2.0s · 98.2 tok/s · 3.6 tok/cycle
10:59:30 Started · request 136 · input 463,040 · cached 461,536 · reuse ended: KV matched 1,280 tokens past the last state · effort xhigh · thinking on
10:59:32 TTFT of request 136: 2261.53 ms: own prefill 2260.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.15454
10:59:48 Done · request 136 · input 463,040 · cached 461,536 · deduplicated 1,280 · output 1,542 · tools 12·873d59e0 · TTFT 2.3s · 97.8 tok/s ·
 3.6 tok/cycle
10:59:48 Started · request 137 · input 464,981 · cached 463,008 · reuse ended: KV matched 1,568 tokens past the last state · effort xhigh · thinking on
10:59:51 TTFT of request 137: 2943.45 ms: own prefill 2942.27, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.17983
11:00:10 Memory: in-service claim of request 137 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:00:45 Done · request 137 · input 464,981 · cached 463,008 · deduplicated 1,568 · output 5,188 · tools 12·873d59e0 · TTFT 2.9s · 97.0 tok/s ·
 3.6 tok/cycle
11:00:45 Started · request 138 · input 470,951 · cached 464,960 · reuse ended: KV matched 5,184 tokens past the last state · effort xhigh · thinking on
11:00:54 TTFT of request 138: 8843.39 ms: own prefill 8842.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.34733
11:01:02 Done · request 138 · input 470,951 · cached 464,960 · deduplicated 5,184 · output 891 · tools 12·873d59e0 · TTFT 8.8s · 102.6 tok/s · 3.9 tok/cycle
11:01:03 Started · request 139 · input 471,865 · cached 470,944 · reuse ended: KV matched 896 tokens past the last state · effort xhigh · thinking on
11:01:04 TTFT of request 139: 1479.42 ms: own prefill 1478.25, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.16787
11:01:06 Done · request 139 · input 471,865 · cached 470,944 · deduplicated 896 · output 147 · tools 12·873d59e0 · TTFT 1.5s · 105.2 tok/s · 4.1 tok/cycle
11:01:10 Started · request 140 · input 472,042 · cached 471,840 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
11:01:10 TTFT of request 140: 475.135 ms: own prefill 473.911, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.22396
11:01:45 Memory: in-service claim of request 140 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:02:10 Done · request 140 · input 472,042 · cached 471,840 · deduplicated 160 · output 5,374 · tools 12·873d59e0 · TTFT 0.5s · 90.0 tok/s · 3.3 tok/cycle
11:02:10 Started · request 141 · input 477,879 · cached 472,032 · reuse ended: KV matched 5,376 tokens past the last state · effort xhigh · thinking on
11:02:19 TTFT of request 141: 8704.19 ms: own prefill 8699.24, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 4.94242
11:02:31 Done · request 141 · input 477,879 · cached 472,032 · deduplicated 5,376 · output 1,311 · tools 12·873d59e0 · TTFT 8.7s · 109.4 tok/s
· 4.1 tok/cycle
11:02:31 Started · request 142 · input 479,211 · cached 477,856 · reuse ended: KV matched 1,312 tokens past the last state · effort xhigh · thinking on
11:02:33 TTFT of request 142: 2123.57 ms: own prefill 2122.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.969083
11:02:52 Done · request 142 · input 479,211 · cached 477,856 · deduplicated 1,312 · output 1,928 · tools 12·873d59e0 · TTFT 2.1s · 103.9 tok/s
· 3.9 tok/cycle
11:02:52 Started · request 143 · input 481,162 · cached 479,200 · reuse ended: KV matched 1,920 tokens past the last state · effort xhigh · thinking on
11:02:55 TTFT of request 143: 2989.48 ms: own prefill 2988.24, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.23158
11:03:06 Done · request 143 · input 481,162 · cached 479,200 · deduplicated 1,920 · output 1,003 · tools 12·873d59e0 · TTFT 3.0s · 90.4 tok/s ·
 3.3 tok/cycle
11:03:09 Started · request 144 · input 482,358 · cached 481,152 · reuse ended: KV matched 992 tokens past the last state · effort xhigh · thinking on
11:03:11 TTFT of request 144: 1915.3 ms: own prefill 1914.33, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.978416
11:03:20 Memory: in-service claim of request 144 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:03:29 Done · request 144 · input 482,358 · cached 481,152 · deduplicated 960 · output 1,952 · tools 12·873d59e0 · TTFT 1.9s · 108.3 tok/s · 4.1 tok/cycle
11:03:29 Started · request 145 · input 484,332 · cached 482,336 · reuse ended: KV matched 1,952 tokens past the last state · effort xhigh · thinking on
11:03:32 TTFT of request 145: 3055.89 ms: own prefill 3054.85, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.03842
11:03:43 Done · request 145 · input 484,332 · cached 482,336 · deduplicated 1,952 · output 1,474 · tools 12·873d59e0 · TTFT 3.1s · 128.9 tok/s
· 5.1 tok/cycle
11:03:44 Started · request 146 · input 485,829 · cached 484,320 · reuse ended: KV matched 1,472 tokens past the last state · effort xhigh · thinking on
11:03:46 TTFT of request 146: 2359.45 ms: own prefill 2358.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.26071
11:03:58 Done · request 146 · input 485,829 · cached 484,320 · deduplicated 1,472 · output 1,366 · tools 12·873d59e0 · TTFT 2.4s · 116.2 tok/s
· 4.4 tok/cycle
11:03:58 Started · request 147 · input 487,217 · cached 485,824 · reuse ended: KV matched 1,344 tokens past the last state · effort xhigh · thinking on
11:04:00 TTFT of request 147: 2169.69 ms: own prefill 2168.57, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.12083
11:04:17 Done · request 147 · input 487,217 · cached 485,824 · deduplicated 1,344 · output 2,033 · tools 12·873d59e0 · TTFT 2.2s · 121.4 tok/s
· 4.8 tok/cycle
11:04:17 Started · request 148 · input 489,273 · cached 487,200 · reuse ended: KV matched 2,048 tokens past the last state · effort xhigh · thinking on
11:04:20 TTFT of request 148: 3173.06 ms: own prefill 3171.72, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.33963
11:04:26 Done · request 148 · input 489,273 · cached 487,200 · deduplicated 2,048 · output 513 · tools 12·873d59e0 · TTFT 3.2s · 81.6 tok/s · 2.9 tok/cycle
11:04:27 Started · request 149 · input 489,798 · cached 489,248 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
11:04:28 TTFT of request 149: 953.502 ms: own prefill 952.262, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.24067
11:04:41 Memory: in-service claim of request 149 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:04:42 Done · request 149 · input 489,798 · cached 489,248 · deduplicated 512 · output 1,793 · tools 12·873d59e0 · TTFT 1.0s · 127.4 tok/s · 5.0 tok/cycle
11:04:42 Started · request 150 · input 491,611 · cached 489,792 · reuse ended: KV matched 1,792 tokens past the last state · effort xhigh · thinking on
11:04:45 TTFT of request 150: 2805.25 ms: own prefill 2803.97, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.28238
11:04:46 Done · request 150 · input 491,611 · cached 489,792 · deduplicated 1,792 · output 113 · tools 12·873d59e0 · TTFT 2.8s · 110.8 tok/s · 4.5 tok/cycle
11:04:53 Started · request 151 · input 491,993 · cached 491,584 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
11:04:54 TTFT of request 151: 800.127 ms: own prefill 798.936, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.19113
11:05:12 Done · request 151 · input 491,993 · cached 491,584 · deduplicated 128 · output 1,758 · tools 12·873d59e0 · TTFT 0.8s · 95.5 tok/s · 3.6 tok/cycle
11:05:12 Started · request 152 · input 493,774 · cached 491,968 · reuse ended: KV matched 1,760 tokens past the last state · effort xhigh · thinking on
11:05:15 TTFT of request 152: 2768.57 ms: own prefill 2767.36, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.21071
11:05:18 Done · request 152 · input 493,774 · cached 491,968 · deduplicated 1,760 · output 350 · tools 12·873d59e0 · TTFT 2.8s · 136.2 tok/s · 5.9 tok/cycle
11:05:18 Started · request 153 · input 494,147 · cached 493,760 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
11:05:19 TTFT of request 153: 748.207 ms: own prefill 747.038, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.16971
11:05:25 Done · request 153 · input 494,147 · cached 493,760 · deduplicated 352 · output 671 · tools 12·873d59e0 · TTFT 0.7s · 104.1 tok/s · 4.0 tok/cycle
11:05:25 Started · request 154 · input 495,855 · cached 494,112 · reuse ended: KV matched 704 tokens past the last state · effort xhigh · thinking on
11:05:28 TTFT of request 154: 2749.14 ms: own prefill 2747.82, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.31642
11:05:30 Done · request 154 · input 495,855 · cached 494,112 · deduplicated 704 · output 216 · tools 12·873d59e0 · TTFT 2.7s · 105.6 tok/s · 4.1 tok/cycle
11:05:38 Started · request 155 · input 496,102 · cached 495,840 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
11:05:38 TTFT of request 155: 557.925 ms: own prefill 556.725, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.19921
11:05:44 Done · request 155 · input 496,102 · cached 495,840 · deduplicated 224 · output 562 · tools 12·873d59e0 · TTFT 0.6s · 89.9 tok/s · 3.3 tok/cycle
11:05:45 Started · request 156 · input 496,855 · cached 496,096 · reuse ended: KV matched 544 tokens past the last state · effort xhigh · thinking on
11:05:46 TTFT of request 156: 1256.66 ms: own prefill 1255.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.23058
11:06:14 Memory: in-service claim of request 156 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:06:27 Done · request 156 · input 496,855 · cached 496,096 · deduplicated 544 · output 4,016 · tools 12·873d59e0 · TTFT 1.3s · 97.5 tok/s · 3.6 tok/cycle
11:06:27 Started · request 157 · input 500,909 · cached 496,832 · reuse ended: KV matched 4,032 tokens past the last state · effort xhigh · thinking on
11:06:33 TTFT of request 157: 6041.87 ms: own prefill 6040.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.07283
11:06:49 Done · request 157 · input 500,909 · cached 496,832 · deduplicated 4,032 · output 1,539 · tools 12·873d59e0 · TTFT 6.0s · 97.3 tok/s ·
 3.6 tok/cycle
11:06:49 Started · request 158 · input 502,475 · cached 500,896 · reuse ended: KV matched 1,536 tokens past the last state · effort xhigh · thinking on
11:06:52 TTFT of request 158: 2408.33 ms: own prefill 2407.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.22354
11:06:56 Done · request 158 · input 502,475 · cached 500,896 · deduplicated 1,536 · output 552 · tools 12·873d59e0 · TTFT 2.4s · 130.8 tok/s · 5.2 tok/cycle
11:06:56 Started · request 159 · input 503,451 · cached 502,464 · reuse ended: KV matched 544 tokens past the last state · effort xhigh · thinking on
11:06:58 TTFT of request 159: 1600.44 ms: own prefill 1599.12, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.31813
11:07:05 Done · request 159 · input 503,451 · cached 502,464 · deduplicated 544 · output 643 · tools 12·873d59e0 · TTFT 1.6s · 90.1 tok/s · 3.3 tok/cycle
11:07:05 Started · request 160 · input 504,154 · cached 503,424 · reuse ended: KV matched 640 tokens past the last state · effort xhigh · thinking on
11:07:07 TTFT of request 160: 1203.62 ms: own prefill 1202.35, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.27671
11:07:16 Done · request 160 · input 504,154 · cached 503,424 · deduplicated 640 · output 903 · tools 12·873d59e0 · TTFT 1.2s · 91.1 tok/s · 3.3 tok/cycle
11:11:09 Started · request 161 · input 505,102 · cached 504,128 · reuse ended: KV matched 928 tokens past the last state · effort xhigh · thinking on
11:11:11 TTFT of request 161: 1554.12 ms: own prefill 1552.52, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.60317
11:11:43 Memory: in-service claim of request 161 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:12:31 Done · request 161 · input 505,102 · cached 504,128 · deduplicated 928 · output 6,991 · tools 12·873d59e0 · TTFT 1.6s · 86.8 tok/s · 3.2 tok/cycle
11:12:31 Started · request 162 · input 513,026 · cached 505,088 · reuse ended: KV matched 6,976 tokens past the last state · effort xhigh · thinking on
11:12:43 TTFT of request 162: 11929.3 ms: own prefill 11922.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 6.38996
11:12:53 Done · request 162 · input 513,026 · cached 505,088 · deduplicated 6,976 · output 829 · tools 12·873d59e0 · TTFT 11.9s · 81.7 tok/s · 2.9 tok/cycle
11:12:54 Started · request 163 · input 513,900 · cached 512,992 · reuse ended: KV matched 832 tokens past the last state · effort xhigh · thinking on
11:12:55 TTFT of request 163: 1482.07 ms: own prefill 1480.82, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.24946
11:12:56 Done · request 163 · input 513,900 · cached 512,992 · deduplicated 832 · output 75 · tools 12·873d59e0 · TTFT 1.5s · 73.2 tok/s · 3.1 tok/cycle
11:12:56 Started · request 164 · input 514,713 · cached 513,888 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
11:12:58 TTFT of request 164: 1442.63 ms: own prefill 1441.31, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.31288
11:13:13 Memory: in-service claim of request 164 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:14:13 Done · request 164 · input 514,713 · cached 513,888 · deduplicated 64 · output 7,218 · tools 12·873d59e0 · TTFT 1.4s · 95.8 tok/s · 3.6 tok/cycle
11:14:13 Started · request 165 · input 521,955 · cached 514,688 · reuse ended: KV matched 7,232 tokens past the last state · effort xhigh · thinking on
11:14:24 TTFT of request 165: 10889.1 ms: own prefill 10887.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.51638
11:14:28 Done · request 165 · input 521,955 · cached 514,688 · deduplicated 7,232 · output 427 · tools 12·873d59e0 · TTFT 10.9s · 116.8 tok/s ·
 4.7 tok/cycle
11:14:28 Started · request 166 · input 522,406 · cached 521,920 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
11:14:29 TTFT of request 166: 875.713 ms: own prefill 874.381, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.33154
11:14:30 Done · request 166 · input 522,406 · cached 521,920 · deduplicated 448 · output 134 · tools 12·873d59e0 · TTFT 0.9s · 107.9 tok/s · 4.3 tok/cycle
11:14:30 Started · request 167 · input 523,406 · cached 522,400 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
11:14:32 TTFT of request 167: 1674.96 ms: own prefill 1673.65, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.311
11:14:36 Done · request 167 · input 523,406 · cached 522,400 · deduplicated 128 · output 486 · tools 12·873d59e0 · TTFT 1.7s · 105.0 tok/s · 4.1 tok/cycle
11:14:37 Started · request 168 · input 523,914 · cached 523,392 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
11:14:38 TTFT of request 168: 938.861 ms: own prefill 937.598, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.26258
11:14:39 Done · request 168 · input 523,914 · cached 523,392 · deduplicated 352 · output 156 · tools 12·873d59e0 · TTFT 0.9s · 94.8 tok/s · 3.6 tok/cycle
11:14:39 Started · request 169 · input 524,260 · cached 523,904 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
11:14:40 TTFT of request 169: 701.796 ms: own prefill 700.517, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.27913
11:14:40 Memory: in-service claim of request 169 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:14:48 Done · request 169 · input 524,260 · cached 523,904 · output 870 · tools 12·873d59e0 · TTFT 0.7s · 115.1 tok/s · 4.6 tok/cycle
11:14:48 Started · request 170 · input 525,152 · cached 524,256 · reuse ended: KV matched 864 tokens past the last state · effort xhigh · thinking on
11:14:49 TTFT of request 170: 1453.27 ms: own prefill 1451.99, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.28133
11:14:50 Done · request 170 · input 525,152 · cached 524,256 · deduplicated 864 · output 120 · tools 12·873d59e0 · TTFT 1.5s · 110.3 tok/s · 4.6 tok/cycle
11:14:51 Started · request 171 · input 525,862 · cached 525,120 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
11:14:52 TTFT of request 171: 1312.46 ms: own prefill 1311.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.42125
11:15:50 Done · request 171 · input 525,862 · cached 525,120 · deduplicated 128 · output 5,039 · tools 12·873d59e0 · TTFT 1.3s · 86.2 tok/s · 3.1 tok/cycle
11:15:50 Started · request 172 · input 531,677 · cached 525,856 · reuse ended: KV matched 5,024 tokens past the last state · effort xhigh · thinking on
11:15:59 TTFT of request 172: 8992.93 ms: own prefill 8987.92, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 5.00625
11:16:01 Done · request 172 · input 531,677 · cached 525,856 · deduplicated 4,576 · output 97 · tools 12·873d59e0 · TTFT 9.0s · 84.2 tok/s · 3.2 tok/cycle
11:16:01 Started · request 173 · input 531,886 · cached 531,648 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:16:01 TTFT of request 173: 512.072 ms: own prefill 510.976, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.09604
11:16:02 Done · request 173 · input 531,886 · cached 531,648 · deduplicated 96 · output 97 · tools 12·873d59e0 · TTFT 0.5s · 97.6 tok/s · 4.0 tok/cycle
11:16:02 Started · request 174 · input 533,285 · cached 531,872 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:16:02 Memory: in-service claim of request 174 needs 86.2 MiB, 28 pages: met past the host (0.0 MiB now, 0.0 later)
11:16:05 TTFT of request 174: 2349.5 ms: own prefill 2348.16, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.34067
11:16:10 Done · request 174 · input 533,285 · cached 531,872 · deduplicated 96 · output 822 · tools 12·873d59e0 · TTFT 2.3s · 170.1 tok/s · 7.8 tok/cycle
11:16:10 Started · request 175 · input 534,130 · cached 533,280 · reuse ended: KV matched 800 tokens past the last state · effort xhigh · thinking on
11:16:11 TTFT of request 175: 1431.18 ms: own prefill 1429.83, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.34212
11:16:12 Done · request 175 · input 534,130 · cached 533,280 · deduplicated 800 · output 93 · tools 12·873d59e0 · TTFT 1.4s · 105.8 tok/s · 4.4 tok/cycle
11:16:12 Started · request 176 · input 534,655 · cached 534,112 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:16:13 TTFT of request 176: 996.09 ms: own prefill 994.983, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.10704
11:16:15 Done · request 176 · input 534,655 · cached 534,112 · deduplicated 96 · output 318 · tools 12·873d59e0 · TTFT 1.0s · 132.2 tok/s · 5.6 tok/cycle
11:16:16 Started · request 177 · input 534,996 · cached 534,624 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
11:16:16 TTFT of request 177: 718.459 ms: own prefill 717.159, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.3
11:16:18 Done · request 177 · input 534,996 · cached 534,624 · deduplicated 320 · output 172 · tools 12·873d59e0 · TTFT 0.7s · 100.5 tok/s · 3.7 tok/cycle
11:16:18 Started · request 178 · input 535,181 · cached 534,976 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
11:16:19 TTFT of request 178: 472.942 ms: own prefill 471.619, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.32313
11:17:22 Memory: in-service claim of request 178 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:18:23 Done · request 178 · input 535,181 · cached 534,976 · deduplicated 160 · output 10,796 · tools 12·873d59e0 · TTFT 0.5s · 86.8 tok/s · 3.2 tok/cycle
11:18:23 Started · request 179 · input 545,999 · cached 535,168 · reuse ended: KV matched 10,784 tokens past the last state · effort xhigh · thinking on
11:18:40 TTFT of request 179: 16562.3 ms: own prefill 16556.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 5.68604
11:18:41 Done · request 179 · input 545,999 · cached 535,168 · deduplicated 10,784 · output 111 · tools 12·873d59e0 · TTFT 16.6s · 88.1 tok/s ·
 3.5 tok/cycle
11:18:41 Started · request 180 · input 547,350 · cached 545,984 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:18:44 TTFT of request 180: 2270.36 ms: own prefill 2269.23, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.1235
11:18:57 Done · request 180 · input 547,350 · cached 545,984 · deduplicated 96 · output 1,226 · tools 12·873d59e0 · TTFT 2.3s · 94.7 tok/s · 3.5 tok/cycle
11:18:57 Started · request 181 · input 548,922 · cached 547,328 · reuse ended: KV matched 1,216 tokens past the last state · effort xhigh · thinking on
11:18:57 Memory: in-service claim of request 181 needs 86.2 MiB, 39 pages: met past the host (0.0 MiB now, 0.0 later)
11:18:59 TTFT of request 181: 2528.09 ms: own prefill 2526.75, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.34783
11:19:00 Done · request 181 · input 548,922 · cached 547,328 · deduplicated 1,216 · output 104 · tools 12·873d59e0 · TTFT 2.5s · 102.5 tok/s · 4.1 tok/cycle
11:19:00 Started · request 182 · input 549,049 · cached 548,896 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
11:19:01 TTFT of request 182: 407.436 ms: own prefill 406.063, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.37279
11:19:03 Done · request 182 · input 549,049 · cached 548,896 · deduplicated 128 · output 342 · tools 12·873d59e0 · TTFT 0.4s · 142.2 tok/s · 6.2 tok/cycle
11:19:03 Started · request 183 · input 549,414 · cached 549,024 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
11:19:04 TTFT of request 183: 771.599 ms: own prefill 770.287, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.31188
11:19:09 Done · request 183 · input 549,414 · cached 549,024 · deduplicated 352 · output 633 · tools 12·873d59e0 · TTFT 0.8s · 135.8 tok/s · 5.6 tok/cycle
11:19:09 Started · request 184 · input 550,070 · cached 549,408 · reuse ended: KV matched 608 tokens past the last state · effort xhigh · thinking on
11:19:10 TTFT of request 184: 1187.7 ms: own prefill 1186.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.27008
11:19:12 Done · request 184 · input 550,070 · cached 549,408 · deduplicated 608 · output 164 · tools 12·873d59e0 · TTFT 1.2s · 100.1 tok/s · 3.8 tok/cycle
11:19:12 Started · request 185 · input 550,246 · cached 550,048 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
11:19:13 TTFT of request 185: 463.545 ms: own prefill 462.18, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.36446
11:19:54 Done · request 185 · input 550,246 · cached 550,048 · deduplicated 160 · output 3,504 · tools 12·873d59e0 · TTFT 0.5s · 83.7 tok/s · 3.0 tok/cycle
11:19:55 Started · request 186 · input 563,968 · cached 550,240 · reuse ended: KV matched 3,488 tokens past the last state · effort xhigh · thinking on
11:20:05 Memory: in-service claim of request 186 needs 86.2 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:20:17 TTFT of request 186: 22063.8 ms: own prefill 22050.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 13.034
11:20:32 Memory: in-service claim of request 186 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:21:18 Done · request 186 · input 563,968 · cached 550,240 · deduplicated 3,488 · output 5,303 · tools 12·873d59e0 · TTFT 22.1s · 86.3 tok/s
· 3.2 tok/cycle
11:21:18 Started · request 187 · input 569,291 · cached 563,936 · reuse ended: KV matched 5,312 tokens past the last state · effort xhigh · thinking on
11:21:26 TTFT of request 187: 8278.3 ms: own prefill 8276.73, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.57013
11:21:46 Done · request 187 · input 569,291 · cached 563,936 · deduplicated 5,312 · output 2,029 · tools 12·873d59e0 · TTFT 8.3s · 105.9 tok/s
· 4.0 tok/cycle
11:21:46 Started · request 188 · input 571,339 · cached 569,280 · reuse ended: KV matched 2,016 tokens past the last state · effort xhigh · thinking on
11:21:49 TTFT of request 188: 3266.73 ms: own prefill 3265.26, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.4705
11:22:14 Memory: in-service claim of request 188 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:23:04 Done · request 188 · input 571,339 · cached 569,280 · deduplicated 2,016 · output 6,836 · tools 12·873d59e0 · TTFT 3.3s · 91.0 tok/s ·
 3.4 tok/cycle
11:23:04 Started · request 189 · input 578,204 · cached 571,328 · reuse ended: KV matched 6,816 tokens past the last state · effort xhigh · thinking on
11:23:15 TTFT of request 189: 10621 ms: own prefill 10615, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 6.00725
11:23:16 Done · request 189 · input 578,204 · cached 571,328 · deduplicated 6,816 · output 147 · tools 12·873d59e0 · TTFT 10.6s · 109.8 tok/s ·
 4.7 tok/cycle
11:23:17 Started · request 190 · input 578,380 · cached 578,176 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
11:23:17 TTFT of request 190: 507.367 ms: own prefill 505.912, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.45471
11:23:18 Done · request 190 · input 578,380 · cached 578,176 · deduplicated 160 · output 129 · tools 12·873d59e0 · TTFT 0.5s · 136.8 tok/s · 6.1 tok/cycle
11:23:18 Started · request 191 · input 578,538 · cached 578,368 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
11:23:19 TTFT of request 191: 463.679 ms: own prefill 462.137, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.54262
11:23:20 Done · request 191 · input 578,538 · cached 578,368 · deduplicated 128 · output 156 · tools 12·873d59e0 · TTFT 0.5s · 119.2 tok/s · 5.0 tok/cycle
11:23:20 Started · request 192 · input 578,723 · cached 578,528 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
11:23:21 TTFT of request 192: 486.653 ms: own prefill 485.278, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.37504
11:23:24 Done · request 192 · input 578,723 · cached 578,528 · deduplicated 160 · output 288 · tools 12·873d59e0 · TTFT 0.5s · 93.6 tok/s · 3.7 tok/cycle
11:23:24 Started · request 193 · input 579,040 · cached 578,688 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
11:23:25 TTFT of request 193: 697.144 ms: own prefill 695.747, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.39683
11:23:50 Done · request 193 · input 579,040 · cached 578,688 · deduplicated 320 · output 2,067 · tools 12·873d59e0 · TTFT 0.7s · 80.3 tok/s · 2.9 tok/cycle
11:27:39 Started · request 194 · input 581,174 · cached 579,008 · reuse ended: KV matched 2,080 tokens past the last state · effort xhigh · thinking on
11:27:43 TTFT of request 194: 3477.28 ms: own prefill 3474.76, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.52587
11:27:48 Memory: in-service claim of request 194 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:28:55 Done · request 194 · input 581,174 · cached 579,008 · deduplicated 576 · output 6,006 · tools 12·873d59e0 · TTFT 3.5s · 83.5 tok/s · 3.1 tok/cycle
11:28:55 Started · request 195 · input 589,013 · cached 581,152 · reuse ended: KV matched 6,016 tokens past the last state · effort xhigh · thinking on
11:29:07 TTFT of request 195: 12411.2 ms: own prefill 12404.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 6.30679
11:29:17 Memory: in-service claim of request 195 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:30:09 Done · request 195 · input 589,013 · cached 581,152 · deduplicated 6,016 · output 6,157 · tools 12·873d59e0 · TTFT 12.4s · 100.5 tok/s · 3.9 tok/cycle
11:30:09 Started · request 196 · input 595,207 · cached 588,992 · reuse ended: KV matched 6,176 tokens past the last state · effort xhigh · thinking on
11:30:19 TTFT of request 196: 9906 ms: own prefill 9904.32, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.68033
11:30:49 Memory: in-service claim of request 196 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:31:33 Done · request 196 · input 595,207 · cached 588,992 · deduplicated 6,176 · output 6,398 · tools 12·873d59e0 · TTFT 9.9s · 85.8 tok/s ·
 3.2 tok/cycle
11:31:33 Started · request 197 · input 602,200 · cached 595,200 · reuse ended: KV matched 6,400 tokens past the last state · effort xhigh · thinking on
11:31:44 TTFT of request 197: 11090.7 ms: own prefill 11085.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 5.43008
11:32:31 Memory: in-service claim of request 197 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:32:46 Done · request 197 · input 602,200 · cached 595,200 · deduplicated 6,400 · output 5,873 · tools 12·873d59e0 · TTFT 11.1s · 95.2 tok/s
· 3.6 tok/cycle
11:32:46 Started · request 198 · input 608,095 · cached 602,176 · reuse ended: KV matched 5,888 tokens past the last state · effort xhigh · thinking on
11:32:56 TTFT of request 198: 9380.95 ms: own prefill 9379.5, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.4515
11:33:16 Done · request 198 · input 608,095 · cached 602,176 · deduplicated 5,888 · output 2,501 · tools 12·873d59e0 · TTFT 9.4s · 124.4 tok/s
· 5.1 tok/cycle
11:33:16 Started · request 199 · input 610,619 · cached 608,064 · reuse ended: KV matched 2,528 tokens past the last state · effort xhigh · thinking on
11:33:20 TTFT of request 199: 4151.17 ms: own prefill 4149.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.61558
11:33:26 Done · request 199 · input 610,619 · cached 608,064 · deduplicated 2,528 · output 691 · tools 12·873d59e0 · TTFT 4.2s · 121.8 tok/s · 4.9 tok/cycle
11:33:26 Started · request 200 · input 611,333 · cached 610,592 · reuse ended: KV matched 704 tokens past the last state · effort xhigh · thinking on
11:33:27 TTFT of request 200: 1275.16 ms: own prefill 1273.92, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.24146
11:33:30 Done · request 200 · input 611,333 · cached 610,592 · deduplicated 704 · output 217 · tools 12·873d59e0 · TTFT 1.3s · 80.5 tok/s · 3.0 tok/cycle
11:33:30 Started · request 201 · input 611,564 · cached 611,328 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
11:33:31 TTFT of request 201: 521.869 ms: own prefill 519.443, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.42642
11:33:44 Done · request 201 · input 611,564 · cached 611,328 · deduplicated 192 · output 1,062 · tools 12·873d59e0 · TTFT 0.5s · 79.2 tok/s · 3.0 tok/cycle
11:33:47 Started · request 202 · input 613,110 · cached 611,552 · reuse ended: KV matched 1,056 tokens past the last state · effort xhigh · thinking on
11:33:50 TTFT of request 202: 2579.24 ms: own prefill 2577.74, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.50192
11:33:58 Done · request 202 · input 613,110 · cached 611,552 · deduplicated 1,056 · output 846 · tools 12·873d59e0 · TTFT 2.6s · 101.1 tok/s · 3.8 tok/cycle
11:33:58 Started · request 203 · input 614,037 · cached 613,088 · reuse ended: KV matched 864 tokens past the last state · effort xhigh · thinking on
11:34:00 TTFT of request 203: 1785.01 ms: own prefill 1741.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 43.8203
11:34:02 Done · request 203 · input 614,037 · cached 613,088 · deduplicated 352 · output 132 · tools 12·873d59e0 · TTFT 1.8s · 67.1 tok/s · 3.6 tok/cycle
11:34:02 Started · request 204 · input 614,452 · cached 614,016 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
11:34:02 Memory: in-service claim of request 204 needs 86.2 MiB, 5 pages: met past the host (0.0 MiB now, 0.0 later)
11:34:03 TTFT of request 204: 929.559 ms: own prefill 928.035, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.52325
11:34:15 Done · request 204 · input 614,452 · cached 614,016 · deduplicated 128 · output 1,348 · tools 12·873d59e0 · TTFT 0.9s · 110.6 tok/s · 4.9 tok/cycle
11:34:16 Started · request 205 · input 615,823 · cached 614,432 · reuse ended: KV matched 1,344 tokens past the last state · effort xhigh · thinking on
11:34:18 TTFT of request 205: 2419.79 ms: own prefill 2416.79, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.9955
11:34:22 Done · request 205 · input 615,823 · cached 614,432 · deduplicated 1,344 · output 298 · tools 12·873d59e0 · TTFT 2.4s · 87.3 tok/s · 3.6 tok/cycle
11:34:22 Started · request 206 · input 616,461 · cached 615,808 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
11:34:23 TTFT of request 206: 1215.83 ms: own prefill 1213.39, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.44825
11:34:27 Done · request 206 · input 616,461 · cached 615,808 · deduplicated 288 · output 364 · tools 12·873d59e0 · TTFT 1.2s · 85.3 tok/s · 3.5 tok/cycle
11:34:39 Started · request 207 · input 616,978 · cached 616,448 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
11:34:40 TTFT of request 207: 1034.53 ms: own prefill 1032.86, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.66879
11:35:10 Done · request 207 · input 616,978 · cached 616,448 · deduplicated 352 · output 2,463 · tools 12·873d59e0 · TTFT 1.0s · 81.8 tok/s · 3.3 tok/cycle
11:35:10 Started · request 208 · input 619,470 · cached 616,960 · reuse ended: KV matched 2,464 tokens past the last state · effort xhigh · thinking on
11:35:14 TTFT of request 208: 4395.82 ms: own prefill 4394.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.62121
11:35:18 Done · request 208 · input 619,470 · cached 616,960 · deduplicated 2,464 · output 375 · tools 12·873d59e0 · TTFT 4.4s · 105.9 tok/s · 4.4 tok/cycle
11:35:43 Memory: growth available; resource wait cleared
11:35:43 Memory: growth paused; waiting=0; suspended=0
11:35:45 Memory: growth available; resource wait cleared
11:35:45 Memory: growth paused; waiting=0; suspended=0
11:35:48 Memory: growth available; resource wait cleared
11:35:48 Memory: growth paused; waiting=0; suspended=0
11:35:50 Memory: growth available; resource wait cleared
11:35:50 Memory: growth paused; waiting=0; suspended=0
11:35:53 Memory: growth available; resource wait cleared
11:35:53 Memory: growth paused; waiting=0; suspended=0
11:35:55 Memory: growth available; resource wait cleared
11:35:55 Memory: growth paused; waiting=0; suspended=0
11:35:58 Memory: growth available; resource wait cleared
11:35:59 Memory: growth paused; waiting=0; suspended=0
11:36:03 Memory: growth available; resource wait cleared
11:36:03 Memory: growth paused; waiting=0; suspended=0
11:36:15 Memory: growth available; resource wait cleared
11:36:15 Memory: growth paused; waiting=0; suspended=0
11:36:18 Memory: growth available; resource wait cleared
11:36:18 Memory: growth paused; waiting=0; suspended=0
11:36:23 Memory: growth available; resource wait cleared
11:36:23 Memory: growth paused; waiting=0; suspended=0
11:37:03 Memory: growth available; resource wait cleared
11:37:03 Memory: growth paused; waiting=0; suspended=0
11:37:05 Memory: growth available; resource wait cleared
11:37:06 Memory: growth paused; waiting=0; suspended=0
11:37:08 Memory: growth available; resource wait cleared
11:37:08 Memory: growth paused; waiting=0; suspended=0
11:37:10 Memory: growth available; resource wait cleared
11:37:11 Memory: growth paused; waiting=0; suspended=0
11:37:13 Memory: growth available; resource wait cleared
11:37:14 Memory: growth paused; waiting=0; suspended=0
11:37:18 Memory: growth available; resource wait cleared
11:37:18 Memory: growth paused; waiting=0; suspended=0
11:37:23 Memory: growth available; resource wait cleared
11:37:23 Memory: growth paused; waiting=0; suspended=0
11:37:28 Memory: growth available; resource wait cleared
11:37:29 Memory: growth paused; waiting=0; suspended=0
11:39:18 Memory: growth available; resource wait cleared
11:39:18 Memory: growth paused; waiting=0; suspended=0
11:39:20 Memory: growth available; resource wait cleared
11:39:20 Memory: growth paused; waiting=0; suspended=0
11:39:24 Memory: growth available; resource wait cleared
11:39:24 Memory: growth paused; waiting=0; suspended=0
11:39:28 Memory: growth available; resource wait cleared
11:39:28 Memory: growth paused; waiting=0; suspended=0
11:39:30 Memory: growth available; resource wait cleared
11:39:31 Memory: growth paused; waiting=0; suspended=0
11:39:33 Memory: growth available; resource wait cleared
11:39:33 Memory: growth paused; waiting=0; suspended=0
11:39:38 Memory: growth available; resource wait cleared
11:39:38 Memory: growth paused; waiting=0; suspended=0
11:39:40 Started · request 209 · input 619,912 · cached 619,456 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
11:39:41 TTFT of request 209: 888.123 ms: own prefill 886.514, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.60829
11:39:50 Done · request 209 · input 619,912 · cached 619,456 · deduplicated 384 · output 813 · tools 12·873d59e0 · TTFT 0.9s · 88.2 tok/s · 3.5 tok/cycle
11:39:50 Started · request 210 · input 620,950 · cached 619,904 · reuse ended: KV matched 800 tokens past the last state · effort xhigh · thinking on
11:39:52 TTFT of request 210: 1788.98 ms: own prefill 1787.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.58071
11:39:54 Memory: growth available; resource wait cleared
11:39:55 Memory: growth paused; waiting=0; suspended=0
11:39:58 Done · request 210 · input 620,950 · cached 619,904 · deduplicated 800 · output 638 · tools 12·873d59e0 · TTFT 1.8s · 111.9 tok/s · 4.7 tok/cycle
11:39:58 Started · request 211 · input 621,626 · cached 620,928 · reuse ended: KV matched 640 tokens past the last state · effort xhigh · thinking on
11:39:59 TTFT of request 211: 1260.14 ms: own prefill 1258.61, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.52583
11:40:02 Done · request 211 · input 621,626 · cached 620,928 · deduplicated 640 · output 459 · tools 12·873d59e0 · TTFT 1.3s · 162.4 tok/s · 7.8 tok/cycle
11:40:02 Started · request 212 · input 622,123 · cached 621,600 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
11:40:03 TTFT of request 212: 1010.71 ms: own prefill 1009.13, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.57942
11:40:08 Memory: in-service claim of request 212 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:40:09 Memory: growth available; resource wait cleared
11:40:09 Done · request 212 · input 622,123 · cached 621,600 · deduplicated 448 · output 638 · tools 12·873d59e0 · TTFT 1.0s · 101.5 tok/s · 4.3 tok/cycle
11:40:09 Started · request 213 · input 622,799 · cached 622,112 · reuse ended: KV matched 640 tokens past the last state · effort xhigh · thinking on
11:40:11 TTFT of request 213: 1256.24 ms: own prefill 1254.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.53521
11:40:11 Memory: growth paused; waiting=0; suspended=0
11:40:19 Done · request 213 · input 622,799 · cached 622,112 · deduplicated 640 · output 837 · tools 12·873d59e0 · TTFT 1.3s · 102.3 tok/s · 4.3 tok/cycle
11:40:19 Started · request 214 · input 623,674 · cached 622,784 · reuse ended: KV matched 832 tokens past the last state · effort xhigh · thinking on
11:40:20 TTFT of request 214: 1560.42 ms: own prefill 1558.85, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.57325
11:40:29 Done · request 214 · input 623,674 · cached 622,784 · deduplicated 832 · output 700 · tools 12·873d59e0 · TTFT 1.6s · 86.2 tok/s · 3.5 tok/cycle
11:40:29 Started · request 215 · input 624,683 · cached 623,648 · reuse ended: KV matched 704 tokens past the last state · effort xhigh · thinking on
11:40:31 TTFT of request 215: 1814.93 ms: own prefill 1813.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.53108
11:41:12 Done · request 215 · input 624,683 · cached 623,648 · deduplicated 704 · output 3,633 · tools 12·873d59e0 · TTFT 1.8s · 88.1 tok/s · 3.5 tok/cycle
11:41:12 Started · request 216 · input 629,076 · cached 624,672 · reuse ended: KV matched 3,616 tokens past the last state · effort xhigh · thinking on
11:41:19 Memory: growth available; resource wait cleared
11:41:20 TTFT of request 216: 7373.89 ms: own prefill 7372.01, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.88371
11:41:20 Memory: growth paused; waiting=0; suspended=0
11:41:22 Memory: growth available; resource wait cleared
11:41:23 Done · request 216 · input 629,076 · cached 624,672 · deduplicated 3,616 · output 294 · tools 12·873d59e0 · TTFT 7.4s · 82.7 tok/s · 3.3 tok/cycle
11:41:23 Started · request 217 · input 629,530 · cached 629,056 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
11:41:24 TTFT of request 217: 899.422 ms: own prefill 897.803, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.61833
11:41:24 Memory: growth paused; waiting=0; suspended=0
11:41:25 Memory: growth available; resource wait cleared
11:41:26 Memory: growth paused; waiting=0; suspended=0
11:41:28 Memory: growth available; resource wait cleared
11:41:29 Memory: growth paused; waiting=0; suspended=0
11:41:31 Memory: growth available; resource wait cleared
11:41:31 Memory: growth paused; waiting=0; suspended=0
11:41:33 Memory: growth available; resource wait cleared
11:41:34 Memory: growth paused; waiting=0; suspended=0
11:41:36 Memory: growth available; resource wait cleared
11:41:37 Memory: growth paused; waiting=0; suspended=0
11:41:38 Memory: growth available; resource wait cleared
11:41:39 Memory: growth paused; waiting=0; suspended=0
11:41:40 Memory: in-service claim of request 217 needs 86.2 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:41:40 Memory: growth available; resource wait cleared
11:41:41 Memory: growth paused; waiting=0; suspended=0
11:41:44 Done · request 217 · input 629,530 · cached 629,056 · deduplicated 288 · output 1,613 · tools 12·873d59e0 · TTFT 0.9s · 80.6 tok/s · 3.2 tok/cycle
11:41:44 Memory: host claim needs 19.8 MiB: met, took cache 0.0 (19.8 MiB now, 0.0 later)
11:41:45 Started · request 218 · input 631,346 · cached 629,504 · reuse ended: prompt parts from the cache at 629,504 · effort xhigh · thinking on
11:41:48 TTFT of request 218: 3079.48 ms: own prefill 3077.86, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.61504
11:41:49 Memory: growth available; resource wait cleared
11:41:50 Memory: growth paused; waiting=0; suspended=0
11:41:55 Memory: growth available; resource wait cleared
11:41:56 Memory: growth paused; waiting=0; suspended=0
11:41:58 Memory: growth available; resource wait cleared
11:41:59 Memory: growth paused; waiting=0; suspended=0
11:42:03 Memory: growth available; resource wait cleared
11:42:03 Memory: growth paused; waiting=0; suspended=0
11:42:28 Done · request 218 · input 631,346 · cached 629,504 · output 3,412 · tools 12·873d59e0 · TTFT 3.1s · 84.5 tok/s · 3.3 tok/cycle
