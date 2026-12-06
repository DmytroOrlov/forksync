11:48:45 Table per_layer_token_embd.weight streams from its file: 27465 MiB stay on the SSD; row cache of 2097152 rows in 237 MiB, the most --ple-memory auto takes: the rows of every id a 128K-token prompt stages; 32 readers.
11:48:45 Routed experts load with their layers: memory holds their 24608 MiB (--expert-memory auto).
11:48:45 Memory runs 2 requests at once of the 4 lanes (--max-concurrent-requests): beside one request of the 262144-token context the plan's 4220 MiB for states and KV hold 2 lanes' states of 263 MiB, and further requests wait for a lane's memory; 3 at once take --max-memory 35849M or more, or --max-context 262129 or less.
11:48:45 Long requests keep their KV in memory, the SSD cache is off: 262144 tokens of context.
11:48:45 Decode step costs of 1 lane as an earlier start measured them: 1:8:33.358042 2:8:37.279458 3:8:43.140666 8:8:52.87125 9:16:68.57025 16:16:80.184125
11:48:45 Decode step costs of 2 lanes as an earlier start measured them: 3:8:48.229209 8:8:59.366209 9:8:72.611167 16:8:83.790959 16:16:84.73425 17:16:101.421209 24:16:114.318375 25:16:121.825417 26:16:123.672708 32:16:134.953625
11:48:45 Decode step costs of 3 lanes as an earlier start measured them: 3:8:53.858958 8:8:63.965 9:8:78.897 16:8:93.741583 17:8:103.083375 24:8:116.866208 24:16:120.187292 25:16:130.837375 26:16:127.980541 32:16:139.230667 33:16:167.696167 48:16:188.456792
11:48:45 Decode step costs of 4 lanes as an earlier start measured them: 4:8:60.067 8:8:67.533542 9:8:80.718667 16:8:97.992458 17:8:106.416375 24:8:119.872791 25:8:136.944458 26:8:136.746917 32:8:147.551125 32:16:143.292792 33:16:171.37475 48:16:186.477375 49:16:227.854625 64:16:245.055
11:48:45 Warming up · 0 of 15 steps
11:48:49 Warming up · 1 of 15 steps
11:48:49 Warming up · 2 of 15 steps
11:48:49 Warming up · 3 of 15 steps
11:48:50 Warming up · 4 of 15 steps
11:48:50 Warming up · 5 of 15 steps
11:48:50 Warming up · 6 of 15 steps
11:48:50 Warming up · 7 of 15 steps
11:48:50 Warming up · 8 of 15 steps
11:48:50 Warming up · 9 of 15 steps
11:48:50 Warming up · 10 of 15 steps
11:48:51 Warming up · 11 of 15 steps
11:48:51 Decode step costs as an earlier start measured them, checked: a step of 16 rows over 1 lane takes 79.71 80.82 82.68 ms, the table's 80.18 ms
11:48:51 Warming up · 12 of 15 steps
11:48:51 Warming up · 13 of 15 steps
11:48:52 Warming up · 14 of 15 steps
11:48:52 Warming up · 15 of 15 steps
11:48:52 Runtime precision on GPU family 9 with 20 cores: weights original, as their files store them (--weights), KV cache int8 (--kv-format), cached states int8 (--cached-states), activations auto, bf16 throughout for this model on this GPU (--activations).
11:48:52 Memory: growth paused; waiting=0; suspended=0
11:48:52 Ready · ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M · context 256K · text only · http://127.0.0.1:8002
11:48:52 Memory: optional claim of request 1 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
11:48:52 Started · request 1 · input 6,585 · cached 0 · reuse ended: nothing matched · effort none · thinking off
11:49:07 Memory: start claim of request 2 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
11:49:07 Memory: in-service claim of request 1 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
11:49:07 Memory: in-service claim of request 1: granted
11:49:08 TTFT of request 1: 15474.5 ms: own prefill 15472.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.26508
11:49:08 Memory: growth paused; waiting=1; suspended=0
11:49:08 Started · request 2 · input 13,756 · cached 0 · reuse ended: nothing matched · effort xhigh · thinking on
11:49:08 Memory: in-service claim of request 2: granted
11:49:08 Done · request 1 · input 6,585 · cached 0 · output 8 · TTFT 15.5s · 31.1 tok/s · 2.0 tok/cycle
11:49:13 Memory: growth paused; waiting=0; suspended=0
11:49:13 Memory: optional claim of request 2 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
11:49:27 Memory: in-service claim of request 2 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:49:37 Memory: in-service claim of request 2 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
11:49:37 Memory: in-service claim of request 2: granted
11:49:41 TTFT of request 2: 48278 ms: own prefill 32639.6, claim wait 1424.84, decode 0, other prefill 14211.5, unit wait 0, rest 2.06292
11:49:43 Done · request 2 · input 13,756 · cached 0 · output 199 · tools 12·873d59e0 · TTFT 48.3s · 72.1 tok/s · 4.7 tok/cycle
11:49:44 Started · request 3 · input 15,730 · cached 13,728 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
11:49:49 TTFT of request 3: 5280.8 ms: own prefill 5280.46, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.342125
11:49:54 Done · request 3 · input 15,730 · cached 13,728 · deduplicated 224 · output 382 · tools 12·873d59e0 · TTFT 5.3s · 78.7 tok/s · 5.4 tok/cycle
11:49:54 Started · request 4 · input 17,224 · cached 15,712 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
11:49:54 Memory: in-service claim of request 4 needs 103.5 MiB, 38 pages: met past the host (0.0 MiB now, 0.0 later)
11:49:58 TTFT of request 4: 3930.84 ms: own prefill 3930.48, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.360167
11:50:01 Memory: growth available; resource wait cleared
11:50:01 Memory: growth paused; waiting=0; suspended=0
11:50:02 Done · request 4 · input 17,224 · cached 15,712 · deduplicated 384 · output 314 · tools 12·873d59e0 · TTFT 3.9s · 76.4 tok/s · 5.0 tok/cycle
11:50:02 Started · request 5 · input 18,201 · cached 17,216 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
11:50:05 TTFT of request 5: 2646.61 ms: own prefill 2646.36, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.246667
11:50:11 Done · request 5 · input 18,201 · cached 17,216 · deduplicated 320 · output 339 · tools 12·873d59e0 · TTFT 2.6s · 56.2 tok/s · 3.7 tok/cycle
11:50:11 Started · request 6 · input 45,884 · cached 18,176 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
11:50:28 Memory: in-service claim of request 6 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:50:38 Memory: growth available; resource wait cleared
11:50:43 Memory: growth paused; waiting=0; suspended=0
11:50:48 Memory: growth available; resource wait cleared
11:50:48 Memory: in-service claim of request 6 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:50:53 Memory: growth paused; waiting=0; suspended=0
11:51:09 Memory: in-service claim of request 6 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:51:21 TTFT of request 6: 70339.3 ms: own prefill 70322.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 16.5676
11:51:24 Done · request 6 · input 45,884 · cached 18,176 · deduplicated 352 · output 205 · tools 12·873d59e0 · TTFT 70.3s · 67.3 tok/s · 4.2 tok/cycle
11:51:24 Started · request 7 · input 51,161 · cached 45,856 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
11:51:30 Memory: growth available; resource wait cleared
11:51:38 TTFT of request 7: 13653.5 ms: own prefill 13652.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.655541
11:51:39 Memory: growth paused; waiting=0; suspended=0
11:51:40 Memory: growth available; resource wait cleared
11:51:40 Memory: growth paused; waiting=0; suspended=0
11:51:41 Done · request 7 · input 51,161 · cached 45,856 · deduplicated 224 · output 206 · tools 12·873d59e0 · TTFT 13.7s · 82.3 tok/s · 5.3 tok/cycle
11:51:41 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
11:51:41 Started · request 8 · input 54,936 · cached 51,136 · reuse ended: prompt parts from the cache at 51,136 · effort xhigh · thinking on
11:51:51 TTFT of request 8: 9813.82 ms: own prefill 9813.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.521917
11:51:51 Memory: growth available; resource wait cleared
11:51:51 Memory: growth paused; waiting=0; suspended=0
11:51:53 Memory: growth available; resource wait cleared
11:51:53 Memory: growth paused; waiting=0; suspended=0
11:51:54 Memory: growth available; resource wait cleared
11:51:57 Memory: growth paused; waiting=0; suspended=0
11:51:58 Memory: growth available; resource wait cleared
11:51:59 Memory: growth paused; waiting=0; suspended=0
11:52:00 Memory: growth available; resource wait cleared
11:52:01 Done · request 8 · input 54,936 · cached 51,136 · output 590 · tools 12·873d59e0 · TTFT 9.8s · 58.5 tok/s · 3.5 tok/cycle
11:52:01 Started · request 9 · input 55,823 · cached 54,912 · reuse ended: KV matched 608 tokens past the last state · effort xhigh · thinking on
11:52:03 TTFT of request 9: 2467.45 ms: own prefill 2467.11, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.340959
11:52:04 Memory: growth paused; waiting=0; suspended=0
11:52:05 Memory: growth available; resource wait cleared
11:52:05 Memory: growth paused; waiting=0; suspended=0
11:52:09 Memory: growth available; resource wait cleared
11:52:09 Memory: growth paused; waiting=0; suspended=0
11:52:13 Done · request 9 · input 55,823 · cached 54,912 · deduplicated 608 · output 520 · tools 12·873d59e0 · TTFT 2.5s · 55.3 tok/s · 3.4 tok/cycle
11:52:13 Started · request 10 · input 73,081 · cached 55,808 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
11:52:13 Memory: in-service claim of request 10 needs 103.5 MiB, 32 pages: met past the host (0.0 MiB now, 0.0 later)
11:52:37 Memory: in-service claim of request 10 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:52:48 Memory: growth available; resource wait cleared
11:52:53 Memory: growth paused; waiting=0; suspended=0
11:52:57 TTFT of request 10: 44326.2 ms: own prefill 44311.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 14.2967
11:52:58 Done · request 10 · input 73,081 · cached 55,808 · deduplicated 512 · output 75 · tools 12·873d59e0 · TTFT 44.3s · 89.5 tok/s · 6.2 tok/cycle
11:52:58 Started · request 11 · input 89,250 · cached 73,056 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:52:58 Memory: in-service claim of request 11 needs 103.5 MiB, 46 pages: met past the host (0.0 MiB now, 0.0 later)
11:53:21 Memory: in-service claim of request 11 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:53:41 TTFT of request 11: 43005.5 ms: own prefill 42995.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 9.76279
11:53:42 Done · request 11 · input 89,250 · cached 73,056 · deduplicated 96 · output 73 · tools 12·873d59e0 · TTFT 43.0s · 73.9 tok/s · 5.1 tok/cycle
11:53:42 Started · request 12 · input 105,510 · cached 89,216 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:53:42 Memory: in-service claim of request 12 needs 103.5 MiB, 39 pages: met past the host (0.0 MiB now, 0.0 later)
11:54:07 Memory: in-service claim of request 12 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:54:26 TTFT of request 12: 44181.6 ms: own prefill 44171.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 10.2841
11:54:27 Done · request 12 · input 105,510 · cached 89,216 · deduplicated 96 · output 85 · tools 12·873d59e0 · TTFT 44.2s · 87.9 tok/s · 6.0 tok/cycle
11:54:28 Started · request 13 · input 114,505 · cached 105,504 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
11:54:28 Memory: in-service claim of request 13 needs 103.5 MiB, 35 pages: met past the host (0.0 MiB now, 0.0 later)
11:54:52 TTFT of request 13: 24746.8 ms: own prefill 24742.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 4.33233
11:54:53 Done · request 13 · input 114,505 · cached 105,504 · deduplicated 64 · output 61 · tools 12·873d59e0 · TTFT 24.7s · 84.1 tok/s · 5.5 tok/cycle
11:54:53 Started · request 14 · input 132,721 · cached 114,496 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
11:54:53 Memory: in-service claim of request 14 needs 103.5 MiB, 60 pages: met past the host (0.0 MiB now, 0.0 later)
11:55:15 Memory: in-service claim of request 14 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:55:37 Memory: in-service claim of request 14 needs 103.5 MiB, 51 pages: met past the host (0.0 MiB now, 0.0 later)
11:55:41 TTFT of request 14: 47915 ms: own prefill 47905.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 9.68804
11:55:42 Done · request 14 · input 132,721 · cached 114,496 · deduplicated 64 · output 84 · tools 12·873d59e0 · TTFT 47.9s · 71.4 tok/s · 4.9 tok/cycle
11:55:42 Started · request 15 · input 139,276 · cached 132,704 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:56:00 Memory: in-service claim of request 15 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:56:00 TTFT of request 15: 17612.1 ms: own prefill 17609.5, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.58283
11:56:03 Done · request 15 · input 139,276 · cached 132,704 · deduplicated 96 · output 219 · tools 12·873d59e0 · TTFT 17.6s · 66.8 tok/s · 4.3 tok/cycle
11:56:03 Started · request 16 · input 141,163 · cached 139,264 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
11:56:08 TTFT of request 16: 5104.87 ms: own prefill 5104.41, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.465875
11:56:10 Done · request 16 · input 141,163 · cached 139,264 · deduplicated 224 · output 105 · tools 12·873d59e0 · TTFT 5.1s · 65.4 tok/s · 4.2 tok/cycle
11:56:10 Started · request 17 · input 145,809 · cached 141,152 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:56:23 TTFT of request 17: 12684.3 ms: own prefill 12681.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.16471
11:56:23 Done · request 17 · input 145,809 · cached 141,152 · deduplicated 96 · output 52 · tools 12·873d59e0 · TTFT 12.7s · 75.7 tok/s · 5.1 tok/cycle
11:56:24 Started · request 18 · input 148,144 · cached 145,792 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
11:56:24 Memory: in-service claim of request 18 needs 103.5 MiB, 14 pages: met past the host (0.0 MiB now, 0.0 later)
11:56:30 TTFT of request 18: 6554.06 ms: own prefill 6553.12, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.931124
11:56:32 Done · request 18 · input 148,144 · cached 145,792 · deduplicated 64 · output 162 · tools 12·873d59e0 · TTFT 6.6s · 96.3 tok/s · 6.7 tok/cycle
11:56:32 Started · request 19 · input 149,463 · cached 148,128 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
11:56:36 TTFT of request 19: 3651.08 ms: own prefill 3650.65, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.421666
11:56:37 Done · request 19 · input 149,463 · cached 148,128 · deduplicated 160 · output 100 · tools 12·873d59e0 · TTFT 3.7s · 66.2 tok/s · 4.7 tok/cycle
11:56:37 Started · request 20 · input 154,294 · cached 149,440 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:56:50 TTFT of request 20: 13102.3 ms: own prefill 13099, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.28738
11:56:52 Done · request 20 · input 154,294 · cached 149,440 · deduplicated 96 · output 113 · tools 12·873d59e0 · TTFT 13.1s · 71.0 tok/s · 4.6 tok/cycle
11:56:52 Started · request 21 · input 158,893 · cached 154,272 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
11:56:52 Memory: in-service claim of request 21 needs 103.5 MiB, 25 pages: met past the host (0.0 MiB now, 0.0 later)
11:57:04 TTFT of request 21: 12454.5 ms: own prefill 12453.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.2995
11:57:06 Done · request 21 · input 158,893 · cached 154,272 · deduplicated 128 · output 94 · tools 12·873d59e0 · TTFT 12.5s · 76.8 tok/s · 5.2 tok/cycle
11:57:06 Started · request 22 · input 161,135 · cached 158,880 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
11:57:12 TTFT of request 22: 6340.66 ms: own prefill 6339.83, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.828709
11:57:14 Done · request 22 · input 161,135 · cached 158,880 · deduplicated 96 · output 115 · tools 12·873d59e0 · TTFT 6.3s · 56.8 tok/s · 3.9 tok/cycle
11:57:14 Started · request 23 · input 161,720 · cached 161,120 · reuse ended: prompt parts from the cache at 161,120 · effort xhigh · thinking on
11:57:16 TTFT of request 23: 1787.95 ms: own prefill 1787.51, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.436667
11:57:16 Memory: start claim of request 24 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
11:57:16 Memory: growth paused; waiting=1; suspended=0
11:57:55 Memory: in-service claim of request 23 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
11:58:00 Done · request 23 · input 161,720 · cached 161,120 · output 2,316 · tools 12·873d59e0 · TTFT 1.8s · 52.3 tok/s · 3.2 tok/cycle
11:58:00 Memory: in-service claim of request 24: granted
11:58:00 Started · request 24 · input 167,974 · cached 0 · reuse ended: KV matched 161,120 tokens past the last state · effort xhigh · thinking on
11:58:05 Memory: growth paused; waiting=0; suspended=0
11:58:09 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
11:58:14 Memory: host claim needs 404.8 MiB: met, took cache 414.0 (414.0 MiB now, 0.0 later)
11:58:27 Memory: host claim needs 264.3 MiB: met, took cache 310.5 (310.5 MiB now, 0.0 later)
11:59:19 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
11:59:39 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:00:00 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:00:20 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:00:41 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:01:02 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:01:23 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:01:44 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:02:05 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:02:27 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:02:49 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:03:10 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:03:31 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:03:53 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:04:14 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:04:35 Memory: in-service claim of request 24 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:04:54 Memory: optional claim of request 24 needs 103.5 MiB, 43 pages: met past the host (0.0 MiB now, 0.0 later)
12:05:06 TTFT of request 24: 471962 ms: own prefill 425502, claim wait 44282.7, decode 1.48471, other prefill 1708.33, unit wait 0, rest 467.647
12:05:08 Done · request 24 · input 167,974 · cached 0 · deduplicated 24,576 · output 99 · tools 12·873d59e0 · TTFT 472.0s · 68.4 tok/s · 4.5 tok/cycle
12:05:08 Started · request 25 · input 171,677 · cached 167,968 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:05:17 TTFT of request 25: 9805.38 ms: own prefill 9803.58, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.79546
12:05:20 Done · request 25 · input 171,677 · cached 167,968 · deduplicated 96 · output 171 · tools 12·873d59e0 · TTFT 9.8s · 59.1 tok/s · 3.8 tok/cycle
12:05:20 Started · request 26 · input 174,398 · cached 171,648 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:05:20 Memory: in-service claim of request 26 needs 103.5 MiB, 58 pages: met past the host (0.0 MiB now, 0.0 later)
12:05:28 TTFT of request 26: 7690.7 ms: own prefill 7689.61, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.09317
12:05:30 Done · request 26 · input 174,398 · cached 171,648 · deduplicated 192 · output 111 · tools 12·873d59e0 · TTFT 7.7s · 57.9 tok/s · 3.8 tok/cycle
12:05:30 Started · request 27 · input 179,135 · cached 174,368 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:05:43 TTFT of request 27: 12981.1 ms: own prefill 12979.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.48987
12:05:45 Done · request 27 · input 179,135 · cached 174,368 · deduplicated 128 · output 91 · tools 12·873d59e0 · TTFT 13.0s · 60.1 tok/s · 3.8 tok/cycle
12:05:45 Started · request 28 · input 181,096 · cached 179,104 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:05:45 Memory: in-service claim of request 28 needs 103.5 MiB, 30 pages: met past the host (0.0 MiB now, 0.0 later)
12:05:50 TTFT of request 28: 5522.95 ms: own prefill 5522.39, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.559583
12:05:51 Done · request 28 · input 181,096 · cached 179,104 · deduplicated 96 · output 55 · tools 12·873d59e0 · TTFT 5.5s · 68.4 tok/s · 4.5 tok/cycle
12:05:51 Started · request 29 · input 184,468 · cached 181,088 · reuse ended: KV matched 32 tokens past the last state · effort xhigh · thinking on
12:06:00 TTFT of request 29: 9188.14 ms: own prefill 9187.23, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.912084
12:06:03 Done · request 29 · input 184,468 · cached 181,088 · deduplicated 32 · output 180 · tools 12·873d59e0 · TTFT 9.2s · 72.9 tok/s · 4.6 tok/cycle
12:06:03 Started · request 30 · input 185,351 · cached 184,448 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:06:05 TTFT of request 30: 2638.41 ms: own prefill 2637.89, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.519
12:06:06 Done · request 30 · input 185,351 · cached 184,448 · deduplicated 192 · output 60 · tools 12·873d59e0 · TTFT 2.6s · 61.3 tok/s · 3.7 tok/cycle
12:06:07 Started · request 31 · input 193,715 · cached 185,344 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
12:06:12 Memory: optional claim of request 31 needs 103.5 MiB, 32 pages: met past the host (0.0 MiB now, 0.0 later)
12:06:29 TTFT of request 31: 22750.3 ms: own prefill 22746, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 4.26758
12:06:32 Done · request 31 · input 193,715 · cached 185,344 · deduplicated 64 · output 137 · tools 12·873d59e0 · TTFT 22.8s · 53.0 tok/s · 3.3 tok/cycle
12:06:32 Started · request 32 · input 201,553 · cached 193,696 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:06:37 Memory: optional claim of request 32 needs 103.5 MiB, 37 pages: met past the host (0.0 MiB now, 0.0 later)
12:06:53 TTFT of request 32: 21518.3 ms: own prefill 21513.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 4.87921
12:06:56 Done · request 32 · input 201,553 · cached 193,696 · deduplicated 128 · output 141 · tools 12·873d59e0 · TTFT 21.5s · 51.9 tok/s · 3.2 tok/cycle
12:06:56 Started · request 33 · input 210,146 · cached 201,536 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:07:02 Memory: optional claim of request 33 needs 103.5 MiB, 26 pages: met past the host (0.0 MiB now, 0.0 later)
12:07:20 TTFT of request 33: 23878.7 ms: own prefill 23873.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 5.30583
12:07:29 Done · request 33 · input 210,146 · cached 201,536 · deduplicated 128 · output 447 · tools 12·873d59e0 · TTFT 23.9s · 51.3 tok/s · 3.1 tok/cycle
12:07:29 Started · request 34 · input 212,866 · cached 210,112 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
12:07:37 TTFT of request 34: 7767.35 ms: own prefill 7765.97, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.3735
12:07:39 Memory: in-service claim of request 34 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:07:41 Done · request 34 · input 212,866 · cached 210,112 · deduplicated 480 · output 242 · tools 12·873d59e0 · TTFT 7.8s · 61.4 tok/s · 3.9 tok/cycle
12:07:41 Started · request 35 · input 214,039 · cached 212,832 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:07:44 TTFT of request 35: 3491.66 ms: own prefill 3491.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.562792
12:07:48 Done · request 35 · input 214,039 · cached 212,832 · deduplicated 256 · output 224 · tools 12·873d59e0 · TTFT 3.5s · 56.7 tok/s · 3.5 tok/cycle
12:09:48 Started · request 36 · input 214,550 · cached 214,016 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
12:09:50 TTFT of request 36: 1680.58 ms: own prefill 1679.82, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.758916
12:09:52 Done · request 36 · input 214,550 · cached 214,016 · deduplicated 224 · output 152 · tools 12·873d59e0 · TTFT 1.7s · 66.7 tok/s · 4.4 tok/cycle
12:09:52 Started · request 37 · input 218,290 · cached 214,528 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:10:03 TTFT of request 37: 10370.3 ms: own prefill 10369.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.09958
12:11:04 Memory: in-service claim of request 37 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:12:27 Done · request 37 · input 218,290 · cached 214,528 · deduplicated 160 · output 6,647 · tools 12·873d59e0 · TTFT 10.4s · 46.0 tok/s · 2.8 tok/cycle
12:12:27 Started · request 38 · input 17,692 · cached 0 · reuse ended: KV matched 7,616 tokens past the last state · effort xhigh · thinking on
12:12:37 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
12:12:42 Memory: host claim needs 639.6 MiB: met, took cache 724.5 (724.5 MiB now, 0.0 later)
12:13:06 Memory: host claim needs 48.1 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
12:13:09 TTFT of request 38: 42104.3 ms: own prefill 41474.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 629.733
12:13:10 Memory: host claim needs 56.6 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
12:13:11 Memory: host claim needs 182.4 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
12:13:13 Done · request 38 · input 17,692 · cached 0 · deduplicated 7,616 · output 172 · tools 12·873d59e0 · TTFT 42.1s · 51.7 tok/s · 3.0 tok/cycle
12:13:13 Started · request 39 · input 23,143 · cached 17,664 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:13:18 Memory: growth available; resource wait cleared
12:13:26 TTFT of request 39: 13473.1 ms: own prefill 13472.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.40371
12:13:27 Memory: host claim needs 176.8 MiB: met, took cache 207.0 (240.9 MiB now, 0.0 later)
12:13:27 Memory: growth paused; waiting=0; suspended=0
12:13:28 Done · request 39 · input 23,143 · cached 17,664 · deduplicated 192 · output 90 · tools 12·873d59e0 · TTFT 13.5s · 69.9 tok/s · 4.5 tok/cycle
12:13:28 Started · request 40 · input 28,927 · cached 23,136 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:13:33 Memory: growth available; resource wait cleared
12:13:42 TTFT of request 40: 14303 ms: own prefill 14302.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.395793
12:13:44 Done · request 40 · input 28,927 · cached 23,136 · deduplicated 96 · output 122 · tools 12·873d59e0 · TTFT 14.3s · 57.5 tok/s · 3.4 tok/cycle
12:13:44 Started · request 41 · input 29,139 · cached 28,896 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:13:45 TTFT of request 41: 821.624 ms: own prefill 820.951, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.6725
12:13:45 Memory: host claim needs 25.2 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:13:45 Memory: growth paused; waiting=0; suspended=0
12:13:45 Memory: growth available; resource wait cleared
12:13:46 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:13:46 Memory: growth paused; waiting=0; suspended=0
12:13:46 Done · request 41 · input 29,139 · cached 28,896 · deduplicated 128 · output 102 · tools 12·873d59e0 · TTFT 0.8s · 65.9 tok/s · 4.2 tok/cycle
12:13:47 Started · request 42 · input 30,990 · cached 29,120 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:13:51 TTFT of request 42: 4728.72 ms: own prefill 4728.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.230125
12:13:51 Memory: growth available; resource wait cleared
12:13:52 Memory: growth paused; waiting=0; suspended=0
12:13:53 Memory: growth available; resource wait cleared
12:14:00 Done · request 42 · input 30,990 · cached 29,120 · deduplicated 96 · output 404 · tools 12·873d59e0 · TTFT 4.7s · 45.4 tok/s · 2.6 tok/cycle
12:14:00 Started · request 43 · input 33,711 · cached 30,976 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
12:14:07 TTFT of request 43: 7022.25 ms: own prefill 7021.94, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.314291
12:14:08 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:14:08 Memory: growth paused; waiting=0; suspended=0
12:14:09 Memory: growth available; resource wait cleared
12:14:10 Memory: growth paused; waiting=0; suspended=0
12:14:11 Memory: growth available; resource wait cleared
12:14:12 Memory: growth paused; waiting=0; suspended=0
12:14:13 Memory: growth available; resource wait cleared
12:14:13 Done · request 43 · input 33,711 · cached 30,976 · deduplicated 416 · output 383 · tools 12·873d59e0 · TTFT 7.0s · 61.9 tok/s · 3.7 tok/cycle
12:14:13 Started · request 44 · input 37,779 · cached 33,696 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
12:14:24 TTFT of request 44: 10220.5 ms: own prefill 10220.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.296583
12:14:25 Done · request 44 · input 37,779 · cached 33,696 · deduplicated 384 · output 129 · tools 12·873d59e0 · TTFT 10.2s · 76.3 tok/s · 4.9 tok/cycle
12:14:25 Started · request 45 · input 40,815 · cached 37,760 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:14:33 TTFT of request 45: 7743.28 ms: own prefill 7742.97, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.307209
12:14:34 Memory: host claim needs 132.5 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
12:14:34 Memory: growth paused; waiting=0; suspended=0
12:14:35 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:14:36 Done · request 45 · input 40,815 · cached 37,760 · deduplicated 128 · output 173 · tools 12·873d59e0 · TTFT 7.7s · 69.4 tok/s · 4.3 tok/cycle
12:14:36 Started · request 46 · input 44,736 · cached 40,800 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:14:41 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:14:46 TTFT of request 46: 9911.07 ms: own prefill 9910.57, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.498373
12:14:46 Memory: growth available; resource wait cleared
12:14:47 Memory: growth paused; waiting=0; suspended=0
12:14:48 Memory: growth available; resource wait cleared
12:14:50 Done · request 46 · input 44,736 · cached 40,800 · deduplicated 160 · output 267 · tools 12·873d59e0 · TTFT 9.9s · 60.8 tok/s · 3.8 tok/cycle
12:14:50 Started · request 47 · input 49,579 · cached 44,704 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
12:15:03 TTFT of request 47: 12550.6 ms: own prefill 12550.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.466625
12:15:04 Memory: growth paused; waiting=0; suspended=0
12:15:04 Done · request 47 · input 49,579 · cached 44,704 · deduplicated 288 · output 125 · tools 12·873d59e0 · TTFT 12.6s · 79.1 tok/s · 5.2 tok/cycle
12:15:04 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:15:04 Started · request 48 · input 52,610 · cached 49,568 · reuse ended: prompt parts from the cache at 49,568 · effort xhigh · thinking on
12:15:10 Memory: growth available; resource wait cleared
12:15:12 TTFT of request 48: 7874.71 ms: own prefill 7874.26, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.45225
12:15:22 Memory: growth paused; waiting=0; suspended=0
12:15:24 Memory: growth available; resource wait cleared
12:15:24 Done · request 48 · input 52,610 · cached 49,568 · output 687 · tools 12·873d59e0 · TTFT 7.9s · 56.8 tok/s · 3.4 tok/cycle
12:15:24 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:15:24 Memory: growth paused; waiting=0; suspended=0
12:15:24 Started · request 49 · input 56,332 · cached 52,576 · reuse ended: prompt parts from the cache at 52,576 · effort xhigh · thinking on
12:15:29 Memory: growth available; resource wait cleared
12:15:34 TTFT of request 49: 9368.33 ms: own prefill 9367.87, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.456541
12:16:02 Done · request 49 · input 56,332 · cached 52,576 · output 1,351 · tools 12·873d59e0 · TTFT 9.4s · 47.1 tok/s · 2.7 tok/cycle
12:16:02 Started · request 50 · input 61,192 · cached 56,320 · reuse ended: KV matched 832 tokens past the last state · effort xhigh · thinking on
12:16:14 TTFT of request 50: 11690.1 ms: own prefill 11689.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.457207
12:16:18 Done · request 50 · input 61,192 · cached 56,320 · deduplicated 832 · output 253 · tools 12·873d59e0 · TTFT 11.7s · 61.1 tok/s · 3.7 tok/cycle
12:16:18 Started · request 51 · input 61,612 · cached 61,184 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:16:20 TTFT of request 51: 1281.51 ms: own prefill 1281.21, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.292458
12:16:22 Done · request 51 · input 61,612 · cached 61,184 · deduplicated 256 · output 168 · tools 12·873d59e0 · TTFT 1.3s · 71.0 tok/s · 4.1 tok/cycle
12:16:22 Started · request 52 · input 62,921 · cached 61,600 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:16:25 TTFT of request 52: 3340.99 ms: own prefill 3340.71, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.282875
12:16:46 Done · request 52 · input 62,921 · cached 61,600 · deduplicated 160 · output 1,000 · tools 12·873d59e0 · TTFT 3.3s · 48.9 tok/s · 2.8 tok/cycle
12:16:46 Started · request 53 · input 63,970 · cached 62,912 · reuse ended: KV matched 992 tokens past the last state · effort xhigh · thinking on
12:16:49 TTFT of request 53: 2740.06 ms: own prefill 2739.78, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.278251
12:16:49 Done · request 53 · input 63,970 · cached 62,912 · deduplicated 992 · output 72 · tools 12·873d59e0 · TTFT 2.7s · 88.7 tok/s · 5.8 tok/cycle
12:16:50 Started · request 54 · input 65,585 · cached 63,936 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:16:54 TTFT of request 54: 4157.68 ms: own prefill 4157.35, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.32925
12:17:00 Done · request 54 · input 65,585 · cached 63,936 · deduplicated 96 · output 364 · tools 12·873d59e0 · TTFT 4.2s · 61.5 tok/s · 3.7 tok/cycle
12:17:00 Started · request 55 · input 68,858 · cached 65,568 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
12:17:08 TTFT of request 55: 8128.31 ms: own prefill 8127.91, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.409459
12:17:11 Done · request 55 · input 68,858 · cached 65,568 · deduplicated 352 · output 186 · tools 12·873d59e0 · TTFT 8.1s · 62.5 tok/s · 3.8 tok/cycle
12:17:11 Started · request 56 · input 71,259 · cached 68,832 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:17:17 TTFT of request 56: 6220.09 ms: own prefill 6219.71, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.378957
12:17:17 Memory: host claim needs 92.5 MiB: met, took cache 0.0 (101.8 MiB now, 0.0 later)
12:17:17 Memory: growth paused; waiting=0; suspended=0
12:17:18 Memory: growth available; resource wait cleared
12:17:22 Done · request 56 · input 71,259 · cached 68,832 · deduplicated 192 · output 260 · tools 12·873d59e0 · TTFT 6.2s · 54.1 tok/s · 3.3 tok/cycle
12:17:22 Started · request 57 · input 74,724 · cached 71,232 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:17:31 TTFT of request 57: 8842.6 ms: own prefill 8842.18, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.420959
12:17:31 Memory: host claim needs 44.6 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
12:17:31 Memory: growth paused; waiting=0; suspended=0
12:17:32 Memory: growth available; resource wait cleared
12:17:33 Done · request 57 · input 74,724 · cached 71,232 · deduplicated 256 · output 110 · tools 12·873d59e0 · TTFT 8.8s · 50.2 tok/s · 3.0 tok/cycle
12:17:33 Started · request 58 · input 76,704 · cached 74,688 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:17:38 TTFT of request 58: 5057.7 ms: own prefill 5057.34, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.355542
12:17:43 Done · request 58 · input 76,704 · cached 74,688 · deduplicated 128 · output 227 · tools 12·873d59e0 · TTFT 5.1s · 48.5 tok/s · 2.7 tok/cycle
12:17:43 Started · request 59 · input 80,248 · cached 76,672 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:17:51 TTFT of request 59: 8766.1 ms: own prefill 8765.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.415375
12:17:52 Memory: host claim needs 24.5 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:17:52 Memory: growth paused; waiting=0; suspended=0
12:17:53 Memory: host claim needs 58.2 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
12:17:54 Memory: growth available; resource wait cleared
12:18:20 Done · request 59 · input 80,248 · cached 76,672 · deduplicated 256 · output 1,309 · tools 12·873d59e0 · TTFT 8.8s · 45.9 tok/s · 2.6 tok/cycle
12:18:20 Started · request 60 · input 82,568 · cached 80,224 · reuse ended: KV matched 1,312 tokens past the last state · effort xhigh · thinking on
12:18:26 TTFT of request 60: 5905.26 ms: own prefill 5904.74, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.521166
12:18:26 Memory: host claim needs 67.9 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
12:18:26 Memory: growth paused; waiting=0; suspended=0
12:18:28 Memory: growth available; resource wait cleared
12:18:28 Memory: growth paused; waiting=0; suspended=0
12:18:29 Memory: growth available; resource wait cleared
12:18:30 Done · request 60 · input 82,568 · cached 80,224 · deduplicated 1,312 · output 273 · tools 12·873d59e0 · TTFT 5.9s · 68.0 tok/s · 3.9 tok/cycle
12:18:30 Started · request 61 · input 83,208 · cached 82,560 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:18:32 TTFT of request 61: 1830.59 ms: own prefill 1830.16, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.433708
12:18:32 Memory: growth paused; waiting=0; suspended=0
12:18:34 Memory: growth available; resource wait cleared
12:18:35 Memory: growth paused; waiting=0; suspended=0
12:18:36 Memory: growth available; resource wait cleared
12:18:39 Done · request 61 · input 83,208 · cached 82,560 · deduplicated 256 · output 454 · tools 12·873d59e0 · TTFT 1.8s · 64.1 tok/s · 3.7 tok/cycle
12:18:39 Started · request 62 · input 83,863 · cached 83,200 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
12:18:41 TTFT of request 62: 1851.62 ms: own prefill 1851.15, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.471542
12:18:44 Done · request 62 · input 83,863 · cached 83,200 · deduplicated 448 · output 182 · tools 12·873d59e0 · TTFT 1.9s · 71.3 tok/s · 4.3 tok/cycle
12:18:44 Started · request 63 · input 84,515 · cached 83,840 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:18:46 TTFT of request 63: 1893.63 ms: own prefill 1893.21, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.421458
12:18:46 Memory: host claim needs 38.9 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
12:18:46 Memory: growth paused; waiting=0; suspended=0
12:18:47 Memory: growth available; resource wait cleared
12:18:50 Done · request 63 · input 84,515 · cached 83,840 · deduplicated 192 · output 243 · tools 12·873d59e0 · TTFT 1.9s · 63.2 tok/s · 3.7 tok/cycle
12:18:50 Started · request 64 · input 84,888 · cached 84,480 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:18:51 TTFT of request 64: 1240.5 ms: own prefill 1240.02, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.480208
12:18:51 Memory: host claim needs 13.6 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:18:51 Memory: growth paused; waiting=0; suspended=0
12:18:52 Memory: growth available; resource wait cleared
12:18:58 Done · request 64 · input 84,888 · cached 84,480 · deduplicated 256 · output 349 · tools 12·873d59e0 · TTFT 1.2s · 52.6 tok/s · 3.0 tok/cycle
12:18:58 Started · request 65 · input 85,878 · cached 84,864 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
12:19:00 TTFT of request 65: 2620.26 ms: own prefill 2619.94, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.322
12:19:01 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:19:01 Memory: growth paused; waiting=0; suspended=0
12:19:03 Memory: growth available; resource wait cleared
12:19:20 Done · request 65 · input 85,878 · cached 84,864 · deduplicated 352 · output 1,107 · tools 12·873d59e0 · TTFT 2.6s · 57.2 tok/s · 3.3 tok/cycle
12:19:20 Started · request 66 · input 87,566 · cached 85,856 · reuse ended: KV matched 1,120 tokens past the last state · effort xhigh · thinking on
12:19:24 TTFT of request 66: 4271.61 ms: own prefill 4271.06, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.542375
12:19:24 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:19:24 Memory: growth paused; waiting=0; suspended=0
12:19:26 Memory: growth available; resource wait cleared
12:19:34 Done · request 66 · input 87,566 · cached 85,856 · deduplicated 1,120 · output 615 · tools 12·873d59e0 · TTFT 4.3s · 61.7 tok/s · 3.6 tok/cycle
12:19:34 Started · request 67 · input 88,223 · cached 87,552 · reuse ended: KV matched 608 tokens past the last state · effort xhigh · thinking on
12:19:36 TTFT of request 67: 1830.34 ms: own prefill 1830.02, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.319416
12:19:39 Done · request 67 · input 88,223 · cached 87,552 · deduplicated 608 · output 280 · tools 12·873d59e0 · TTFT 1.8s · 88.1 tok/s · 5.2 tok/cycle
12:19:39 Started · request 68 · input 89,371 · cached 88,192 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
12:19:42 TTFT of request 68: 3064.76 ms: own prefill 3064.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.455708
12:20:00 Memory: host claim needs 67.9 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
12:20:00 Memory: growth paused; waiting=0; suspended=0
12:20:03 Memory: growth available; resource wait cleared
12:20:03 Done · request 68 · input 89,371 · cached 88,192 · deduplicated 288 · output 1,143 · tools 12·873d59e0 · TTFT 3.1s · 54.1 tok/s · 3.2 tok/cycle
12:20:03 Started · request 69 · input 91,073 · cached 89,344 · reuse ended: KV matched 1,152 tokens past the last state · effort xhigh · thinking on
12:20:08 TTFT of request 69: 4323.76 ms: own prefill 4323.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.333374
12:20:14 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:20:14 Memory: growth paused; waiting=0; suspended=0
12:20:16 Done · request 69 · input 91,073 · cached 89,344 · deduplicated 1,152 · output 462 · tools 12·873d59e0 · TTFT 4.3s · 54.6 tok/s · 3.2 tok/cycle
12:20:16 Memory: growth available; resource wait cleared
12:20:16 Started · request 70 · input 94,609 · cached 91,040 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
12:20:25 TTFT of request 70: 8871.59 ms: own prefill 8871.14, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.44875
12:20:25 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:20:25 Memory: growth paused; waiting=0; suspended=0
12:20:27 Memory: growth available; resource wait cleared
12:20:27 Memory: growth paused; waiting=0; suspended=0
12:20:27 Done · request 70 · input 94,609 · cached 91,040 · deduplicated 480 · output 156 · tools 12·873d59e0 · TTFT 8.9s · 70.9 tok/s · 4.2 tok/cycle
12:20:27 Started · request 71 · input 96,933 · cached 94,592 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:20:32 Memory: growth available; resource wait cleared
12:20:33 TTFT of request 71: 6038.52 ms: own prefill 6038.08, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.432458
12:20:33 Memory: host claim needs 10.7 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:20:33 Memory: growth paused; waiting=0; suspended=0
12:20:36 Memory: growth available; resource wait cleared
12:20:36 Memory: growth paused; waiting=0; suspended=0
12:20:37 Memory: growth available; resource wait cleared
12:20:38 Memory: growth paused; waiting=0; suspended=0
12:20:38 Done · request 71 · input 96,933 · cached 94,592 · deduplicated 160 · output 258 · tools 12·873d59e0 · TTFT 6.0s · 58.8 tok/s · 3.3 tok/cycle
12:20:38 Started · request 72 · input 97,699 · cached 96,928 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:20:40 TTFT of request 72: 2152.12 ms: own prefill 2151.66, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.456667
12:20:40 Memory: growth available; resource wait cleared
12:20:40 Memory: growth paused; waiting=0; suspended=0
12:20:42 Memory: growth available; resource wait cleared
12:20:42 Done · request 72 · input 97,699 · cached 96,928 · deduplicated 256 · output 145 · tools 12·873d59e0 · TTFT 2.2s · 62.6 tok/s · 3.7 tok/cycle
12:20:42 Started · request 73 · input 101,528 · cached 97,664 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:20:42 Memory: in-service claim of request 73 needs 103.5 MiB, 59 pages: met past the host (0.0 MiB now, 0.0 later)
12:20:52 TTFT of request 73: 9868.69 ms: own prefill 9865.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.78183
12:20:52 Memory: growth paused; waiting=0; suspended=0
12:21:01 Done · request 73 · input 101,528 · cached 97,664 · deduplicated 160 · output 430 · tools 12·873d59e0 · TTFT 9.9s · 50.2 tok/s · 3.2 tok/cycle
12:21:01 Started · request 74 · input 103,420 · cached 101,504 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
12:21:06 TTFT of request 74: 5115.74 ms: own prefill 5115.24, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.49775
12:21:07 Done · request 74 · input 103,420 · cached 101,504 · deduplicated 448 · output 100 · tools 12·873d59e0 · TTFT 5.1s · 69.9 tok/s · 4.9 tok/cycle
12:21:08 Started · request 75 · input 105,077 · cached 103,392 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:21:12 TTFT of request 75: 4522.13 ms: own prefill 4521.77, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.362959
12:21:26 Done · request 75 · input 105,077 · cached 103,392 · deduplicated 96 · output 690 · tools 12·873d59e0 · TTFT 4.5s · 48.4 tok/s · 3.0 tok/cycle
12:21:26 Started · request 76 · input 108,697 · cached 105,056 · reuse ended: KV matched 704 tokens past the last state · effort xhigh · thinking on
12:21:26 Memory: in-service claim of request 76 needs 103.5 MiB, 51 pages: met past the host (0.0 MiB now, 0.0 later)
12:21:32 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
12:21:36 TTFT of request 76: 9717.15 ms: own prefill 9715.96, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.195
12:21:40 Done · request 76 · input 108,697 · cached 105,056 · deduplicated 704 · output 230 · tools 12·873d59e0 · TTFT 9.7s · 57.6 tok/s · 3.6 tok/cycle
12:21:40 Started · request 77 · input 109,719 · cached 108,672 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
12:21:43 TTFT of request 77: 2908.5 ms: own prefill 2908.12, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.378917
12:22:10 Done · request 77 · input 109,719 · cached 108,672 · deduplicated 224 · output 1,205 · tools 12·873d59e0 · TTFT 2.9s · 44.9 tok/s · 2.7 tok/cycle
12:22:10 Started · request 78 · input 113,930 · cached 109,696 · reuse ended: KV matched 1,216 tokens past the last state · effort xhigh · thinking on
12:22:21 TTFT of request 78: 11399 ms: own prefill 11398.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.569791
12:22:34 Done · request 78 · input 113,930 · cached 109,696 · deduplicated 1,216 · output 570 · tools 12·873d59e0 · TTFT 11.4s · 44.9 tok/s · 2.7 tok/cycle
12:22:34 Started · request 79 · input 117,203 · cached 113,920 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
12:22:34 Memory: in-service claim of request 79 needs 103.5 MiB, 63 pages: met past the host (0.0 MiB now, 0.0 later)
12:22:43 TTFT of request 79: 8674.41 ms: own prefill 8673.94, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.475125
12:22:46 Done · request 79 · input 117,203 · cached 113,920 · deduplicated 576 · output 163 · tools 12·873d59e0 · TTFT 8.7s · 51.4 tok/s · 3.1 tok/cycle
12:22:46 Started · request 80 · input 119,767 · cached 117,184 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:22:53 TTFT of request 80: 6961.87 ms: own prefill 6961.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.497792
12:23:05 Done · request 80 · input 119,767 · cached 117,184 · deduplicated 160 · output 564 · tools 12·873d59e0 · TTFT 7.0s · 48.3 tok/s · 2.9 tok/cycle
12:23:05 Started · request 81 · input 121,268 · cached 119,744 · reuse ended: KV matched 32 tokens past the last state · effort xhigh · thinking on
12:23:09 TTFT of request 81: 4066.5 ms: own prefill 4066.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.394458
12:23:11 Done · request 81 · input 121,268 · cached 119,744 · deduplicated 32 · output 201 · tools 12·873d59e0 · TTFT 4.1s · 78.1 tok/s · 5.0 tok/cycle
12:23:11 Started · request 82 · input 123,395 · cached 121,248 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:23:11 Memory: in-service claim of request 82 needs 103.5 MiB, 41 pages: met past the host (0.0 MiB now, 0.0 later)
12:23:17 TTFT of request 82: 5871.4 ms: own prefill 5870.91, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.48475
12:23:25 Done · request 82 · input 123,395 · cached 121,248 · deduplicated 192 · output 340 · tools 12·873d59e0 · TTFT 5.9s · 43.2 tok/s · 2.6 tok/cycle
12:23:25 Started · request 83 · input 124,576 · cached 123,360 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
12:23:29 TTFT of request 83: 3315.39 ms: own prefill 3314.96, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.431708
12:23:33 Done · request 83 · input 124,576 · cached 123,360 · deduplicated 352 · output 281 · tools 12·873d59e0 · TTFT 3.3s · 60.6 tok/s · 3.8 tok/cycle
12:23:33 Started · request 84 · input 126,068 · cached 124,544 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
12:23:37 TTFT of request 84: 4104.27 ms: own prefill 4103.83, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.434458
12:23:56 Done · request 84 · input 126,068 · cached 124,544 · deduplicated 288 · output 901 · tools 12·873d59e0 · TTFT 4.1s · 48.8 tok/s · 2.9 tok/cycle
12:23:56 Started · request 85 · input 131,510 · cached 126,048 · reuse ended: KV matched 896 tokens past the last state · effort xhigh · thinking on
12:24:07 Memory: in-service claim of request 85 needs 103.5 MiB, 35 pages: met past the host (0.0 MiB now, 0.0 later)
12:24:11 TTFT of request 85: 14570.5 ms: own prefill 14569.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.673084
12:24:11 Done · request 85 · input 131,510 · cached 126,048 · deduplicated 896 · output 64 · tools 12·873d59e0 · TTFT 14.6s · 68.4 tok/s · 4.5 tok/cycle
12:24:12 Started · request 86 · input 133,857 · cached 131,488 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
12:24:18 TTFT of request 86: 6575.55 ms: own prefill 6575.06, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.490957
12:24:31 Done · request 86 · input 133,857 · cached 131,488 · deduplicated 64 · output 664 · tools 12·873d59e0 · TTFT 6.6s · 50.1 tok/s · 3.1 tok/cycle
12:24:31 Started · request 87 · input 136,108 · cached 133,824 · reuse ended: KV matched 672 tokens past the last state · effort xhigh · thinking on
12:24:38 TTFT of request 87: 6234.55 ms: own prefill 6234.05, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.499417
12:24:52 Done · request 87 · input 136,108 · cached 133,824 · deduplicated 672 · output 748 · tools 12·873d59e0 · TTFT 6.2s · 50.7 tok/s · 3.0 tok/cycle
12:24:53 Started · request 88 · input 136,891 · cached 136,096 · reuse ended: KV matched 736 tokens past the last state · effort xhigh · thinking on
12:24:55 TTFT of request 88: 2275.58 ms: own prefill 2274.93, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.650167
12:25:27 Done · request 88 · input 136,891 · cached 136,096 · deduplicated 736 · output 1,440 · tools 12·873d59e0 · TTFT 2.3s · 44.5 tok/s · 2.7 tok/cycle
12:25:27 Started · request 89 · input 139,618 · cached 136,864 · reuse ended: KV matched 1,440 tokens past the last state · effort xhigh · thinking on
12:25:33 Memory: in-service claim of request 89 needs 103.5 MiB, 10 pages: met past the host (0.0 MiB now, 0.0 later)
12:25:35 TTFT of request 89: 7503.44 ms: own prefill 7502.61, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.821292
12:25:42 Done · request 89 · input 139,618 · cached 136,864 · deduplicated 352 · output 346 · tools 12·873d59e0 · TTFT 7.5s · 51.5 tok/s · 3.2 tok/cycle
12:25:42 Started · request 90 · input 141,689 · cached 139,584 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
12:25:47 TTFT of request 90: 5705.75 ms: own prefill 5705.02, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.727458
12:26:10 Done · request 90 · input 141,689 · cached 139,584 · deduplicated 352 · output 982 · tools 12·873d59e0 · TTFT 5.7s · 43.1 tok/s · 2.6 tok/cycle
12:26:10 Started · request 91 · input 145,487 · cached 141,664 · reuse ended: KV matched 992 tokens past the last state · effort xhigh · thinking on
12:26:20 TTFT of request 91: 10234.5 ms: own prefill 10233.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.887666
12:27:05 Memory: in-service claim of request 91 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:27:34 Done · request 91 · input 145,487 · cached 141,664 · deduplicated 992 · output 3,235 · tools 12·873d59e0 · TTFT 10.2s · 43.8 tok/s · 2.6 tok/cycle
12:27:34 Started · request 92 · input 149,642 · cached 145,472 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
12:27:46 TTFT of request 92: 11166.3 ms: own prefill 11165.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.699375
12:27:47 Done · request 92 · input 149,642 · cached 145,472 · deduplicated 224 · output 112 · tools 12·873d59e0 · TTFT 11.2s · 57.2 tok/s · 3.8 tok/cycle
12:27:48 Started · request 93 · input 151,973 · cached 149,632 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:27:54 TTFT of request 93: 6523.19 ms: own prefill 6522.63, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.562292
12:28:10 Done · request 93 · input 151,973 · cached 149,632 · deduplicated 96 · output 814 · tools 12·873d59e0 · TTFT 6.5s · 51.3 tok/s · 3.1 tok/cycle
12:28:10 Started · request 94 · input 152,814 · cached 151,968 · reuse ended: KV matched 800 tokens past the last state · effort xhigh · thinking on
12:28:12 TTFT of request 94: 2390.42 ms: own prefill 2389.97, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.448333
12:28:14 Done · request 94 · input 152,814 · cached 151,968 · deduplicated 800 · output 95 · tools 12·873d59e0 · TTFT 2.4s · 59.1 tok/s · 3.6 tok/cycle
12:28:14 Started · request 95 · input 153,021 · cached 152,800 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:28:15 TTFT of request 95: 821.741 ms: own prefill 821.279, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.461625
12:28:18 Done · request 95 · input 153,021 · cached 152,800 · deduplicated 96 · output 236 · tools 12·873d59e0 · TTFT 0.8s · 81.1 tok/s · 5.3 tok/cycle
12:28:18 Started · request 96 · input 153,284 · cached 152,992 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:28:19 TTFT of request 96: 1011.88 ms: own prefill 1011.45, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.438917
12:28:21 Done · request 96 · input 153,284 · cached 152,992 · deduplicated 256 · output 121 · tools 12·873d59e0 · TTFT 1.0s · 76.2 tok/s · 4.8 tok/cycle
12:28:21 Started · request 97 · input 153,691 · cached 153,248 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:28:22 TTFT of request 97: 1397.18 ms: own prefill 1396.65, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.529
12:28:23 Done · request 97 · input 153,691 · cached 153,248 · deduplicated 128 · output 112 · tools 12·873d59e0 · TTFT 1.4s · 85.4 tok/s · 5.5 tok/cycle
12:28:24 Started · request 98 · input 153,830 · cached 153,664 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:28:24 TTFT of request 98: 714.885 ms: own prefill 714.411, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.473791
12:28:26 Done · request 98 · input 153,830 · cached 153,664 · deduplicated 128 · output 156 · tools 12·873d59e0 · TTFT 0.7s · 83.0 tok/s · 5.5 tok/cycle
12:28:26 Started · request 99 · input 154,013 · cached 153,824 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:28:27 TTFT of request 99: 758.482 ms: own prefill 758.05, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.432125
12:28:29 Done · request 99 · input 154,013 · cached 153,824 · deduplicated 160 · output 132 · tools 12·873d59e0 · TTFT 0.8s · 62.1 tok/s · 3.9 tok/cycle
12:28:29 Started · request 100 · input 154,266 · cached 153,984 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:28:30 TTFT of request 100: 983.246 ms: own prefill 982.718, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.527834
12:28:34 Done · request 100 · input 154,266 · cached 153,984 · deduplicated 160 · output 252 · tools 12·873d59e0 · TTFT 1.0s · 73.7 tok/s · 5.0 tok/cycle
12:28:34 Started · request 101 · input 154,546 · cached 154,240 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:28:35 TTFT of request 101: 1028.58 ms: own prefill 1028.15, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.436749
12:28:36 Done · request 101 · input 154,546 · cached 154,240 · deduplicated 256 · output 68 · tools 12·873d59e0 · TTFT 1.0s · 63.1 tok/s · 4.1 tok/cycle
12:28:36 Started · request 102 · input 154,879 · cached 154,528 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
12:28:37 TTFT of request 102: 1162.04 ms: own prefill 1161.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.473834
12:28:39 Done · request 102 · input 154,879 · cached 154,528 · deduplicated 64 · output 172 · tools 12·873d59e0 · TTFT 1.2s · 90.8 tok/s · 6.1 tok/cycle
12:28:39 Started · request 103 · input 155,079 · cached 154,848 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:28:40 TTFT of request 103: 831.407 ms: own prefill 830.96, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.447042
12:28:49 Memory: in-service claim of request 103 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:29:03 Done · request 103 · input 155,079 · cached 154,848 · deduplicated 192 · output 2,038 · tools 12·873d59e0 · TTFT 0.8s · 90.4 tok/s · 6.3 tok/cycle
12:29:03 Started · request 104 · input 157,145 · cached 155,072 · reuse ended: KV matched 2,016 tokens past the last state · effort xhigh · thinking on
12:29:08 TTFT of request 104: 5503.79 ms: own prefill 5503.03, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.762583
12:29:11 Done · request 104 · input 157,145 · cached 155,072 · deduplicated 2,016 · output 180 · tools 12·873d59e0 · TTFT 5.5s · 64.8 tok/s · 4.7 tok/cycle
12:29:11 Started · request 105 · input 157,353 · cached 157,120 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:29:12 TTFT of request 105: 853.528 ms: own prefill 850.394, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.13408
12:29:18 Done · request 105 · input 157,353 · cached 157,120 · deduplicated 192 · output 445 · tools 12·873d59e0 · TTFT 0.9s · 78.2 tok/s · 5.1 tok/cycle
12:29:18 Started · request 106 · input 157,826 · cached 157,344 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
12:29:19 TTFT of request 106: 1466.24 ms: own prefill 1465.77, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.469167
12:29:25 Done · request 106 · input 157,826 · cached 157,344 · deduplicated 448 · output 460 · tools 12·873d59e0 · TTFT 1.5s · 80.6 tok/s · 5.6 tok/cycle
12:29:25 Started · request 107 · input 158,313 · cached 157,792 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
12:29:27 TTFT of request 107: 1613.02 ms: own prefill 1612.58, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.440042
12:29:29 Done · request 107 · input 158,313 · cached 157,792 · deduplicated 480 · output 167 · tools 12·873d59e0 · TTFT 1.6s · 70.8 tok/s · 4.5 tok/cycle
12:29:29 Started · request 108 · input 158,932 · cached 158,304 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:29:31 TTFT of request 108: 1831.1 ms: own prefill 1830.54, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.564417
12:29:33 Done · request 108 · input 158,932 · cached 158,304 · deduplicated 160 · output 192 · tools 12·873d59e0 · TTFT 1.8s · 90.3 tok/s · 6.6 tok/cycle
12:29:33 Started · request 109 · input 159,151 · cached 158,912 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:29:34 TTFT of request 109: 852.244 ms: own prefill 851.784, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.459583
12:29:35 Done · request 109 · input 159,151 · cached 158,912 · deduplicated 192 · output 120 · tools 12·873d59e0 · TTFT 0.9s · 92.6 tok/s · 6.6 tok/cycle
12:29:36 Started · request 110 · input 159,298 · cached 159,136 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:29:36 TTFT of request 110: 718.529 ms: own prefill 718.089, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.440125
12:29:38 Done · request 110 · input 159,298 · cached 159,136 · deduplicated 128 · output 97 · tools 12·873d59e0 · TTFT 0.7s · 74.1 tok/s · 4.8 tok/cycle
12:29:38 Started · request 111 · input 159,607 · cached 159,264 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:29:39 TTFT of request 111: 1150.07 ms: own prefill 1145.92, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 4.15471
12:29:41 Done · request 111 · input 159,607 · cached 159,264 · deduplicated 128 · output 180 · tools 12·873d59e0 · TTFT 1.2s · 71.0 tok/s · 5.1 tok/cycle
12:29:42 Started · request 112 · input 159,814 · cached 159,584 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:29:42 TTFT of request 112: 837.027 ms: own prefill 836.606, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.42075
12:29:46 Done · request 112 · input 159,814 · cached 159,584 · deduplicated 192 · output 253 · tools 12·873d59e0 · TTFT 0.8s · 75.3 tok/s · 5.3 tok/cycle
12:29:46 Started · request 113 · input 160,214 · cached 159,808 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:29:47 TTFT of request 113: 1326.88 ms: own prefill 1326.42, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.458083
12:29:49 Done · request 113 · input 160,214 · cached 159,808 · deduplicated 256 · output 133 · tools 12·873d59e0 · TTFT 1.3s · 86.4 tok/s · 5.7 tok/cycle
12:29:49 Started · request 114 · input 160,374 · cached 160,192 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:29:50 TTFT of request 114: 743.407 ms: own prefill 742.974, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.432708
12:29:52 Done · request 114 · input 160,374 · cached 160,192 · deduplicated 128 · output 159 · tools 12·873d59e0 · TTFT 0.7s · 59.6 tok/s · 3.9 tok/cycle
12:29:57 Started · request 115 · input 160,573 · cached 160,352 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:29:57 TTFT of request 115: 824.298 ms: own prefill 823.864, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.433626
12:30:03 Done · request 115 · input 160,573 · cached 160,352 · deduplicated 160 · output 293 · tools 12·873d59e0 · TTFT 0.8s · 49.6 tok/s · 3.1 tok/cycle
12:30:03 Started · request 116 · input 161,152 · cached 160,544 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
12:30:05 TTFT of request 116: 1858.99 ms: own prefill 1858.38, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.601958
12:30:08 Done · request 116 · input 161,152 · cached 160,544 · deduplicated 320 · output 238 · tools 12·873d59e0 · TTFT 1.9s · 77.2 tok/s · 5.5 tok/cycle
12:30:09 Started · request 117 · input 161,416 · cached 161,120 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:30:10 TTFT of request 117: 1047.91 ms: own prefill 1047.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.426541
12:30:19 Done · request 117 · input 161,416 · cached 161,120 · deduplicated 256 · output 753 · tools 12·873d59e0 · TTFT 1.0s · 78.0 tok/s · 5.4 tok/cycle
12:30:19 Started · request 118 · input 162,195 · cached 161,408 · reuse ended: KV matched 736 tokens past the last state · effort xhigh · thinking on
12:30:22 TTFT of request 118: 2302.14 ms: own prefill 2301.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.468042
12:30:26 Done · request 118 · input 162,195 · cached 161,408 · deduplicated 736 · output 291 · tools 12·873d59e0 · TTFT 2.3s · 71.1 tok/s · 4.8 tok/cycle
12:30:26 Started · request 119 · input 163,706 · cached 162,176 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
12:30:30 TTFT of request 119: 4239.3 ms: own prefill 4238.75, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.551666
12:30:30 Memory: start claim of request 120 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
12:30:30 Memory: growth paused; waiting=1; suspended=0
12:30:32 Memory: in-service claim of request 119 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:30:32 Done · request 119 · input 163,706 · cached 162,176 · deduplicated 128 · output 130 · tools 12·873d59e0 · TTFT 4.2s · 76.6 tok/s · 5.0 tok/cycle
12:30:32 Memory: in-service claim of request 120: granted
12:30:32 Started · request 120 · input 162,898 · cached 0 · reuse ended: KV matched 162,176 tokens past the last state · effort xhigh · thinking on
12:30:36 Memory: growth paused; waiting=0; suspended=0
12:30:36 Memory: start claim of request 121 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
12:30:36 Memory: optional claim of request 120 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
12:30:41 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1068.9 MiB now, 0.0 later)
12:30:41 Memory: growth paused; waiting=1; suspended=0
12:30:46 Memory: host claim needs 79.2 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
12:30:46 Memory: growth paused; waiting=0; suspended=0
12:30:49 Memory: host claim needs 111.1 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
12:30:51 Memory: growth available; resource wait cleared
12:30:55 Memory: optional claim of request 120: granted
12:31:15 Memory: host claim needs 117.3 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
12:31:15 Memory: growth paused; waiting=0; suspended=0
12:31:20 Memory: growth available; resource wait cleared
12:31:35 Memory: host claim needs 41.9 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
12:31:35 Memory: growth paused; waiting=0; suspended=0
12:31:40 Memory: growth available; resource wait cleared
12:31:50 Memory: host claim needs 79.7 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
12:31:50 Memory: growth paused; waiting=0; suspended=0
12:31:55 Memory: growth available; resource wait cleared
12:32:26 Memory: growth paused; waiting=0; suspended=0
12:32:31 Memory: growth available; resource wait cleared
12:32:36 Memory: growth paused; waiting=0; suspended=0
12:32:52 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:33:12 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:33:34 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:33:55 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:34:15 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:34:36 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:34:58 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:35:19 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:35:40 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:36:02 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:36:24 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:36:45 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:37:07 Memory: in-service claim of request 120 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:37:26 TTFT of request 120: 420187 ms: own prefill 414130, claim wait 1682.5, decode 1.42833, other prefill 4211.47, unit wait 0, rest 161.211
12:37:26 Memory: growth paused; waiting=1; suspended=0
12:37:45 Memory: in-service claim of request 120 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:38:18 Done · request 120 · input 162,898 · cached 0 · deduplicated 32,768 · output 3,005 · tools 12·873d59e0 · TTFT 420.2s · 57.9 tok/s · 3.7 tok/cycle
12:38:18 Memory: in-service claim of request 121: granted
12:38:18 Started · request 121 · input 164,153 · cached 0 · reuse ended: KV matched 162,176 tokens past the last state · effort xhigh · thinking on
12:38:22 Memory: growth paused; waiting=0; suspended=0
12:38:27 Memory: host claim needs 560.7 MiB: met, took cache 621.0 (621.0 MiB now, 0.0 later)
12:38:32 Memory: growth available; resource wait cleared
12:38:40 Memory: host claim needs 14.5 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
12:38:40 Memory: growth paused; waiting=0; suspended=0
12:38:45 Memory: growth available; resource wait cleared
12:39:14 Memory: host claim needs 46.1 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
12:39:14 Memory: growth paused; waiting=0; suspended=0
12:39:16 Memory: growth available; resource wait cleared
12:40:01 Memory: host claim needs 55.5 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
12:40:01 Memory: growth paused; waiting=0; suspended=0
12:40:07 Memory: growth available; resource wait cleared
12:41:19 Memory: growth paused; waiting=0; suspended=0
12:41:24 Memory: host claim needs 103.5 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
12:41:30 Memory: growth available; resource wait cleared
12:41:35 Memory: growth paused; waiting=0; suspended=0
12:41:45 Memory: growth available; resource wait cleared
12:41:55 Memory: growth paused; waiting=0; suspended=0
12:42:00 Memory: growth available; resource wait cleared
12:42:21 Memory: in-service claim of request 121 needs 103.5 MiB, 64 pages: met past the host (33.9 MiB now, 0.0 later)
12:42:37 Memory: growth paused; waiting=0; suspended=0
12:42:42 Memory: in-service claim of request 121 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:43:04 Memory: in-service claim of request 121 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:43:25 Memory: in-service claim of request 121 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:43:46 Memory: in-service claim of request 121 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:44:08 Memory: in-service claim of request 121 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:44:29 Memory: in-service claim of request 121 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:44:51 Memory: in-service claim of request 121 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
12:45:08 Memory: in-service claim of request 121 needs 103.5 MiB, 9 pages: met past the host (0.0 MiB now, 0.0 later)
12:45:13 TTFT of request 121: 881447 ms: own prefill 415029, claim wait 56510.6, decode 1.53996, other prefill 409391, unit wait 0, rest 513.766
12:45:32 Done · request 121 · input 164,153 · cached 0 · deduplicated 81,920 · output 1,541 · tools 12·873d59e0 · TTFT 881.4s · 84.1 tok/s · 5.6 tok/cycle
12:45:32 Started · request 122 · input 165,720 · cached 164,128 · reuse ended: KV matched 1,536 tokens past the last state · effort xhigh · thinking on
12:45:36 TTFT of request 122: 4289.15 ms: own prefill 4288.64, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.5035
12:45:38 Done · request 122 · input 165,720 · cached 164,128 · deduplicated 1,536 · output 148 · tools 12·873d59e0 · TTFT 4.3s · 67.0 tok/s · 4.2 tok/cycle
12:45:39 Started · request 123 · input 166,272 · cached 165,696 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:45:40 TTFT of request 123: 1768.51 ms: own prefill 1767.91, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.600375
12:45:42 Done · request 123 · input 166,272 · cached 165,696 · deduplicated 160 · output 103 · tools 12·873d59e0 · TTFT 1.8s · 70.5 tok/s · 4.5 tok/cycle
12:45:42 Started · request 124 · input 166,481 · cached 166,240 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:45:43 TTFT of request 124: 868.748 ms: own prefill 867.888, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.860626
12:45:44 Done · request 124 · input 166,481 · cached 166,240 · deduplicated 128 · output 115 · tools 12·873d59e0 · TTFT 0.9s · 70.7 tok/s · 4.2 tok/cycle
12:45:45 Started · request 125 · input 166,840 · cached 166,464 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:45:46 TTFT of request 125: 1215.59 ms: own prefill 1215.12, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.467459
12:45:51 Done · request 125 · input 166,840 · cached 166,464 · deduplicated 128 · output 318 · tools 12·873d59e0 · TTFT 1.2s · 62.0 tok/s · 3.7 tok/cycle
12:45:51 Started · request 126 · input 167,275 · cached 166,816 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
12:45:52 TTFT of request 126: 1392.52 ms: own prefill 1392.06, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.455709
12:45:55 Done · request 126 · input 167,275 · cached 166,816 · deduplicated 320 · output 242 · tools 12·873d59e0 · TTFT 1.4s · 91.6 tok/s · 6.6 tok/cycle
12:45:55 Started · request 127 · input 167,543 · cached 167,264 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
12:45:56 TTFT of request 127: 963.172 ms: own prefill 962.67, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.502751
12:45:58 Done · request 127 · input 167,543 · cached 167,264 · deduplicated 224 · output 143 · tools 12·873d59e0 · TTFT 1.0s · 66.2 tok/s · 4.4 tok/cycle
12:45:58 Started · request 128 · input 167,763 · cached 167,520 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:45:59 TTFT of request 128: 857.79 ms: own prefill 857.332, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.458083
12:46:01 Done · request 128 · input 167,763 · cached 167,520 · deduplicated 160 · output 102 · tools 12·873d59e0 · TTFT 0.9s · 66.0 tok/s · 4.2 tok/cycle
12:46:01 Started · request 129 · input 167,971 · cached 167,744 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:46:02 TTFT of request 129: 843.143 ms: own prefill 842.621, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.522834
12:46:05 Done · request 129 · input 167,971 · cached 167,744 · deduplicated 96 · output 278 · tools 12·873d59e0 · TTFT 0.8s · 85.9 tok/s · 5.9 tok/cycle
12:46:05 Started · request 130 · input 168,275 · cached 167,936 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
12:46:06 TTFT of request 130: 1150.61 ms: own prefill 1150.14, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.467333
12:46:09 Done · request 130 · input 168,275 · cached 167,936 · deduplicated 288 · output 178 · tools 12·873d59e0 · TTFT 1.2s · 58.2 tok/s · 3.6 tok/cycle
12:46:15 Started · request 131 · input 168,488 · cached 168,256 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:46:16 TTFT of request 131: 855.294 ms: own prefill 854.779, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.515249
12:47:38 Memory: in-service claim of request 131 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:48:07 Done · request 131 · input 168,488 · cached 168,256 · deduplicated 192 · output 4,872 · tools 12·873d59e0 · TTFT 0.9s · 43.7 tok/s · 2.6 tok/cycle
12:48:08 Started · request 132 · input 174,616 · cached 168,480 · reuse ended: KV matched 2,304 tokens past the last state · effort xhigh · thinking on
12:48:24 TTFT of request 132: 16155.4 ms: own prefill 16150.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 4.79229
12:48:54 Done · request 132 · input 174,616 · cached 168,480 · deduplicated 2,304 · output 2,142 · tools 12·873d59e0 · TTFT 16.2s · 70.4 tok/s 
· 4.4 tok/cycle
12:48:54 Started · request 133 · input 176,785 · cached 174,592 · reuse ended: KV matched 2,144 tokens past the last state · effort xhigh · thinking on
12:49:00 TTFT of request 133: 5941.72 ms: own prefill 5941.14, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.578667
12:49:19 Done · request 133 · input 176,785 · cached 174,592 · deduplicated 2,144 · output 1,076 · tools 12·873d59e0 · TTFT 5.9s · 58.6 tok/s ·
 3.7 tok/cycle
12:49:19 Started · request 134 · input 177,887 · cached 176,768 · reuse ended: KV matched 1,088 tokens past the last state · effort xhigh · thinking on
12:49:22 TTFT of request 134: 3125.41 ms: own prefill 3124.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.503791
12:49:53 Memory: in-service claim of request 134 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:49:55 Done · request 134 · input 177,887 · cached 176,768 · deduplicated 1,088 · output 2,474 · tools 12·873d59e0 · TTFT 3.1s · 74.2 tok/s ·
 4.8 tok/cycle
12:49:55 Started · request 135 · input 180,387 · cached 177,856 · reuse ended: KV matched 2,496 tokens past the last state · effort xhigh · thinking on
12:50:02 TTFT of request 135: 6812.3 ms: own prefill 6811.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.624458
12:50:06 Done · request 135 · input 180,387 · cached 177,856 · deduplicated 2,496 · output 231 · tools 12·873d59e0 · TTFT 6.8s · 69.0 tok/s · 4.4 tok/cycle
12:50:06 Started · request 136 · input 180,644 · cached 180,352 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:50:07 TTFT of request 136: 1008.18 ms: own prefill 1007.71, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.47
12:50:08 Done · request 136 · input 180,644 · cached 180,352 · deduplicated 256 · output 107 · tools 12·873d59e0 · TTFT 1.0s · 84.7 tok/s · 5.8 tok/cycle
12:50:08 Started · request 137 · input 180,777 · cached 180,608 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:50:09 TTFT of request 137: 731.168 ms: own prefill 730.683, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.484334
12:50:10 Done · request 137 · input 180,777 · cached 180,608 · deduplicated 128 · output 103 · tools 12·873d59e0 · TTFT 0.7s · 89.9 tok/s · 6.4 tok/cycle
12:50:10 Started · request 138 · input 180,906 · cached 180,768 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:50:11 TTFT of request 138: 656.302 ms: own prefill 655.815, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.486792
12:50:12 Done · request 138 · input 180,906 · cached 180,768 · deduplicated 96 · output 135 · tools 12·873d59e0 · TTFT 0.7s · 92.5 tok/s · 6.7 tok/cycle
12:50:12 Started · request 139 · input 181,067 · cached 180,896 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:50:13 TTFT of request 139: 731.79 ms: own prefill 731.301, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.489083
12:50:19 Done · request 139 · input 181,067 · cached 180,896 · deduplicated 128 · output 409 · tools 12·873d59e0 · TTFT 0.7s · 72.6 tok/s · 4.8 tok/cycle
12:50:19 Started · request 140 · input 181,502 · cached 181,056 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
12:50:20 TTFT of request 140: 1372.81 ms: own prefill 1372.28, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.529833
12:50:23 Done · request 140 · input 181,502 · cached 181,056 · deduplicated 416 · output 333 · tools 12·873d59e0 · TTFT 1.4s · 118.5 tok/s · 9.8 tok/cycle
12:50:23 Started · request 141 · input 181,861 · cached 181,472 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
12:50:25 TTFT of request 141: 1282.97 ms: own prefill 1282.45, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.520709
12:50:26 Done · request 141 · input 181,861 · cached 181,472 · deduplicated 352 · output 109 · tools 12·873d59e0 · TTFT 1.3s · 86.6 tok/s · 6.0 tok/cycle
12:50:26 Started · request 142 · input 181,996 · cached 181,856 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:50:27 TTFT of request 142: 653.926 ms: own prefill 653.353, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.573249
12:50:28 Done · request 142 · input 181,996 · cached 181,856 · deduplicated 96 · output 114 · tools 12·873d59e0 · TTFT 0.7s · 70.8 tok/s · 4.5 tok/cycle
12:50:28 Started · request 143 · input 182,430 · cached 181,984 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
12:50:30 TTFT of request 143: 1388.62 ms: own prefill 1388.11, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.510833
12:50:32 Done · request 143 · input 182,430 · cached 181,984 · deduplicated 96 · output 161 · tools 12·873d59e0 · TTFT 1.4s · 88.5 tok/s · 6.4 tok/cycle
12:50:32 Started · request 144 · input 182,617 · cached 182,400 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:50:33 TTFT of request 144: 828.733 ms: own prefill 828.239, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.493458
12:51:24 Done · request 144 · input 182,617 · cached 182,400 · deduplicated 160 · output 3,389 · tools 12·873d59e0 · TTFT 0.8s · 65.9 tok/s · 4.1 tok/cycle
12:51:24 Started · request 145 · input 186,033 · cached 182,592 · reuse ended: KV matched 3,392 tokens past the last state · effort xhigh · thinking on
12:51:33 TTFT of request 145: 8965.82 ms: own prefill 8965.23, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.5895
12:51:56 Memory: in-service claim of request 145 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:52:02 Done · request 145 · input 186,033 · cached 182,592 · deduplicated 3,392 · output 2,940 · tools 12·873d59e0 · TTFT 9.0s · 103.1 tok/s 
· 7.8 tok/cycle
12:52:02 Started · request 146 · input 189,001 · cached 186,016 · reuse ended: KV matched 2,944 tokens past the last state · effort xhigh · thinking on
12:52:10 TTFT of request 146: 7911.88 ms: own prefill 7911.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.682957
12:52:11 Done · request 146 · input 189,001 · cached 186,016 · deduplicated 2,944 · output 134 · tools 12·873d59e0 · TTFT 7.9s · 86.0 tok/s · 6.7 tok/cycle
12:52:11 Started · request 147 · input 189,163 · cached 188,992 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:52:12 TTFT of request 147: 743.087 ms: own prefill 742.536, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.551667
12:52:56 Done · request 147 · input 189,163 · cached 188,992 · deduplicated 128 · output 2,744 · tools 12·873d59e0 · TTFT 0.7s · 62.1 tok/s · 3.9 tok/cycle
12:52:57 Started · request 148 · input 191,934 · cached 189,152 · reuse ended: KV matched 2,752 tokens past the last state · effort xhigh · thinking on
12:53:04 TTFT of request 148: 7477.52 ms: own prefill 7476.95, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.571208
12:53:07 Done · request 148 · input 191,934 · cached 189,152 · deduplicated 2,752 · output 171 · tools 12·873d59e0 · TTFT 7.5s · 60.8 tok/s · 4.0 tok/cycle
12:53:07 Started · request 149 · input 192,556 · cached 191,904 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:53:09 TTFT of request 149: 2017.16 ms: own prefill 2016.66, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.498875
12:53:48 Done · request 149 · input 192,556 · cached 191,904 · deduplicated 192 · output 2,894 · tools 12·873d59e0 · TTFT 2.0s · 74.9 tok/s · 5.1 tok/cycle
12:53:48 Started · request 150 · input 195,478 · cached 192,544 · reuse ended: KV matched 2,880 tokens past the last state · effort xhigh · thinking on
12:53:56 TTFT of request 150: 7830.47 ms: own prefill 7829.58, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.885542
12:54:00 Done · request 150 · input 195,478 · cached 192,544 · deduplicated 2,016 · output 446 · tools 12·873d59e0 · TTFT 7.8s · 100.6 tok/s · 7.8 tok/cycle
12:54:00 Started · request 151 · input 195,952 · cached 195,456 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
12:54:02 TTFT of request 151: 1504.57 ms: own prefill 1503.94, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.625416
12:54:04 Done · request 151 · input 195,952 · cached 195,456 · deduplicated 448 · output 171 · tools 12·873d59e0 · TTFT 1.5s · 81.7 tok/s · 6.1 tok/cycle
12:54:04 Started · request 152 · input 196,151 · cached 195,936 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
12:54:05 TTFT of request 152: 816.437 ms: own prefill 815.932, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.505459
12:54:07 Done · request 152 · input 196,151 · cached 195,936 · deduplicated 160 · output 198 · tools 12·873d59e0 · TTFT 0.8s · 93.4 tok/s · 7.3 tok/cycle
12:54:07 Started · request 153 · input 196,377 · cached 196,128 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:54:08 TTFT of request 153: 882.607 ms: own prefill 882.09, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.51625
12:54:10 Done · request 153 · input 196,377 · cached 196,128 · deduplicated 192 · output 130 · tools 12·873d59e0 · TTFT 0.9s · 61.6 tok/s · 4.3 tok/cycle
12:54:10 Started · request 154 · input 196,545 · cached 196,352 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:54:11 TTFT of request 154: 785.85 ms: own prefill 785.253, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.596708
12:54:12 Memory: in-service claim of request 154 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:54:48 Done · request 154 · input 196,545 · cached 196,352 · deduplicated 32 · output 2,401 · tools 12·873d59e0 · TTFT 0.8s · 64.7 tok/s · 4.1 tok/cycle
12:54:48 Started · request 155 · input 198,973 · cached 196,512 · reuse ended: KV matched 2,432 tokens past the last state · effort xhigh · thinking on
12:54:55 TTFT of request 155: 6687.23 ms: own prefill 6686.59, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.637292
12:55:24 Done · request 155 · input 198,973 · cached 196,512 · deduplicated 2,432 · output 2,032 · tools 12·873d59e0 · TTFT 6.7s · 69.3 tok/s ·
 4.5 tok/cycle
12:55:24 Started · request 156 · input 201,032 · cached 198,944 · reuse ended: KV matched 2,048 tokens past the last state · effort xhigh · thinking on
12:55:30 TTFT of request 156: 5632.07 ms: own prefill 5630.86, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.21292
12:55:32 Done · request 156 · input 201,032 · cached 198,944 · deduplicated 2,048 · output 132 · tools 12·873d59e0 · TTFT 5.6s · 79.4 tok/s · 5.5 tok/cycle
12:55:32 Started · request 157 · input 201,192 · cached 201,024 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:55:33 TTFT of request 157: 736.068 ms: own prefill 735.541, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.526376
12:55:43 Done · request 157 · input 201,192 · cached 201,024 · deduplicated 128 · output 901 · tools 12·873d59e0 · TTFT 0.7s · 87.0 tok/s · 6.1 tok/cycle
12:55:43 Started · request 158 · input 202,121 · cached 201,184 · reuse ended: KV matched 896 tokens past the last state · effort xhigh · thinking on
12:55:46 TTFT of request 158: 2645.73 ms: own prefill 2645.05, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.675918
12:55:49 Done · request 158 · input 202,121 · cached 201,184 · deduplicated 896 · output 317 · tools 12·873d59e0 · TTFT 2.6s · 108.0 tok/s · 8.5 tok/cycle
12:55:49 Started · request 159 · input 202,466 · cached 202,112 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
12:55:50 TTFT of request 159: 1185.3 ms: own prefill 1184.74, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.561666
12:55:52 Done · request 159 · input 202,466 · cached 202,112 · deduplicated 320 · output 230 · tools 12·873d59e0 · TTFT 1.2s · 99.6 tok/s · 7.6 tok/cycle
12:55:53 Started · request 160 · input 202,724 · cached 202,432 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:55:54 TTFT of request 160: 1022.41 ms: own prefill 1021.87, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.535959
12:55:56 Done · request 160 · input 202,724 · cached 202,432 · deduplicated 256 · output 224 · tools 12·873d59e0 · TTFT 1.0s · 118.2 tok/s · 11.2 tok/cycle
12:55:56 Started · request 161 · input 202,976 · cached 202,688 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
12:55:57 TTFT of request 161: 1017.56 ms: own prefill 1016.93, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.632083
12:55:58 Done · request 161 · input 202,976 · cached 202,688 · deduplicated 256 · output 168 · tools 12·873d59e0 · TTFT 1.0s · 105.4 tok/s · 8.3 tok/cycle
12:55:58 Started · request 162 · input 203,172 · cached 202,944 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:55:59 TTFT of request 162: 852.767 ms: own prefill 852.232, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.535
12:56:01 Done · request 162 · input 203,172 · cached 202,944 · deduplicated 192 · output 102 · tools 12·873d59e0 · TTFT 0.9s · 73.0 tok/s · 5.0 tok/cycle
12:56:01 Started · request 163 · input 203,783 · cached 203,136 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:56:03 TTFT of request 163: 1978.34 ms: own prefill 1977.77, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.567125
12:56:22 Memory: in-service claim of request 163 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
12:56:50 Done · request 163 · input 203,783 · cached 203,136 · deduplicated 128 · output 3,056 · tools 12·873d59e0 · TTFT 2.0s · 65.5 tok/s · 4.2 tok/cycle
12:56:50 Started · request 164 · input 206,865 · cached 203,776 · reuse ended: KV matched 3,040 tokens past the last state · effort xhigh · thinking on
12:56:58 TTFT of request 164: 8296.51 ms: own prefill 8295.84, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.675041
12:57:06 Done · request 164 · input 206,865 · cached 203,776 · deduplicated 3,040 · output 598 · tools 12·873d59e0 · TTFT 8.3s · 79.5 tok/s · 5.5 tok/cycle
12:57:06 Started · request 165 · input 207,490 · cached 206,848 · reuse ended: KV matched 608 tokens past the last state · effort xhigh · thinking on
12:57:08 TTFT of request 165: 1958.13 ms: own prefill 1957.59, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.541624
12:57:11 Done · request 165 · input 207,490 · cached 206,848 · deduplicated 608 · output 367 · tools 12·873d59e0 · TTFT 2.0s · 107.9 tok/s · 8.3 tok/cycle
12:57:11 Started · request 166 · input 207,884 · cached 207,456 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
12:57:13 TTFT of request 166: 1382.07 ms: own prefill 1381.45, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.613375
12:57:15 Done · request 166 · input 207,884 · cached 207,456 · deduplicated 384 · output 200 · tools 12·873d59e0 · TTFT 1.4s · 76.0 tok/s · 5.2 tok/cycle
12:57:15 Started · request 167 · input 208,111 · cached 207,872 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
12:57:16 TTFT of request 167: 878.5 ms: own prefill 877.894, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.60625
12:57:18 Done · request 167 · input 208,111 · cached 207,872 · deduplicated 192 · output 131 · tools 12·873d59e0 · TTFT 0.9s · 70.3 tok/s · 4.5 tok/cycle
12:57:18 Started · request 168 · input 208,311 · cached 208,096 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
12:57:19 TTFT of request 168: 842.031 ms: own prefill 841.507, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.524417
12:58:16 Done · request 168 · input 208,311 · cached 208,096 · deduplicated 128 · output 2,632 · tools 12·873d59e0 · TTFT 0.8s · 46.6 tok/s · 2.8 tok/cycle
12:58:16 Started · request 169 · input 211,831 · cached 208,288 · reuse ended: KV matched 2,624 tokens past the last state · effort xhigh · thinking on
12:58:25 TTFT of request 169: 9520.03 ms: own prefill 9519.17, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.857792
12:58:36 Done · request 169 · input 211,831 · cached 208,288 · deduplicated 2,624 · output 569 · tools 12·873d59e0 · TTFT 9.5s · 55.8 tok/s · 3.5 tok/cycle
12:58:36 Started · request 170 · input 212,877 · cached 211,808 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
12:58:39 TTFT of request 170: 3048.2 ms: own prefill 3047.45, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.755832
12:58:41 Memory: in-service claim of request 170 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
13:00:49 Memory: in-service claim of request 170 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
13:01:00 Done · request 170 · input 212,877 · cached 211,808 · deduplicated 96 · output 9,028 · tools 12·873d59e0 · TTFT 3.0s · 64.0 tok/s · 4.1 tok/cycle
13:01:00 Memory: host claim needs 103.5 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
13:01:00 Started · request 171 · input 221,931 · cached 212,864 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
13:01:22 Memory: in-service claim of request 171 needs 103.5 MiB, 23 pages: met past the host (0.0 MiB now, 0.0 later)
13:01:24 TTFT of request 171: 24236.8 ms: own prefill 24231.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 5.19304
13:02:47 Done · request 171 · input 221,931 · cached 212,864 · deduplicated 128 · output 3,894 · tools 12·873d59e0 · TTFT 24.2s · 47.0 tok/s · 2.9 tok/cycle
13:02:47 Started · request 172 · input 51,966 · cached 0 · reuse ended: KV matched 7,648 tokens past the last state · effort xhigh · thinking on
13:02:57 Memory: host claim needs 981.3 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
13:03:01 Memory: host claim needs 150.9 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
13:03:05 Memory: optional claim of request 172 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
13:03:11 Memory: host claim needs 87.7 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
13:03:11 Memory: optional claim of request 172: granted
13:03:16 Memory: host claim needs 11.7 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
13:03:21 Memory: host claim needs 19.8 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
13:03:26 Memory: host claim needs 51.7 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
13:03:31 Memory: host claim needs 134.7 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
13:03:36 Memory: host claim needs 91.7 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
13:03:40 Memory: growth available; resource wait cleared
13:04:00 Memory: growth paused; waiting=0; suspended=0
13:04:05 Memory: growth available; resource wait cleared
13:04:15 Memory: host claim needs 85.6 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
13:04:15 Memory: growth paused; waiting=0; suspended=0
13:04:21 Memory: growth available; resource wait cleared
13:04:53 TTFT of request 172: 126142 ms: own prefill 125431, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 711.074
13:04:57 Done · request 172 · input 51,966 · cached 0 · deduplicated 7,648 · output 197 · tools 12·873d59e0 · TTFT 126.1s · 56.4 tok/s · 3.2 tok/cycle
13:04:57 Started · request 173 · input 52,930 · cached 51,936 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
13:05:00 TTFT of request 173: 2656.93 ms: own prefill 2656.55, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.384041
13:05:06 Done · request 173 · input 52,930 · cached 51,936 · deduplicated 224 · output 364 · tools 12·873d59e0 · TTFT 2.7s · 57.5 tok/s · 3.4 tok/cycle
13:05:06 Started · request 174 · input 53,734 · cached 52,896 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
13:05:08 TTFT of request 174: 2267.19 ms: own prefill 2266.91, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.280292
13:05:22 Done · request 174 · input 53,734 · cached 52,896 · deduplicated 384 · output 698 · tools 12·873d59e0 · TTFT 2.3s · 51.4 tok/s · 3.0 tok/cycle
13:05:22 Started · request 175 · input 54,347 · cached 53,728 · reuse ended: KV matched 544 tokens past the last state · effort xhigh · thinking on
13:05:24 TTFT of request 175: 1744.02 ms: own prefill 1743.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.342292
13:05:24 Memory: host claim needs 86.0 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
13:05:24 Memory: growth paused; waiting=0; suspended=0
13:05:25 Done · request 175 · input 54,347 · cached 53,728 · deduplicated 544 · output 94 · tools 12·873d59e0 · TTFT 1.7s · 85.7 tok/s · 5.5 tok/cycle
13:05:25 Started · request 176 · input 55,542 · cached 54,336 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
13:05:28 TTFT of request 176: 3239.51 ms: own prefill 3239.18, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.335583
13:05:28 Memory: growth available; resource wait cleared
13:05:31 Done · request 176 · input 55,542 · cached 54,336 · deduplicated 96 · output 191 · tools 12·873d59e0 · TTFT 3.2s · 65.3 tok/s · 4.0 tok/cycle
13:05:31 Started · request 177 · input 56,476 · cached 55,520 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
13:05:34 TTFT of request 177: 2587.51 ms: own prefill 2587.22, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.289208
13:05:35 Memory: host claim needs 308.8 MiB: met, took cache 207.0 (308.8 MiB now, 0.0 later)
13:05:35 Memory: growth paused; waiting=0; suspended=0
13:05:36 Memory: growth available; resource wait cleared
13:05:48 Done · request 177 · input 56,476 · cached 55,520 · deduplicated 192 · output 789 · tools 12·873d59e0 · TTFT 2.6s · 52.8 tok/s · 3.1 tok/cycle
13:05:49 Started · request 178 · input 58,081 · cached 56,448 · reuse ended: KV matched 800 tokens past the last state · effort xhigh · thinking on
13:05:53 TTFT of request 178: 4245.48 ms: own prefill 4245.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.287624
13:06:05 Done · request 178 · input 58,081 · cached 56,448 · deduplicated 800 · output 656 · tools 12·873d59e0 · TTFT 4.2s · 54.4 tok/s · 3.2 tok/cycle
13:06:05 Started · request 179 · input 59,702 · cached 58,048 · reuse ended: KV matched 672 tokens past the last state · effort xhigh · thinking on
13:06:09 TTFT of request 179: 4308.5 ms: own prefill 4308.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.397042
13:06:12 Done · request 179 · input 59,702 · cached 58,048 · deduplicated 672 · output 137 · tools 12·873d59e0 · TTFT 4.3s · 57.1 tok/s · 3.4 tok/cycle
13:06:12 Started · request 180 · input 60,282 · cached 59,680 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
13:06:14 TTFT of request 180: 1747.39 ms: own prefill 1746.34, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.05108
13:06:14 Memory: host claim needs 32.8 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
13:06:14 Memory: growth paused; waiting=0; suspended=0
13:06:15 Memory: growth available; resource wait cleared
13:06:15 Memory: host claim needs 49.0 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
13:06:15 Memory: growth paused; waiting=0; suspended=0
13:06:16 Memory: growth available; resource wait cleared
13:06:16 Done · request 180 · input 60,282 · cached 59,680 · deduplicated 128 · output 146 · tools 12·873d59e0 · TTFT 1.7s · 60.2 tok/s · 3.7 tok/cycle
13:06:16 Started · request 181 · input 60,698 · cached 60,256 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
13:06:17 TTFT of request 181: 1337.73 ms: own prefill 1337.42, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.307959
13:06:19 Done · request 181 · input 60,698 · cached 60,256 · deduplicated 160 · output 132 · tools 12·873d59e0 · TTFT 1.3s · 63.6 tok/s · 3.7 tok/cycle
13:06:19 Started · request 182 · input 60,879 · cached 60,672 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
13:06:20 TTFT of request 182: 770.326 ms: own prefill 770.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.286
13:06:33 Done · request 182 · input 60,879 · cached 60,672 · deduplicated 128 · output 611 · tools 12·873d59e0 · TTFT 0.8s · 46.4 tok/s · 2.7 tok/cycle
