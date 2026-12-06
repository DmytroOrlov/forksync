% splash serve --model ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M --language-only --port 8002 --max-memory 35.0G
Splash model ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M is already installed in /Users/do/Library/Application Support/Splash/models/.selections/8663c754e56866e62063eb08586bec46bd7b65926018db133f781dc4ea4e5278
23:26:04 Loading · ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M
23:26:08 Chat template · patched to render later system messages in place (the original template rejects them), declares later tools with the top-level tools, generation prompt 5-7 tokens
23:26:15 Weights loaded in 10.03 s.
23:26:15 Decode cycles verify the rows of the step their measured costs choose (--verify-rows auto): greedy and seeded outputs can differ from run to run.
23:26:15 SSD cache: up to 3.8 GiB of temporary files in /var/folders/yg/jt10cw_114z0fdrh_bmbzlsh0000gn/T/ (a quarter of the 15.3 GiB its volume has beyond the 10.0 GiB it keeps free); KV pages of 416 KiB and states of 33 MiB, a state's write staging through 33 MiB of the memory plan, held while the cache takes writes; --max-cache-disk 0 turns it off.
23:26:15 Table per_layer_token_embd.weight streams from its file: 27465 MiB stay on the SSD; row cache of 2097152 rows in 237 MiB, the most --ple-memory auto takes: the rows of every id a 128K-token prompt stages; 32 readers.
23:26:15 Routed experts load with their layers: memory holds their 24608 MiB (--expert-memory auto).
23:26:15 Memory runs 1 request at a time of the 4 lanes (--max-concurrent-requests): beside one request of the 262144-token context the plan's 3722 MiB for states and KV hold 1 lane's state of 263 MiB, and further requests wait for a lane's memory; 2 at once take --max-memory 36091M or more, or --max-context 245745 or less.
23:26:15 Long requests keep their KV on the SSD cache: 262144 tokens of context (bound: model; window 262144, resident 262144, spilled 262144, disk 262144); hot block cache 585 MiB (floor 585 MiB); history staging in 2 buffers; SSD room for active KV 15.3 GiB.
23:26:15 Decode step costs of 1 lane as an earlier start measured them: 1:8:53.092458 2:8:63.838041 3:8:84.183833 8:8:107.511083 9:16:136.211333 16:16:164.370459
23:26:15 Decode step costs of 2 lanes as an earlier start measured them: 3:8:81.284584 8:8:116.77525 9:8:167.12575 16:8:180.4485 16:16:154.103125 17:16:192.365209 24:16:242.442917 25:16:249.814208 26:16:216.998834 32:16:227.78825
23:26:15 Decode step costs of 3 lanes as an earlier start measured them: 3:8:84.260042 8:8:110.715875 9:8:155.511625 16:8:212.182959 17:8:201.2365 24:8:223.9195 24:16:213.347041 25:16:273.6315 26:16:278.3635 32:16:297.434959 33:16:366.32275 48:16:307.362666
23:26:15 Warming up · 0 of 15 steps
23:26:22 Warming up · 1 of 15 steps
23:26:22 Warming up · 2 of 15 steps
23:26:22 Warming up · 3 of 15 steps
23:26:22 Warming up · 4 of 15 steps
23:26:22 Warming up · 5 of 15 steps
23:26:22 Warming up · 6 of 15 steps
23:26:23 Warming up · 7 of 15 steps
23:26:23 Warming up · 8 of 15 steps
23:26:23 Warming up · 9 of 15 steps
23:26:24 Warming up · 10 of 15 steps
23:26:24 Decode step costs as an earlier start measured them, checked: a step of 16 rows over 1 lane takes 108.08 132.33 187.28 ms, the table's 164.37 ms, more than a fifth above its median: measuring them again
23:26:26 Decode step costs of 1 lane measured: 1:8:55.901083 2:8:64.804417 3:8:84.770084 8:8:111.303334 9:16:135.218208 16:16:165.901292
23:26:26 Warming up · 11 of 15 steps
23:26:32 Decode step costs of 2 lanes measured: 3:8:80.49375 8:8:107.274083 9:8:134.155 16:8:168.410666 16:16:168.176125 17:16:213.209416 24:16:228.372584 25:16:244.565917 26:16:232.840958 32:16:254.80975
23:26:32 Warming up · 12 of 15 steps
23:26:41 Decode step costs of 3 lanes measured: 3:8:84.61025 8:8:110.320083 9:8:151.299459 16:8:205.645667 17:8:218.0045 24:8:226.199542 24:16:217.32725 25:16:248.165666 26:16:247.812375 32:16:256.766167 33:16:304.593417 48:16:319.72025
23:26:41 Warming up · 13 of 15 steps
23:26:53 Decode step costs of 4 lanes measured: 4:8:97.222458 8:8:119.985625 9:8:154.86475 16:8:198.509666 17:8:209.632417 24:8:239.482917 25:8:264.244959 26:8:249.232709 32:8:267.8735 32:16:274.086 33:16:315.468166 48:16:319.469667 49:16:388.199333 64:16:427.848416
23:26:53 Warming up · 14 of 15 steps
23:26:53 Warming up · 15 of 15 steps
23:26:53 Runtime precision on GPU family 9 with 20 cores: weights original, as their files store them (--weights), KV cache int8 (--kv-format), cached states int8 (--cached-states), activations auto, bf16 throughout for this model on this GPU (--activations).
23:26:53 Memory: growth paused; waiting=0; suspended=0
23:26:53 Ready · ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M · context 256K · text only · http://127.0.0.1:8002
23:26:54 Memory: growth available; resource wait cleared
23:27:11 Started · request 1 · input 6,585 · cached 0 · reuse ended: nothing matched · effort none · thinking off
23:27:37 Memory: start claim of request 2 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:27:39 TTFT of request 1: 28049.6 ms: own prefill 28047, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.612
23:27:39 Memory: growth available; waiting=1; suspended=0
23:27:39 Memory: start claim of request 2: granted
23:27:39 Started · request 2 · input 13,756 · cached 0 · reuse ended: nothing matched · effort xhigh · thinking on
23:27:40 Done · request 1 · input 6,585 · cached 0 · output 7 · TTFT 28.0s · 31.3 tok/s · 3.0 tok/cycle
23:27:40 Memory: in-service claim of request 2 needs 103.5 MiB, 13 pages: met past the host (263.7 MiB now, 0.0 later)
23:27:48 Memory: growth available; resource wait cleared
23:27:57 Memory: host claim needs 101.8 MiB: pending, took cache 0.0 (33.9 MiB now, 0.0 later)
23:27:57 Memory: growth paused; waiting=0; suspended=0
23:28:02 Memory: host claim needs 67.9 MiB: pending, took cache 0.0 (33.9 MiB now, 0.0 later)
23:28:06 Memory: growth available; resource wait cleared
23:28:15 Memory: growth paused; waiting=0; suspended=0
23:28:20 Memory: growth available; resource wait cleared
23:28:20 TTFT of request 2: 68632.8 ms: own prefill 40605.5, claim wait 2133.55, decode 176.548, other prefill 25698.2, unit wait 0, rest 19.0219
23:28:21 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
23:28:21 Memory: growth paused; waiting=0; suspended=0
23:28:23 Done · request 2 · input 13,756 · cached 0 · output 209 · tools 12·873d59e0 · TTFT 68.6s · 68.4 tok/s · 4.1 tok/cycle
23:28:23 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
23:28:23 Started · request 3 · input 19,277 · cached 13,728 · reuse ended: prompt parts from the cache at 13,728 · effort xhigh · thinking on
23:28:29 Memory: optional claim of request 3 needs 103.5 MiB, 45 pages: met past the host (0.0 MiB now, 0.0 later)
23:28:37 TTFT of request 3: 13856.2 ms: own prefill 13853, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.21817
23:28:39 Done · request 3 · input 19,277 · cached 13,728 · output 113 · tools 12·873d59e0 · TTFT 13.9s · 63.7 tok/s · 4.0 tok/cycle
23:28:39 Started · request 4 · input 20,343 · cached 19,264 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
23:28:42 TTFT of request 4: 2890.2 ms: own prefill 2889.84, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.361834
23:28:46 Done · request 4 · input 20,343 · cached 19,264 · deduplicated 96 · output 206 · tools 12·873d59e0 · TTFT 2.9s · 61.0 tok/s · 3.5 tok/cycle
23:28:46 Started · request 5 · input 35,386 · cached 20,320 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
23:28:56 Memory: optional claim of request 5 needs 103.5 MiB, 59 pages: met past the host (0.0 MiB now, 0.0 later)
23:29:17 Memory: in-service claim of request 5 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:29:24 TTFT of request 5: 38014.7 ms: own prefill 38008.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 6.34088
23:29:27 Done · request 5 · input 35,386 · cached 20,320 · deduplicated 224 · output 232 · tools 12·873d59e0 · TTFT 38.0s · 67.4 tok/s · 4.3 tok/cycle
23:29:27 Started · request 6 · input 48,969 · cached 35,360 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
23:29:38 Memory: optional claim of request 6 needs 103.5 MiB, 17 pages: met past the host (0.0 MiB now, 0.0 later)
23:30:02 TTFT of request 6: 34480.3 ms: own prefill 34473.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 6.98267
23:30:05 Memory: in-service claim of request 6 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
23:30:10 Done · request 6 · input 48,969 · cached 35,360 · deduplicated 256 · output 479 · tools 12·873d59e0 · TTFT 34.5s · 57.7 tok/s · 3.4 tok/cycle
23:30:10 Started · request 7 · input 52,587 · cached 48,960 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
23:30:20 TTFT of request 7: 9279.12 ms: own prefill 9278.62, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.499249
23:30:21 Done · request 7 · input 52,587 · cached 48,960 · deduplicated 480 · output 99 · tools 12·873d59e0 · TTFT 9.3s · 64.5 tok/s · 4.3 tok/cycle
23:30:21 Started · request 8 · input 61,380 · cached 52,576 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
23:30:32 Memory: optional claim of request 8 needs 103.5 MiB, 43 pages: met past the host (0.0 MiB now, 0.0 later)
23:30:44 TTFT of request 8: 22703.4 ms: own prefill 22700.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.05013
23:30:47 Done · request 8 · input 61,380 · cached 52,576 · deduplicated 96 · output 187 · tools 12·873d59e0 · TTFT 22.7s · 56.5 tok/s · 3.4 tok/cycle
23:30:47 Started · request 9 · input 71,859 · cached 61,344 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
23:30:58 Memory: optional claim of request 9 needs 103.5 MiB, 61 pages: met past the host (0.0 MiB now, 0.0 later)
23:31:15 TTFT of request 9: 27554.9 ms: own prefill 27551.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.60013
23:31:16 Done · request 9 · input 71,859 · cached 61,344 · deduplicated 192 · output 85 · tools 12·873d59e0 · TTFT 27.6s · 77.2 tok/s · 6.0 tok/cycle
23:31:16 Started · request 10 · input 85,500 · cached 71,840 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
23:31:16 Memory: in-service claim of request 10 needs 103.5 MiB, 8 pages: met past the host (0.0 MiB now, 0.0 later)
23:31:42 Memory: in-service claim of request 10 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:31:52 TTFT of request 10: 35663.1 ms: own prefill 35655.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 7.44079
23:31:54 Done · request 10 · input 85,500 · cached 71,840 · deduplicated 96 · output 157 · tools 12·873d59e0 · TTFT 35.7s · 73.6 tok/s · 4.5 tok/cycle
23:31:54 Started · request 11 · input 99,634 · cached 85,472 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
23:32:05 Memory: optional claim of request 11 needs 103.5 MiB, 47 pages: met past the host (0.0 MiB now, 0.0 later)
23:32:28 Memory: in-service claim of request 11 needs 103.5 MiB, 41 pages: met past the host (0.0 MiB now, 0.0 later)
23:32:32 TTFT of request 11: 37687.3 ms: own prefill 37681.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 6.11496
23:32:32 Done · request 11 · input 99,634 · cached 85,472 · deduplicated 160 · output 86 · tools 12·873d59e0 · TTFT 37.7s · 90.4 tok/s · 7.1 tok/cycle
23:32:33 Started · request 12 · input 111,185 · cached 99,616 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
23:32:51 Memory: in-service claim of request 12 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:33:04 TTFT of request 12: 31394.5 ms: own prefill 31388.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 5.71812
23:34:20 Memory: in-service claim of request 12 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
23:35:32 Done · request 12 · input 111,185 · cached 99,616 · deduplicated 96 · output 6,857 · tools 12·873d59e0 · TTFT 31.4s · 46.3 tok/s · 2.5 tok/cycle
23:35:32 Started · request 13 · input 3,131 · cached 0 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
23:35:37 Memory: start claim of request 15 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:35:37 Memory: optional claim of request 13 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:35:38 Memory: host claim needs 806.7 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:35:38 Memory: growth paused; waiting=1; suspended=0
23:35:38 Memory: start claim of request 14 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:35:38 Memory: in-service claim of request 13 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:35:38 Memory: in-service claim of request 13: granted
23:35:39 TTFT of request 13: 7145.91 ms: own prefill 7135.11, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 10.8008
23:35:39 Memory: host claim needs 575.6 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:35:39 Memory: growth paused; waiting=1; suspended=0; held=1
23:35:40 Memory: growth paused; waiting=1; suspended=0
23:35:40 Memory: host claim needs 771.3 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:35:42 Memory: host claim needs 764.2 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:35:42 Done · request 13 · input 3,131 · cached 0 · deduplicated 64 · output 171 · tools 6·8b16cef4 · TTFT 7.1s · 80.4 tok/s · 4.9 tok/cycle
23:35:42 Memory: in-service claim of request 14: granted
23:35:42 Started · request 14 · input 2,961 · cached 2,624 · reuse ended: prompt parts from the cache at 2,624 · effort xhigh · thinking on
23:35:43 TTFT of request 14: 10222.3 ms: own prefill 968.487, claim wait 3370.54, decode 0, other prefill 5857.56, unit wait 0, rest 25.7181
23:35:43 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:35:43 Memory: start claim of request 16 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:35:44 Memory: host claim needs 776.3 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:35:45 Done · request 14 · input 2,961 · cached 2,624 · output 217 · tools 6·8b16cef4 · TTFT 10.2s · 96.0 tok/s · 6.3 tok/cycle
23:35:45 Memory: in-service claim of request 16: granted
23:35:45 Started · request 16 · input 3,462 · cached 3,104 · reuse ended: prompt parts from the cache at 3,104 · effort xhigh · thinking on
23:35:46 TTFT of request 16: 4190.83 ms: own prefill 1034.12, claim wait 2248.09, decode 1.62937, other prefill 883.363, unit wait 0, rest 23.6267
23:35:46 Memory: host claim needs 820.3 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:35:47 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:35:48 Done · request 16 · input 3,462 · cached 3,104 · output 167 · tools 6·8b16cef4 · TTFT 4.2s · 82.2 tok/s · 5.3 tok/cycle
23:35:48 Memory: in-service claim of request 15: granted
23:35:48 Started · request 15 · input 119,847 · cached 111,168 · reuse ended: prompt parts from the cache at 111,168 · effort xhigh · thinking on
23:35:53 Memory: growth paused; waiting=0; suspended=0
23:36:08 Memory: start claim of request 17 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:36:10 Memory: growth paused; waiting=1; suspended=0
23:36:10 TTFT of request 15: 37438.9 ms: own prefill 21876, claim wait 5514.11, decode 4354.08, other prefill 5608.79, unit wait 0, rest 85.9774
23:36:11 Done · request 15 · input 119,847 · cached 111,168 · output 104 · tools 12·873d59e0 · TTFT 37.4s · 69.0 tok/s · 4.4 tok/cycle
23:36:11 Memory: in-service claim of request 17: granted
23:36:11 Started · request 17 · input 13,840 · cached 2,944 · reuse ended: prompt parts from the cache at 2,944 · effort xhigh · thinking on
23:36:11 Memory: in-service claim of request 17 needs 103.5 MiB, 63 pages: met past the host (0.0 MiB now, 0.0 later)
23:36:16 Memory: growth paused; waiting=0; suspended=0
23:36:16 Memory: start claim of request 19 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:36:21 Memory: host claim needs 696.8 MiB: met, took cache 724.5 (758.4 MiB now, 0.0 later)
23:36:21 Memory: growth paused; waiting=1; suspended=0
23:36:21 Memory: optional claim of request 17 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:36:23 Memory: host claim needs 234.6 MiB: met, took cache 310.5 (310.5 MiB now, 0.0 later)
23:36:23 Memory: growth available; waiting=1; suspended=0
23:36:28 Memory: host claim needs 113.8 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
23:36:33 Memory: growth available; resource wait cleared
23:36:33 Memory: in-service claim of request 17: granted
23:36:37 TTFT of request 17: 51812.9 ms: own prefill 25370, claim wait 2914.15, decode 2017.54, other prefill 21382.9, unit wait 0, rest 128.365
23:36:37 Memory: start claim of request 19: granted
23:36:37 Memory: growth paused; waiting=0; suspended=0
23:36:37 Memory: optional claim of request 19 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:36:37 Started · request 19 · input 124,466 · cached 119,840 · reuse ended: prompt parts from the cache at 119,840 · effort xhigh · thinking on
23:36:38 Done · request 17 · input 13,840 · cached 2,944 · output 141 · tools 6·8b16cef4 · TTFT 51.8s · 96.4 tok/s · 7.4 tok/cycle
23:36:49 Memory: start claim of request 20 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:36:49 Memory: in-service claim of request 19: granted
23:36:50 TTFT of request 19: 38903.4 ms: own prefill 12181.3, claim wait 12162.5, decode 1448.49, other prefill 13105, unit wait 0, rest 5.97192
23:36:50 Memory: growth paused; waiting=1; suspended=0
23:36:50 Memory: start claim of request 18 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:36:53 Done · request 19 · input 124,466 · cached 119,840 · output 138 · tools 12·873d59e0 · TTFT 38.9s · 64.5 tok/s · 4.0 tok/cycle
23:36:53 Memory: host claim needs 605.5 MiB: pending, took cache 0.0 cache 103.5 (33.9 MiB now, 103.5 later)
23:36:53 Memory: in-service claim of request 18: granted
23:36:53 Memory: growth paused; waiting=0; suspended=0
23:36:53 Memory: optional claim of request 18 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:36:53 Started · request 18 · input 22,668 · cached 3,456 · reuse ended: prompt parts from the cache at 3,456 · effort xhigh · thinking on
23:37:02 Memory: host claim needs 408.0 MiB: met, took cache 414.0 (414.0 MiB now, 0.0 later)
23:37:02 Memory: growth paused; waiting=1; suspended=0
23:37:04 Memory: host claim needs 111.3 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
23:37:08 Memory: host claim needs 242.2 MiB: met, took cache 310.5 (310.5 MiB now, 0.0 later)
23:37:08 Memory: growth available; waiting=1; suspended=0
23:37:13 Memory: optional claim of request 18: granted
23:37:13 Memory: start claim of request 20: granted
23:37:18 Memory: growth available; resource wait cleared
23:37:18 Started · request 20 · input 20,612 · cached 13,824 · reuse ended: prompt parts from the cache at 13,824 · effort xhigh · thinking on
23:37:23 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
23:37:23 Memory: growth paused; waiting=0; suspended=0
23:37:40 TTFT of request 20: 61372.4 ms: own prefill 16797.1, claim wait 17434.8, decode 2120.97, other prefill 24908.2, unit wait 0, rest 111.467
23:37:43 Done · request 20 · input 20,612 · cached 13,824 · output 89 · tools 6·8b16cef4 · TTFT 61.4s · 23.4 tok/s · 6.3 tok/cycle
23:37:48 Memory: growth available; resource wait cleared
23:37:55 Memory: start claim of request 21 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:37:56 Memory: host claim needs 449.6 MiB: met, took cache 517.5 (551.4 MiB now, 0.0 later)
23:37:56 Memory: growth paused; waiting=1; suspended=0
23:37:56 TTFT of request 18: 128153 ms: own prefill 47562.2, claim wait 2134.27, decode 3927.58, other prefill 74245.1, unit wait 0, rest 283.856
23:37:57 Memory: start claim of request 21: granted
23:37:57 Memory: start claim of request 21 needs 103.5 MiB, 3061 pages: short (0.0 MiB now, 0.0 later)
23:37:57 Memory: start claim of request 21: granted
23:37:57 Memory: growth available; resource wait cleared
23:37:57 Started · request 21 · input 132,780 · cached 124,448 · reuse ended: prompt parts from the cache at 124,448 · effort xhigh · thinking on
23:37:59 Memory: growth paused; waiting=0; suspended=0
23:38:10 Done · request 18 · input 22,668 · cached 3,456 · output 341 · tools 6·8b16cef4 · TTFT 128.2s · 23.9 tok/s · 3.7 tok/cycle
23:38:16 Memory: host claim needs 297.6 MiB: met, took cache 0.0 (297.6 MiB now, 0.0 later)
23:38:24 Memory: start claim of request 22 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:38:24 TTFT of request 21: 91615 ms: own prefill 22732.1, claim wait 1284.4, decode 5682.9, other prefill 61809.9, unit wait 0, rest 105.688
23:38:25 Memory: host claim needs 103.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:38:25 Memory: growth paused; waiting=1; suspended=0
23:38:26 Memory: host claim needs 103.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:38:27 Memory: host claim needs 103.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:38:29 Memory: host claim needs 103.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:38:30 Memory: host claim needs 103.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:38:31 Memory: host claim needs 103.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:38:32 Memory: host claim needs 103.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:38:34 Memory: host claim needs 103.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:38:35 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:36 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:37 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:38 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:40 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:41 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:42 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:44 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:45 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:46 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:47 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:48 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:49 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:50 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:52 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:53 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:54 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:56 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:57 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:38:58 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:00 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:01 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:02 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:04 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:05 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:06 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:07 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:09 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:10 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:12 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:13 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:14 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:16 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:17 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:18 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:19 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:20 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:22 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:23 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:24 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:26 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:27 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:28 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:29 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:31 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:32 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:33 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:34 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:35 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:37 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:38 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:39 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:41 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:42 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:43 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:45 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:46 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:47 Memory: host claim needs 103.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:39:48 Done · request 21 · input 132,780 · cached 124,448 · output 3,808 · tools 12·873d59e0 · TTFT 91.6s · 45.3 tok/s · 2.4 tok/cycle
23:39:48 Memory: in-service claim of request 22: granted
23:39:48 Started · request 22 · input 30,223 · cached 20,576 · reuse ended: prompt parts from the cache at 20,576 · effort xhigh · thinking on
23:39:53 Memory: growth paused; waiting=0; suspended=0
23:39:53 Memory: in-service claim of request 22 needs 103.5 MiB, 61 pages: met past the host (0.0 MiB now, 0.0 later)
23:40:12 Memory: start claim of request 24 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:40:12 TTFT of request 22: 148427 ms: own prefill 23535.5, claim wait 84167.9, decode 5339.09, other prefill 35254.6, unit wait 0, rest 129.621
23:40:12 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:12 Memory: growth paused; waiting=1; suspended=0
23:40:14 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:15 Memory: host claim needs 816.4 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:17 Done · request 22 · input 30,223 · cached 20,576 · output 274 · tools 6·8b16cef4 · TTFT 148.4s · 58.8 tok/s · 3.4 tok/cycle
23:40:17 Memory: host claim needs 774.0 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:40:17 Memory: in-service claim of request 24: granted
23:40:17 Memory: growth paused; waiting=0; suspended=0
23:40:17 Memory: optional claim of request 24 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:40:17 Started · request 24 · input 141,765 · cached 132,768 · reuse ended: prompt parts from the cache at 132,768 · effort xhigh · thinking on
23:40:17 Memory: in-service claim of request 24 needs 103.5 MiB, 35 pages: met past the host (0.0 MiB now, 0.0 later)
23:40:22 Memory: start claim of request 25 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:40:23 Memory: host claim needs 310.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:23 Memory: growth paused; waiting=1; suspended=0
23:40:28 Memory: host claim needs 310.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:28 Memory: start claim of request 23 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:40:33 Memory: host claim needs 310.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:39 Memory: host claim needs 207.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:40 Memory: in-service claim of request 24 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:40:40 Memory: in-service claim of request 24: granted
23:40:40 Memory: host claim needs 207.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:40 TTFT of request 24: 51674.8 ms: own prefill 23475.1, claim wait 4751.09, decode 0, other prefill 23302, unit wait 0, rest 146.619
23:40:42 Memory: host claim needs 207.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:40:43 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:44 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:45 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:46 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:48 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:49 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:50 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:52 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:53 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:54 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:55 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:56 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:58 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:40:59 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:01 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:02 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:04 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:05 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:06 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:07 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:09 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:10 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:11 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:13 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:14 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:15 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:17 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:19 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:20 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:21 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:23 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:24 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:25 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:26 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:28 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:29 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:30 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:32 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:33 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:34 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:36 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:37 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:38 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:39 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:40 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:42 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:43 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:44 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:45 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:46 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:48 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:49 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:50 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:52 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:53 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:55 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:56 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:57 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:41:59 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:42:00 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:42:01 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:42:03 Done · request 24 · input 141,765 · cached 132,768 · output 3,682 · tools 12·873d59e0 · TTFT 51.7s · 44.5 tok/s · 2.4 tok/cycle
23:42:03 Memory: in-service claim of request 23: granted
23:42:03 Memory: in-service claim of request 23 needs 103.5 MiB, 117 pages: met past the host (0.0 MiB now, 0.0 later)
23:42:03 Started · request 23 · input 47,679 · cached 22,656 · reuse ended: prompt parts from the cache at 22,656 · effort xhigh · thinking on
23:42:08 Memory: growth paused; waiting=0; suspended=0
23:42:13 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:42:13 Memory: growth paused; waiting=1; suspended=0; held=1
23:42:13 Memory: optional claim of request 23 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:42:18 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:42:22 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:42:27 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:42:32 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:42:37 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:42:42 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
23:42:47 Memory: host claim needs 503.1 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:42:52 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:42:58 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:42:58 Memory: growth paused; waiting=1; suspended=0
23:43:03 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:04 Memory: in-service claim of request 23 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:43:04 Memory: in-service claim of request 23: granted
23:43:04 Memory: growth paused; waiting=0; suspended=0
23:43:04 TTFT of request 23: 293848 ms: own prefill 61226.9, claim wait 94684.3, decode 88606.4, other prefill 48740, unit wait 0, rest 590.327
23:43:05 Memory: host claim needs 111.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:05 Memory: growth paused; waiting=1; suspended=0
23:43:06 Memory: host claim needs 312.7 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:06 Done · request 23 · input 47,679 · cached 22,656 · output 207 · tools 6·8b16cef4 · TTFT 293.8s · 103.2 tok/s · 7.6 tok/cycle
23:43:06 Memory: in-service claim of request 25: granted
23:43:06 Memory: in-service claim of request 25 needs 103.5 MiB, 262 pages: met past the host (0.0 MiB now, 0.0 later)
23:43:06 Started · request 25 · input 31,709 · cached 30,208 · reuse ended: prompt parts from the cache at 30,208 · effort xhigh · thinking on
23:43:06 Memory: start claim of request 26 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:43:10 TTFT of request 25: 169267 ms: own prefill 3726.41, claim wait 63306.3, decode 82512.3, other prefill 19446.6, unit wait 0, rest 275.631
23:43:10 Memory: host claim needs 431.6 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:12 Memory: host claim needs 515.7 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:13 Memory: host claim needs 828.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:14 Done · request 25 · input 31,709 · cached 30,208 · output 248 · tools 6·8b16cef4 · TTFT 169.3s · 63.6 tok/s · 3.8 tok/cycle
23:43:14 Memory: host claim needs 957.5 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:43:14 Memory: in-service claim of request 26: granted
23:43:14 Memory: in-service claim of request 26 needs 103.5 MiB, 3303 pages: met past the host (0.0 MiB now, 0.0 later)
23:43:14 Memory: growth paused; waiting=0; suspended=0
23:43:14 Memory: start claim of request 27 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:43:14 Memory: start claim of request 28 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:43:14 Memory: growth paused; waiting=1; suspended=0
23:43:15 Memory: optional claim of request 26 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:43:15 Started · request 26 · input 148,263 · cached 141,760 · reuse ended: prompt parts from the cache at 141,760 · effort xhigh · thinking on
23:43:20 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:20 Memory: in-service claim of request 26 needs 103.5 MiB, 40 pages: met past the host (0.0 MiB now, 0.0 later)
23:43:25 Memory: growth paused; waiting=0; suspended=0
23:43:30 Memory: in-service claim of request 26 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:43:30 Memory: in-service claim of request 26: granted
23:43:31 TTFT of request 26: 88372.3 ms: own prefill 16926.6, claim wait 7746.2, decode 1986.59, other prefill 61062.6, unit wait 0, rest 650.243
23:43:31 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:31 Memory: growth paused; waiting=1; suspended=0
23:43:33 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:34 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:35 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:36 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:43:38 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:43:39 Memory: host claim needs 621.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:40 Memory: host claim needs 621.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:42 Memory: host claim needs 621.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:43 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:43:45 Memory: host claim needs 621.0 MiB: pending, took cache 207.0 cache 0.0 (207.0 MiB now, 0.0 later)
23:43:46 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:47 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:49 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:50 Memory: host claim needs 414.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:43:51 Memory: host claim needs 414.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:43:52 Memory: host claim needs 310.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:54 Memory: host claim needs 310.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:55 Memory: host claim needs 310.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:43:56 Memory: host claim needs 310.5 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:43:57 Memory: host claim needs 207.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:43:59 Memory: host claim needs 207.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:00 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:44:01 Memory: host claim needs 207.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:44:02 Memory: host claim needs 207.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:03 Done · request 26 · input 148,263 · cached 141,760 · output 1,505 · tools 12·873d59e0 · TTFT 88.4s · 47.0 tok/s · 2.5 tok/cycle
23:44:04 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 cache 0.0 (137.4 MiB now, 0.0 later)
23:44:04 Memory: in-service claim of request 28: granted
23:44:04 Memory: in-service claim of request 28 needs 103.5 MiB, 245 pages: met past the host (0.0 MiB now, 0.0 later)
23:44:04 Memory: growth paused; waiting=0; suspended=0
23:44:04 Memory: optional claim of request 28 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:44:04 Started · request 28 · input 36,771 · cached 31,680 · reuse ended: prompt parts from the cache at 31,680 · effort xhigh · thinking on
23:44:04 Memory: in-service claim of request 28 needs 103.5 MiB, 53 pages: met past the host (0.0 MiB now, 0.0 later)
23:44:13 Memory: in-service claim of request 28 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:44:13 Memory: in-service claim of request 28: granted
23:44:16 TTFT of request 28: 61761.3 ms: own prefill 12322.6, claim wait 38658.3, decode 0, other prefill 10636.8, unit wait 0, rest 143.652
23:44:17 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:17 Memory: growth paused; waiting=1; suspended=0
23:44:18 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:19 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:20 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:22 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
23:44:23 Memory: host claim needs 666.2 MiB: pending, took cache 310.5 cache 0.0 (310.5 MiB now, 0.0 later)
23:44:24 Memory: growth available; waiting=1; suspended=0
23:44:24 Done · request 28 · input 36,771 · cached 31,680 · output 447 · tools 6·8b16cef4 · TTFT 61.8s · 58.8 tok/s · 3.3 tok/cycle
23:44:24 Memory: in-service claim of request 27: granted
23:44:24 Memory: start claim of request 30 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:44:24 Started · request 27 · input 55,611 · cached 47,648 · reuse ended: prompt parts from the cache at 47,648 · effort xhigh · thinking on
23:44:29 Memory: growth paused; waiting=0; suspended=0
23:44:34 Memory: host claim needs 713.1 MiB: pending, took cache 0.0 cache 0.0 cache 0.0 (67.9 MiB now, 0.0 later)
23:44:34 Memory: growth paused; waiting=1; suspended=0
23:44:34 Memory: optional claim of request 27 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:44:37 Memory: host claim needs 716.7 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:42 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:43 Memory: in-service claim of request 27 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:44:43 Memory: in-service claim of request 27: granted
23:44:43 TTFT of request 27: 96993.4 ms: own prefill 19576.2, claim wait 7672.57, decode 35703.7, other prefill 32950.1, unit wait 0, rest 1090.82
23:44:44 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:44 Done · request 27 · input 55,611 · cached 47,648 · output 78 · tools 6·8b16cef4 · TTFT 97.0s · 80.6 tok/s · 5.9 tok/cycle
23:44:44 Memory: in-service claim of request 30: granted
23:44:44 Started · request 30 · input 38,178 · cached 36,736 · reuse ended: prompt parts from the cache at 36,736 · effort xhigh · thinking on
23:44:48 TTFT of request 30: 24256.1 ms: own prefill 3612.8, claim wait 15713.8, decode 0, other prefill 4912.32, unit wait 0, rest 17.1244
23:44:48 Memory: growth paused; waiting=0; suspended=0
23:44:48 Memory: start claim of request 29 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:44:48 Memory: host claim needs 931.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:48 Memory: growth paused; waiting=1; suspended=0
23:44:50 Memory: host claim needs 925.7 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:51 Memory: host claim needs 931.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:53 Memory: host claim needs 750.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:44:54 Memory: host claim needs 915.0 MiB: pending, took cache 414.0 cache 103.5 (414.0 MiB now, 103.5 later)
23:44:54 Done · request 30 · input 38,178 · cached 36,736 · output 376 · tools 6·8b16cef4 · TTFT 24.3s · 60.8 tok/s · 3.5 tok/cycle
23:44:54 Memory: in-service claim of request 29: granted
23:44:54 Memory: in-service claim of request 29 needs 103.5 MiB, 3377 pages: met past the host (0.0 MiB now, 0.0 later)
23:44:54 Memory: start claim of request 32 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:44:55 Memory: optional claim of request 29 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:44:55 Started · request 29 · input 153,652 · cached 148,256 · reuse ended: prompt parts from the cache at 148,256 · effort xhigh · thinking on
23:45:00 Memory: host claim needs 551.4 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:45:03 Memory: host claim needs 517.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:08 Memory: growth paused; waiting=0; suspended=0
23:45:08 Memory: in-service claim of request 29 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:45:08 Memory: in-service claim of request 29: granted
23:45:09 TTFT of request 29: 64779.1 ms: own prefill 13814.2, claim wait 6334.56, decode 8410.07, other prefill 35427.8, unit wait 0, rest 792.475
23:45:09 Memory: host claim needs 517.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:09 Memory: growth paused; waiting=1; suspended=0
23:45:10 Memory: host claim needs 517.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:11 Done · request 29 · input 153,652 · cached 148,256 · output 141 · tools 12·873d59e0 · TTFT 64.8s · 59.4 tok/s · 3.8 tok/cycle
23:45:11 Memory: in-service claim of request 32: granted
23:45:11 Started · request 32 · input 41,110 · cached 38,144 · reuse ended: prompt parts from the cache at 38,144 · effort xhigh · thinking on
23:45:16 Memory: growth paused; waiting=0; suspended=0
23:45:16 Memory: start claim of request 33 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:45:18 TTFT of request 32: 24022.2 ms: own prefill 7416.16, claim wait 11375.2, decode 0, other prefill 5189.35, unit wait 0, rest 41.5328
23:45:18 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:18 Memory: growth paused; waiting=1; suspended=0
23:45:19 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:21 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:22 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:23 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:24 Done · request 32 · input 41,110 · cached 38,144 · output 323 · tools 6·8b16cef4 · TTFT 24.0s · 53.8 tok/s · 3.0 tok/cycle
23:45:24 Memory: in-service claim of request 33: granted
23:45:24 Memory: start claim of request 31 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:45:24 Started · request 33 · input 160,607 · cached 153,632 · reuse ended: prompt parts from the cache at 153,632 · effort xhigh · thinking on
23:45:30 Memory: growth paused; waiting=0; suspended=0
23:45:35 Memory: host claim needs 447.9 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:45:35 Memory: growth paused; waiting=1; suspended=0
23:45:40 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:40 Memory: in-service claim of request 33 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:45:42 TTFT of request 33: 31214.2 ms: own prefill 17892.4, claim wait 8367.19, decode 0, other prefill 4893.72, unit wait 0, rest 60.9145
23:45:42 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:44 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:45 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:46 Memory: host claim needs 414.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:45:47 Done · request 33 · input 160,607 · cached 153,632 · output 267 · tools 12·873d59e0 · TTFT 31.2s · 57.7 tok/s · 3.4 tok/cycle
23:45:47 Memory: in-service claim of request 31: granted
23:45:47 Memory: in-service claim of request 31 needs 103.5 MiB, 1290 pages: met past the host (0.0 MiB now, 0.0 later)
23:45:47 Memory: growth paused; waiting=0; suspended=0
23:45:47 Memory: start claim of request 34 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:45:47 Memory: start claim of request 35 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:45:47 Started · request 31 · input 63,993 · cached 55,584 · reuse ended: prompt parts from the cache at 55,584 · effort xhigh · thinking on
23:45:57 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:45:57 Memory: growth paused; waiting=1; suspended=0; held=1
23:45:57 Memory: optional claim of request 31 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:46:02 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:07 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:08 Memory: in-service claim of request 31 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:46:08 Memory: in-service claim of request 31: granted
23:46:08 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:08 Memory: growth paused; waiting=1; suspended=0
23:46:08 TTFT of request 31: 83794.1 ms: own prefill 20908.5, claim wait 17431.7, decode 14350.2, other prefill 29971, unit wait 0, rest 1132.66
23:46:08 Memory: growth paused; waiting=1; suspended=0; held=1
23:46:09 Memory: growth paused; waiting=1; suspended=0
23:46:10 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:11 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:12 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:13 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:14 Done · request 31 · input 63,993 · cached 55,584 · output 259 · tools 6·8b16cef4 · TTFT 83.8s · 45.1 tok/s · 2.9 tok/cycle
23:46:14 Memory: in-service claim of request 35: granted
23:46:14 Started · request 35 · input 161,192 · cached 160,576 · reuse ended: prompt parts from the cache at 160,576 · effort xhigh · thinking on
23:46:16 TTFT of request 35: 28841.5 ms: own prefill 1930.55, claim wait 21956.2, decode 0, other prefill 4935.83, unit wait 0, rest 18.9188
23:46:16 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:16 Memory: start claim of request 37 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:46:17 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:46:18 Memory: host claim needs 931.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:20 Memory: host claim needs 931.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:21 Memory: host claim needs 931.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:22 Memory: host claim needs 931.5 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:46:23 Memory: host claim needs 828.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:25 Memory: host claim needs 828.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:46:26 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:27 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:28 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:29 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:30 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:32 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:33 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:34 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:35 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:36 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:37 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:39 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:40 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:41 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:43 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:44 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:45 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:47 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:48 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:49 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:51 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:52 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:53 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:54 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:55 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:57 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:46:59 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:00 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:01 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:02 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:04 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:05 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:06 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:07 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:08 Memory: host claim needs 828.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:10 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:11 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:12 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:14 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:15 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:16 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:17 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:19 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:20 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:21 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:23 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:24 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:25 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:26 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:27 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:29 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:30 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:31 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:32 Memory: host claim needs 724.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:33 Done · request 35 · input 161,192 · cached 160,576 · output 3,893 · tools 12·873d59e0 · TTFT 28.8s · 50.4 tok/s · 2.9 tok/cycle
23:47:33 Memory: in-service claim of request 37: granted
23:47:33 Started · request 37 · input 64,961 · cached 63,968 · reuse ended: prompt parts from the cache at 63,968 · effort xhigh · thinking on
23:47:36 TTFT of request 37: 81763 ms: own prefill 2881.09, claim wait 77290.5, decode 1.51783, other prefill 1551.53, unit wait 0, rest 38.3952
23:47:36 Memory: growth paused; waiting=0; suspended=0
23:47:37 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:47:37 Memory: growth paused; waiting=1; suspended=0
23:47:38 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:47:39 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:47:39 Done · request 37 · input 64,961 · cached 63,968 · output 206 · tools 6·8b16cef4 · TTFT 81.8s · 65.3 tok/s · 3.9 tok/cycle
23:47:39 Memory: in-service claim of request 34: granted
23:47:39 Memory: in-service claim of request 34 needs 103.5 MiB, 689 pages: met past the host (0.0 MiB now, 0.0 later)
23:47:39 Started · request 34 · input 42,277 · cached 41,088 · reuse ended: prompt parts from the cache at 41,088 · effort xhigh · thinking on
23:47:39 Memory: start claim of request 36 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:47:43 TTFT of request 34: 138271 ms: own prefill 3323.54, claim wait 5303.66, decode 87064.6, other prefill 41473.7, unit wait 0, rest 1105.31
23:47:43 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:47:43 Memory: start claim of request 38 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:47:44 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:47:45 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
23:47:46 Done · request 34 · input 42,277 · cached 41,088 · output 223 · tools 6·8b16cef4 · TTFT 138.3s · 73.1 tok/s · 4.8 tok/cycle
23:47:46 Memory: in-service claim of request 38: granted
23:47:46 Memory: in-service claim of request 38 needs 103.5 MiB, 787 pages: met past the host (0.0 MiB now, 0.0 later)
23:47:46 Started · request 38 · input 66,577 · cached 64,928 · reuse ended: prompt parts from the cache at 64,928 · effort xhigh · thinking on
23:47:46 Memory: start claim of request 39 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:47:50 TTFT of request 38: 10536.4 ms: own prefill 4224.3, claim wait 3026.87, decode 2.46712, other prefill 3142.79, unit wait 0, rest 139.942
23:47:50 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:47:52 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:47:53 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:47:53 Done · request 38 · input 66,577 · cached 64,928 · output 213 · tools 6·8b16cef4 · TTFT 10.5s · 70.7 tok/s · 4.3 tok/cycle
23:47:53 Memory: in-service claim of request 39: granted
23:47:53 Started · request 39 · input 43,502 · cached 42,272 · reuse ended: prompt parts from the cache at 42,272 · effort xhigh · thinking on
23:47:57 TTFT of request 39: 10622.7 ms: own prefill 3382.81, claim wait 7186.93, decode 0, other prefill 38.3511, unit wait 0, rest 14.6157
23:47:57 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:47:58 Memory: host claim needs 1024.0 MiB: pending, took cache 414.0 cache 0.0 (414.0 MiB now, 0.0 later)
23:47:59 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:00 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:48:00 Done · request 39 · input 43,502 · cached 42,272 · output 239 · tools 6·8b16cef4 · TTFT 10.6s · 60.7 tok/s · 3.9 tok/cycle
23:48:00 Memory: in-service claim of request 36: granted
23:48:00 Memory: in-service claim of request 36 needs 103.5 MiB, 1759 pages: met past the host (0.0 MiB now, 0.0 later)
23:48:01 Memory: growth paused; waiting=0; suspended=0
23:48:01 Memory: start claim of request 41 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:48:01 Started · request 36 · input 167,197 · cached 160,576 · reuse ended: prompt parts from the cache at 160,576 · effort xhigh · thinking on
23:48:01 Memory: in-service claim of request 36 needs 103.5 MiB, 31 pages: met past the host (0.0 MiB now, 0.0 later)
23:48:12 Memory: host claim needs 758.4 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:48:12 Memory: growth paused; waiting=1; suspended=0
23:48:17 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:19 Memory: in-service claim of request 36 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:48:19 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:19 TTFT of request 36: 151967 ms: own prefill 18247.6, claim wait 10540.5, decode 91433, other prefill 30144, unit wait 0, rest 1601.53
23:48:20 Memory: host claim needs 724.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:21 Done · request 36 · input 167,197 · cached 160,576 · output 157 · tools 12·873d59e0 · TTFT 152.0s · 79.2 tok/s · 5.7 tok/cycle
23:48:21 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:48:21 Memory: in-service claim of request 41: granted
23:48:21 Memory: growth paused; waiting=0; suspended=0
23:48:21 Memory: optional claim of request 41 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:48:21 Started · request 41 · input 44,888 · cached 43,488 · reuse ended: prompt parts from the cache at 43,488 · effort xhigh · thinking on
23:48:21 Memory: in-service claim of request 41 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:48:21 Memory: in-service claim of request 41: granted
23:48:25 TTFT of request 41: 24254.5 ms: own prefill 3757.63, claim wait 14867.2, decode 0, other prefill 5565.59, unit wait 0, rest 64.1025
23:48:25 Memory: start claim of request 42 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:48:25 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:25 Memory: growth paused; waiting=1; suspended=0
23:48:26 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:28 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:29 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:48:30 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:31 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:33 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:34 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:48:36 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:37 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:39 Memory: host claim needs 1024.0 MiB: pending, took cache 621.0 cache 0.0 (621.0 MiB now, 0.0 later)
23:48:40 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:41 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:42 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:44 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:45 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:46 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:48 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:49 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:50 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:51 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:48:52 Done · request 41 · input 44,888 · cached 43,488 · output 1,554 · tools 6·8b16cef4 · TTFT 24.3s · 56.2 tok/s · 3.3 tok/cycle
23:48:53 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 cache 0.0 (137.4 MiB now, 0.0 later)
23:48:53 Memory: in-service claim of request 42: granted
23:48:53 Memory: in-service claim of request 42 needs 103.5 MiB, 1504 pages: met past the host (0.0 MiB now, 0.0 later)
23:48:53 Memory: growth paused; waiting=0; suspended=0
23:48:53 Memory: start claim of request 43 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:48:53 Memory: optional claim of request 42 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:48:53 Started · request 42 · input 169,401 · cached 167,168 · reuse ended: prompt parts from the cache at 167,168 · effort xhigh · thinking on
23:48:53 Memory: in-service claim of request 42 needs 103.5 MiB, 32 pages: met past the host (0.0 MiB now, 0.0 later)
23:48:58 Memory: host claim needs 517.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:48:58 Memory: growth paused; waiting=1; suspended=0
23:48:58 Memory: in-service claim of request 42 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:48:58 Memory: in-service claim of request 42: granted
23:48:59 TTFT of request 42: 37740.1 ms: own prefill 6229.36, claim wait 27694.4, decode 2.46171, other prefill 3527.97, unit wait 0, rest 285.945
23:48:59 Memory: start claim of request 40 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:48:59 Memory: host claim needs 517.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:00 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:49:02 Done · request 42 · input 169,401 · cached 167,168 · output 192 · tools 12·873d59e0 · TTFT 37.7s · 68.9 tok/s · 4.5 tok/cycle
23:49:02 Memory: in-service claim of request 40: granted
23:49:02 Memory: in-service claim of request 40 needs 103.5 MiB, 1646 pages: met past the host (0.0 MiB now, 0.0 later)
23:49:02 Memory: growth paused; waiting=0; suspended=0
23:49:02 Started · request 40 · input 74,221 · cached 66,560 · reuse ended: prompt parts from the cache at 66,560 · effort xhigh · thinking on
23:49:13 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:49:13 Memory: growth paused; waiting=1; suspended=0
23:49:13 Memory: in-service claim of request 40 needs 103.5 MiB, 6 pages: met past the host (0.0 MiB now, 0.0 later)
23:49:18 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:22 Memory: in-service claim of request 40 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
23:49:22 Memory: host claim needs 1024.0 MiB: pending, took cache 517.5 cache 0.0 (517.5 MiB now, 0.0 later)
23:49:22 TTFT of request 40: 88921.9 ms: own prefill 19934.1, claim wait 2822.37, decode 33191.4, other prefill 31552.7, unit wait 0, rest 1421.27
23:49:23 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:24 Done · request 40 · input 74,221 · cached 66,560 · output 97 · tools 6·8b16cef4 · TTFT 88.9s · 67.6 tok/s · 4.4 tok/cycle
23:49:24 Memory: in-service claim of request 43: granted
23:49:24 Started · request 43 · input 46,977 · cached 44,864 · reuse ended: prompt parts from the cache at 44,864 · effort xhigh · thinking on
23:49:24 Memory: in-service claim of request 43 needs 103.5 MiB, 40 pages: met past the host (0.0 MiB now, 0.0 later)
23:49:29 Memory: growth paused; waiting=0; suspended=0
23:49:29 Memory: start claim of request 45 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:49:29 TTFT of request 43: 36488.7 ms: own prefill 5583.37, claim wait 22445, decode 2755.18, other prefill 5371.15, unit wait 0, rest 334.05
23:49:29 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:29 Memory: growth paused; waiting=1; suspended=0; held=1
23:49:29 Memory: growth paused; waiting=1; suspended=0
23:49:30 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:32 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:33 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:34 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:49:35 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:49:37 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:38 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:39 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:49:41 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:49:42 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:43 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:45 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:49:46 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:49:47 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:49 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:50 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:51 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:49:52 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:49:54 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:55 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:49:56 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:49:58 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:49:59 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:01 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:02 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:03 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:50:04 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:05 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:06 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:08 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:50:09 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:11 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:12 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:13 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:14 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 0.0 (103.5 MiB now, 0.0 later)
23:50:15 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:16 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:17 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:19 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 cache 621.0 (724.5 MiB now, 0.0 later)
23:50:19 Memory: growth paused; waiting=1; suspended=0; held=1
23:50:20 Memory: host claim needs 621.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:21 Memory: host claim needs 621.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:50:22 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:23 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:24 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:26 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:27 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:28 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:29 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:30 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:32 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:33 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:35 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:36 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:37 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:38 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:39 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:41 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:42 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:44 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:45 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:46 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:48 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:49 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:50 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:51 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:53 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:54 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:55 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:57 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:58 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:50:59 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:01 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:02 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:03 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:05 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:06 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:07 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:09 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:10 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:12 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:13 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:14 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:15 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:17 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:18 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:19 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:20 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:21 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:23 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:24 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:25 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:26 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:28 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:29 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:30 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:31 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:33 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:34 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:35 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:37 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:38 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:39 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:40 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:42 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:43 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:44 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:45 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:47 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:48 Memory: host claim needs 407.3 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:49 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:51 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:52 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:53 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:55 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:56 Memory: host claim needs 621.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:57 Memory: host claim needs 609.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:51:58 Memory: host claim needs 495.4 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:00 Memory: host claim needs 369.6 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:01 Memory: host claim needs 378.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:02 Memory: host claim needs 247.1 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:02 Memory: growth available; waiting=1; suspended=0; held=1
23:52:03 Memory: growth paused; waiting=1; suspended=0; held=1
23:52:03 Memory: host claim needs 221.3 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:03 Memory: growth available; waiting=1; suspended=0; held=1
23:52:04 Memory: growth paused; waiting=1; suspended=0; held=1
23:52:04 Memory: growth available; waiting=1; suspended=0; held=1
23:52:05 Memory: host claim needs 548.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:05 Memory: growth paused; waiting=1; suspended=0; held=1
23:52:06 Memory: host claim needs 244.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:06 Memory: growth available; waiting=1; suspended=0; held=1
23:52:07 Memory: host claim needs 219.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:08 Memory: growth paused; waiting=1; suspended=0; held=1
23:52:09 Memory: host claim needs 510.7 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:10 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:11 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:13 Memory: host claim needs 156.6 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:13 Memory: growth available; waiting=1; suspended=0; held=1
23:52:14 Memory: host claim needs 472.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:14 Memory: growth paused; waiting=1; suspended=0; held=1
23:52:15 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:16 Memory: host claim needs 372.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:17 Memory: growth available; waiting=1; suspended=0; held=1
23:52:17 Memory: host claim needs 227.7 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:19 Memory: host claim needs 53.9 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:19 Memory: growth paused; waiting=1; suspended=0; held=1
23:52:20 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:21 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:23 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:24 Memory: host claim needs 406.2 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:26 Memory: host claim needs 460.1 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:27 Memory: host claim needs 343.9 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:28 Memory: host claim needs 435.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:29 Memory: host claim needs 454.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:31 Memory: host claim needs 390.7 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:32 Memory: host claim needs 403.2 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:34 Memory: host claim needs 219.2 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:34 Memory: growth available; waiting=1; suspended=0; held=1
23:52:34 Memory: growth paused; waiting=1; suspended=0; held=1
23:52:35 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:36 Memory: host claim needs 264.7 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:38 Memory: host claim needs 404.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:39 Memory: host claim needs 431.9 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:40 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:42 Memory: host claim needs 255.2 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:42 Memory: growth available; waiting=1; suspended=0; held=1
23:52:43 Memory: host claim needs 489.6 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:43 Memory: growth paused; waiting=1; suspended=0; held=1
23:52:44 Memory: host claim needs 495.3 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:45 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:47 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:48 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:49 Memory: host claim needs 517.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:50 Memory: host claim needs 382.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:51 Memory: host claim needs 422.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:53 Memory: host claim needs 436.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:54 Memory: host claim needs 425.7 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:56 Memory: host claim needs 414.4 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:57 Memory: host claim needs 341.3 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:58 Memory: host claim needs 396.7 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:52:59 Memory: host claim needs 510.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:53:00 Memory: host claim needs 510.2 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:53:02 Done · request 43 · input 46,977 · cached 44,864 · output 13,966 · tools 6·8b16cef4 · TTFT 36.5s · 65.7 tok/s · 4.1 tok/cycle
23:53:02 Memory: in-service claim of request 45: granted
23:53:02 Memory: in-service claim of request 45 needs 103.5 MiB, 557 pages: met past the host (0.0 MiB now, 0.0 later)
23:53:02 Memory: growth available; resource wait cleared
23:53:02 Started · request 45 · input 74,643 · cached 74,208 · reuse ended: prompt parts from the cache at 74,208 · effort xhigh · thinking on
23:53:02 Memory: start claim of request 44 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:53:03 TTFT of request 45: 219639 ms: own prefill 1348.95, claim wait 213070, decode 0, other prefill 5097.55, unit wait 0, rest 122.219
23:53:03 Memory: host claim needs 688.9 MiB: pending, took cache 103.5 cache 0.0 cache 0.0 (171.4 MiB now, 0.0 later)
23:53:03 Memory: growth paused; waiting=1; suspended=0
23:53:04 Memory: host claim needs 517.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:53:06 Memory: host claim needs 517.5 MiB: pending, took cache 207.0 cache 0.0 (207.0 MiB now, 0.0 later)
23:53:07 Memory: host claim needs 310.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
23:53:08 Memory: host claim needs 310.5 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:53:08 Done · request 45 · input 74,643 · cached 74,208 · output 315 · tools 6·8b16cef4 · TTFT 219.6s · 61.2 tok/s · 3.6 tok/cycle
23:53:08 Memory: in-service claim of request 44: granted
23:53:08 Started · request 44 · input 174,119 · cached 0 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
23:53:13 Memory: growth available; resource wait cleared
23:53:13 Memory: start claim of request 46 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:53:18 Memory: host claim needs 592.0 MiB: pending, took cache 310.5 cache 0.0 cache 0.0 (344.4 MiB now, 0.0 later)
23:53:18 Memory: growth paused; waiting=1; suspended=0
23:53:22 Memory: host claim needs 755.2 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
23:53:26 Memory: host claim needs 229.9 MiB: met, took cache 310.5 (310.5 MiB now, 0.0 later)
23:53:26 Memory: growth available; waiting=1; suspended=0
23:53:31 Memory: host claim needs 277.2 MiB: pending, took cache 0.0 cache 103.5 (33.9 MiB now, 103.5 later)
23:53:31 Memory: growth paused; waiting=1; suspended=0
23:53:35 Memory: host claim needs 264.3 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:53:37 Memory: host claim needs 50.3 MiB: pending, took cache 0.0 cache 103.5 (33.9 MiB now, 103.5 later)
23:53:37 Memory: growth available; waiting=1; suspended=0
23:53:42 Memory: host claim needs 301.9 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
23:53:42 Memory: growth paused; waiting=1; suspended=0
23:53:47 Memory: growth available; waiting=1; suspended=0
23:53:47 Memory: start claim of request 46: granted
23:53:52 Memory: growth available; resource wait cleared
23:53:52 Started · request 46 · input 77,837 · cached 74,624 · reuse ended: prompt parts from the cache at 74,624 · effort xhigh · thinking on
23:53:52 Memory: in-service claim of request 46 needs 162.5 MiB: met past the host (0.0 MiB now, 0.0 later)
23:53:52 Memory: growth paused; waiting=0; suspended=0
23:53:53 Warning · Metal created pipeline paged_kv_stage_layer while serving, in 211.993 ms: no warmup of the start created it
23:54:01 TTFT of request 46: 51856.7 ms: own prefill 8842.12, claim wait 33924.2, decode 0, other prefill 9086.8, unit wait 0, rest 3.57158
23:54:01 Memory: host claim needs 162.5 MiB: met, took kv_staging unit 162.5 (162.5 MiB now, 0.0 later)
23:54:01 Memory: in-service claim of request 46 needs 585.0 MiB: met past the host (0.0 MiB now, 0.0 later)
23:54:01 Warning · Metal created pipeline attention_q8_sparse_located_kv2_g12_vt while serving, in 229.43 ms: no warmup of the start created it
23:54:09 Memory: optional claim of request 44 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:54:15 Done · request 46 · input 77,837 · cached 74,624 · output 253 · tools 6·8b16cef4 · TTFT 51.9s · 17.5 tok/s · 3.8 tok/cycle
23:54:15 Memory: host claim needs 848.7 MiB: met, took hot_kv unit 585.0 (848.7 MiB now, 0.0 later)
23:54:20 Memory: start claim of request 47 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:54:21 Memory: host claim needs 477.9 MiB: met, took cache 444.0 (477.9 MiB now, 0.0 later)
23:54:21 Memory: growth paused; waiting=1; suspended=0
23:54:32 Memory: optional claim of request 44: granted
23:54:32 Memory: growth available; waiting=1; suspended=0
23:54:32 Memory: start claim of request 47: granted
23:54:37 Memory: growth paused; waiting=0; suspended=0
23:54:37 Started · request 47 · input 81,011 · cached 77,824 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
23:54:37 Memory: in-service claim of request 47 needs 103.5 MiB, 97 pages: met past the host (0.0 MiB now, 0.0 later)
23:54:37 Memory: in-service claim of request 47 needs 162.5 MiB: met past the host (0.0 MiB now, 0.0 later)
23:54:45 TTFT of request 47: 29913.3 ms: own prefill 8564.58, claim wait 11510.1, decode 0, other prefill 9835.34, unit wait 0, rest 3.24233
23:54:45 Memory: host claim needs 162.5 MiB: met, took kv_staging unit 162.5 (162.5 MiB now, 0.0 later)
23:54:45 Memory: in-service claim of request 47 needs 585.0 MiB: met past the host (0.0 MiB now, 0.0 later)
23:54:53 Memory: optional claim of request 44 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:54:58 Done · request 47 · input 81,011 · cached 77,824 · output 249 · tools 6·8b16cef4 · TTFT 29.9s · 18.8 tok/s · 3.8 tok/cycle
23:55:03 Memory: host claim needs 85.8 MiB: met, took hot_kv unit 97.5 (131.4 MiB now, 0.0 later)
23:55:03 Memory: start claim of request 48 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:55:06 Memory: optional claim of request 44: granted
23:55:06 Memory: host claim needs 236.4 MiB: met, took cache 60.0 hot_kv unit 195.0 (255.0 MiB now, 0.0 later)
23:55:06 Memory: growth available; waiting=1; suspended=0
23:55:11 Memory: start claim of request 48: granted
23:55:16 Memory: host claim needs 304.7 MiB: met, took hot_kv unit 292.5 (326.4 MiB now, 0.0 later)
23:55:16 Memory: growth paused; waiting=0; suspended=0
23:55:16 Started · request 48 · input 86,258 · cached 80,992 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
23:55:16 Memory: in-service claim of request 48 needs 178.8 MiB: met past the host (0.0 MiB now, 0.0 later)
23:55:30 TTFT of request 48: 31892.1 ms: own prefill 13997.8, claim wait 7807.56, decode 0, other prefill 10078.2, unit wait 0, rest 8.52104
23:55:30 Memory: host claim needs 178.8 MiB: met, took kv_staging unit 178.8 (178.8 MiB now, 0.0 later)
23:55:30 Memory: in-service claim of request 48 needs 585.0 MiB: met past the host (0.0 MiB now, 0.0 later)
23:55:33 Memory: in-service claim of request 44 needs 103.5 MiB, 7 pages: met past the host (0.0 MiB now, 0.0 later)
23:55:46 Memory: optional claim of request 44 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:56:05 Memory: in-service claim of request 44 needs 103.5 MiB, 4 pages: met past the host (0.0 MiB now, 0.0 later)
23:56:31 Done · request 48 · input 86,258 · cached 80,992 · output 996 · tools 6·8b16cef4 · TTFT 31.9s · 16.3 tok/s · 3.0 tok/cycle
23:56:36 Memory: optional claim of request 44: granted
23:56:36 Memory: host claim needs 345.5 MiB: met, took hot_kv unit 390.0 (390.0 MiB now, 0.0 later)
23:56:36 Memory: start claim of request 49 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:56:41 Memory: host claim needs 288.9 MiB: met, took cache 60.0 hot_kv unit 195.0 cache 0.0 (288.9 MiB now, 0.0 later)
23:56:41 Memory: growth paused; waiting=1; suspended=0
23:56:47 Memory: growth available; waiting=1; suspended=0
23:56:47 Memory: start claim of request 49: granted
23:56:47 Memory: start claim of request 49 needs 6.0 MiB, 1607 pages: short (0.0 MiB now, 0.0 later)
23:56:52 Memory: growth paused; waiting=1; suspended=0
23:56:52 Memory: start claim of request 49 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
23:56:57 Memory: host claim needs 51.9 MiB: met, took cache 18.0 cache 0.0 (51.9 MiB now, 0.0 later)
23:56:57 Memory: growth available; waiting=1; suspended=0
23:57:07 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
23:57:18 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
23:57:18 Memory: growth paused; waiting=1; suspended=0
23:57:18 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:57:28 Memory: optional claim of request 44 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
23:57:39 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:58:00 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:58:22 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:58:43 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:59:05 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:59:26 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
23:59:47 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:00:08 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:00:30 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:00:51 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:01:13 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:01:35 Memory: in-service claim of request 44 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:01:40 Memory: growth paused; waiting=0; suspended=0
00:01:40 Memory: in-service claim of request 44 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
00:01:40 Memory: in-service claim of request 44: granted
00:01:41 TTFT of request 44: 758571 ms: own prefill 481246, claim wait 6454.36, decode 243773, other prefill 25539.5, unit wait 0, rest 1557.79
00:01:41 Memory: growth paused; waiting=1; suspended=0
00:01:42 Done · request 44 · input 174,119 · cached 0 · deduplicated 64 · output 104 · tools 12·873d59e0 · TTFT 758.6s · 63.2 tok/s · 4.2 tok/cycle
00:01:42 Memory: in-service claim of request 49: granted
00:01:42 Memory: in-service claim of request 49 needs 103.5 MiB, 2505 pages: met past the host (0.0 MiB now, 0.0 later)
00:01:42 Memory: in-service claim of request 49: granted
00:01:42 Memory: growth paused; waiting=0; suspended=0
00:01:43 Started · request 49 · input 88,565 · cached 86,240 · reuse ended: prompt parts from the cache at 86,240 · effort xhigh · thinking on
00:01:48 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
00:01:48 Memory: start claim of request 50 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:01:49 TTFT of request 49: 317735 ms: own prefill 6251.42, claim wait 300565, decode 0, other prefill 10442.3, unit wait 0, rest 476.179
00:01:49 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
00:01:49 Memory: growth paused; waiting=1; suspended=0
00:01:55 Done · request 49 · input 88,565 · cached 86,240 · output 350 · tools 6·8b16cef4 · TTFT 317.7s · 60.0 tok/s · 3.6 tok/cycle
00:01:55 Memory: in-service claim of request 50: granted
00:01:55 Started · request 50 · input 190,807 · cached 0 · reuse ended: KV matched 1,600 tokens past the last state · effort xhigh · thinking on
00:01:59 Memory: growth paused; waiting=0; suspended=0
00:01:59 Memory: start claim of request 51 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:01:59 Memory: optional claim of request 50 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:02:04 Memory: growth paused; waiting=1; suspended=0
00:02:09 Memory: host claim needs 74.1 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
00:02:12 Memory: host claim needs 213.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:02:18 Memory: growth available; waiting=1; suspended=0
00:02:18 Memory: start claim of request 51: granted
00:02:18 Memory: optional claim of request 50: granted
00:02:23 Memory: growth paused; waiting=0; suspended=0
00:02:23 Started · request 51 · input 91,311 · cached 88,544 · reuse ended: prompt parts from the cache at 88,544 · effort xhigh · thinking on
00:02:23 Memory: in-service claim of request 51 needs 195.0 MiB: met past the host (0.0 MiB now, 0.0 later)
00:02:31 TTFT of request 51: 36471.9 ms: own prefill 8246.05, claim wait 19102.3, decode 0, other prefill 9118.31, unit wait 0, rest 5.24046
00:02:31 Memory: host claim needs 195.0 MiB: met, took kv_staging unit 195.0 (195.0 MiB now, 0.0 later)
00:02:31 Memory: in-service claim of request 51 needs 585.0 MiB: met past the host (0.0 MiB now, 0.0 later)
00:02:42 Done · request 51 · input 91,311 · cached 88,544 · output 182 · tools 6·8b16cef4 · TTFT 36.5s · 17.3 tok/s · 2.9 tok/cycle
00:02:47 Memory: host claim needs 585.0 MiB: met, took hot_kv unit 585.0 (585.0 MiB now, 0.0 later)
00:02:47 Memory: start claim of request 52 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:02:52 Memory: host claim needs 470.7 MiB: met, took cache 523.5 (523.5 MiB now, 0.0 later)
00:02:52 Memory: growth paused; waiting=1; suspended=0
00:02:55 Memory: growth available; waiting=1; suspended=0
00:02:55 Memory: start claim of request 52: granted
00:03:00 Memory: growth available; resource wait cleared
00:03:00 Started · request 52 · input 95,083 · cached 91,296 · reuse ended: prompt parts from the cache at 91,296 · effort xhigh · thinking on
00:03:01 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
00:03:01 Memory: growth paused; waiting=0; suspended=0
00:03:04 Memory: growth available; resource wait cleared
00:03:04 Memory: growth paused; waiting=0; suspended=0
00:03:06 Memory: growth available; resource wait cleared
00:03:06 Memory: growth paused; waiting=0; suspended=0
00:03:08 Memory: growth available; resource wait cleared
00:03:08 Memory: growth paused; waiting=0; suspended=0
00:03:10 TTFT of request 52: 27948.3 ms: own prefill 9972.6, claim wait 8131.97, decode 0, other prefill 9837.57, unit wait 0, rest 6.178
00:03:10 Memory: growth available; resource wait cleared
00:03:10 Memory: in-service claim of request 52 needs 585.0 MiB: met past the host (0.0 MiB now, 0.0 later)
00:03:12 Memory: growth paused; waiting=0; suspended=0
00:03:14 Memory: in-service claim of request 50 needs 103.5 MiB, 14 pages: met past the host (0.0 MiB now, 0.0 later)
00:03:33 Done · request 52 · input 95,083 · cached 91,296 · output 363 · tools 6·8b16cef4 · TTFT 27.9s · 15.6 tok/s · 3.1 tok/cycle
00:03:35 Memory: host claim needs 769.1 MiB: met, took hot_kv unit 585.0 (848.7 MiB now, 0.0 later)
00:03:35 Memory: start claim of request 53 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:03:40 Memory: growth available; waiting=1; suspended=0
00:03:40 Memory: start claim of request 53: granted
00:03:40 Started · request 53 · input 96,707 · cached 95,072 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
00:03:41 Memory: growth available; resource wait cleared
00:03:41 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
00:03:41 Memory: growth paused; waiting=0; suspended=0
00:03:45 TTFT of request 53: 11593.2 ms: own prefill 5291.52, claim wait 5106.38, decode 0, other prefill 1186.05, unit wait 0, rest 9.27979
00:03:45 Memory: host claim needs 195.0 MiB: met, took kv_staging unit 195.0 (195.0 MiB now, 0.0 later)
00:03:45 Memory: in-service claim of request 53 needs 585.0 MiB: met past the host (0.0 MiB now, 0.0 later)
00:04:05 Done · request 53 · input 96,707 · cached 95,072 · deduplicated 352 · output 373 · tools 6·8b16cef4 · TTFT 11.6s · 18.9 tok/s · 3.7 tok/cycle
00:04:08 Memory: host claim needs 549.1 MiB: met, took hot_kv unit 292.5 (556.2 MiB now, 0.0 later)
00:04:08 Memory: start claim of request 54 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:04:08 Memory: in-service claim of request 50 needs 103.5 MiB, 25 pages: met past the host (0.0 MiB now, 0.0 later)
00:04:13 Memory: host claim needs 318.7 MiB: met, took hot_kv unit 292.5 cache 0.0 (326.4 MiB now, 0.0 later)
00:04:13 Memory: growth paused; waiting=1; suspended=0
00:04:18 Memory: host claim needs 230.9 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
00:04:18 Memory: growth available; waiting=1; suspended=0
00:04:23 Memory: host claim needs 320.4 MiB: pending, took cache 0.0 cache 42.0 cache 103.5 (75.9 MiB now, 103.5 later)
00:04:23 Memory: growth paused; waiting=1; suspended=0
00:04:23 Memory: optional claim of request 50 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:04:28 Memory: growth available; waiting=1; suspended=0
00:04:28 Memory: start claim of request 54: granted
00:04:34 Memory: growth paused; waiting=0; suspended=0
00:04:34 Memory: optional claim of request 54 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:04:34 Started · request 54 · input 99,490 · cached 96,672 · reuse ended: prompt parts from the cache at 96,672 · effort xhigh · thinking on
00:04:34 Memory: in-service claim of request 54 needs 211.2 MiB: met past the host (0.0 MiB now, 0.0 later)
00:04:34 Memory: in-service claim of request 54: granted
00:04:34 Memory: in-service claim of request 54 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
00:04:42 TTFT of request 54: 37138 ms: own prefill 8543.61, claim wait 20397.7, decode 0, other prefill 8187.33, unit wait 0, rest 9.346
00:04:42 Memory: host claim needs 211.2 MiB: met, took kv_staging unit 211.2 (211.2 MiB now, 0.0 later)
00:04:42 Memory: in-service claim of request 54 needs 585.0 MiB: met past the host (0.0 MiB now, 0.0 later)
00:05:02 Done · request 54 · input 99,490 · cached 96,672 · output 343 · tools 6·8b16cef4 · TTFT 37.1s · 17.4 tok/s · 3.6 tok/cycle
00:05:02 Memory: optional claim of request 50: granted
00:05:07 Memory: host claim needs 585.0 MiB: met, took hot_kv unit 585.0 (585.0 MiB now, 0.0 later)
00:05:07 Memory: start claim of request 55 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:05:12 Memory: host claim needs 398.4 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
00:05:12 Memory: growth paused; waiting=1; suspended=0
00:05:12 Memory: in-service claim of request 50 needs 103.5 MiB, 22 pages: met past the host (0.0 MiB now, 0.0 later)
00:05:12 Memory: optional claim of request 50 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:05:16 Memory: host claim needs 468.0 MiB: met, took cache 261.0 cache 207.0 (468.0 MiB now, 0.0 later)
00:05:21 Memory: growth available; waiting=1; suspended=0
00:05:21 Memory: optional claim of request 50: granted
00:05:26 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
00:05:26 Memory: growth paused; waiting=1; suspended=0
00:05:37 Memory: optional claim of request 50 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:05:37 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:05:58 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:06:20 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:06:41 Memory: growth paused; waiting=0; suspended=0
00:06:41 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:07:03 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:07:26 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:07:48 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:08:09 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:08:31 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:08:52 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:09:14 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:09:36 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:09:58 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:10:21 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:10:43 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:11:05 Memory: in-service claim of request 50 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:11:12 Memory: in-service claim of request 50 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
00:11:12 Memory: in-service claim of request 50: granted
00:11:12 Memory: growth paused; waiting=1; suspended=0
00:11:12 TTFT of request 50: 569457 ms: own prefill 521217, claim wait 6758.77, decode 25448.9, other prefill 15283.4, unit wait 0, rest 749.373
00:11:14 Done · request 50 · input 190,807 · cached 0 · deduplicated 1,600 · output 98 · tools 12·873d59e0 · TTFT 569.5s · 52.8 tok/s · 3.1 tok/cycle
00:11:14 Memory: in-service claim of request 55: granted
00:11:14 Started · request 55 · input 103,014 · cached 0 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
00:11:18 Memory: growth paused; waiting=0; suspended=0
00:11:18 Memory: optional claim of request 55 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:11:20 Memory: growth paused; waiting=1; suspended=0
00:11:23 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:11:42 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:12:02 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:12:22 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:12:42 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:13:01 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:13:21 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:13:41 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:01 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:21 Memory: in-service claim of request 55 needs 103.5 MiB, 11 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:26 Memory: in-service claim of request 55 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:32 Memory: in-service claim of request 55 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:37 Memory: in-service claim of request 55 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:42 Memory: in-service claim of request 55 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:48 Memory: in-service claim of request 55 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:53 Memory: start claim of request 56 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:14:53 Memory: in-service claim of request 55 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:14:58 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:14:58 Memory: in-service claim of request 55 needs 103.5 MiB, 60 pages: met past the host (0.0 MiB now, 0.0 later)
00:15:03 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:03 Memory: in-service claim of request 55 needs 103.5 MiB, 61 pages: met past the host (0.0 MiB now, 0.0 later)
00:15:08 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:08 Memory: in-service claim of request 55 needs 103.5 MiB, 61 pages: met past the host (0.0 MiB now, 0.0 later)
00:15:08 Memory: growth paused; waiting=0; suspended=0
00:15:13 Memory: in-service claim of request 55 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:15:19 Memory: in-service claim of request 55 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:15:24 Memory: in-service claim of request 55 needs 103.5 MiB, 19 pages: met past the host (0.0 MiB now, 0.0 later)
00:15:26 Memory: in-service claim of request 55 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
00:15:26 Memory: in-service claim of request 55: granted
00:15:26 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:26 Memory: growth paused; waiting=1; suspended=0
00:15:26 Memory: in-service claim of request 55 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
00:15:26 TTFT of request 55: 624373 ms: own prefill 250607, claim wait 93550.5, decode 0, other prefill 279922, unit wait 0, rest 294.25
00:15:27 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:29 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:29 Done · request 55 · input 103,014 · cached 0 · deduplicated 64 · output 206 · tools 6·8b16cef4 · TTFT 624.4s · 63.7 tok/s · 3.8 tok/cycle
00:15:29 Memory: in-service claim of request 56: granted
00:15:29 Memory: in-service claim of request 56 needs 103.5 MiB, 737 pages: met past the host (0.0 MiB now, 0.0 later)
00:15:30 Memory: optional claim of request 57 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:15:30 Started · request 57 · input 106,424 · cached 103,008 · reuse ended: prompt parts from the cache at 103,008 · effort xhigh · thinking on
00:15:35 Memory: growth paused; waiting=0; suspended=0
00:15:35 Memory: start claim of request 56 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:15:35 Memory: in-service claim of request 57 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
00:15:35 Memory: in-service claim of request 57: granted
00:15:38 TTFT of request 57: 8697.94 ms: own prefill 8670.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 27.7453
00:15:38 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:38 Memory: growth paused; waiting=1; suspended=0
00:15:39 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:41 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:42 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:43 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:44 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:15:46 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:15:47 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:15:48 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:15:49 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:15:50 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:15:51 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
00:15:53 Memory: host claim needs 828.0 MiB: met, took cache 828.0 (828.0 MiB now, 0.0 later)
00:16:38 Thermal state: nominal → fair
00:17:13 Done · request 57 · input 106,424 · cached 103,008 · output 5,059 · tools 6·8b16cef4 · TTFT 8.7s · 53.4 tok/s · 3.0 tok/cycle
00:17:13 Memory: in-service claim of request 56: granted
00:17:13 Started · request 56 · input 199,209 · cached 0 · reuse ended: KV matched 7,584 tokens past the last state · effort xhigh · thinking on
00:17:17 Memory: growth paused; waiting=0; suspended=0
00:17:17 Memory: start claim of request 58 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
00:17:17 Memory: optional claim of request 56 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:17:22 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:17:22 Memory: growth paused; waiting=1; suspended=0
00:17:27 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 cache 0.0 (33.9 MiB now, 0.0 later)
00:17:30 Memory: host claim needs 974.8 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:17:32 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:17:37 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:17:41 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:17:46 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:17:51 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:17:56 Memory: host claim needs 990.1 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:18:01 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:18:06 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:18:11 Memory: host claim needs 1024.0 MiB: pending, took cache 103.5 (0.0 MiB now, 103.5 later)
00:18:16 Memory: host claim needs 865.3 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:18:21 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:18:26 Memory: host claim needs 1024.0 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:18:31 Memory: host claim needs 1024.0 MiB: pending, took (0.0 MiB now, 0.0 later)
00:18:36 Memory: host claim needs 931.5 MiB: pending, took cache 0.0 (0.0 MiB now, 0.0 later)
00:18:42 Memory: host claim needs 931.5 MiB: met, took cache 724.5 cache 207.0 (931.5 MiB now, 0.0 later)
00:18:47 Memory: growth available; waiting=1; suspended=0
00:18:47 Memory: optional claim of request 56: granted
00:18:52 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
00:18:57 Memory: growth paused; waiting=1; suspended=0
00:19:02 Memory: optional claim of request 56 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:19:07 Memory: growth available; waiting=1; suspended=0
00:19:07 Memory: optional claim of request 56: granted
00:19:13 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
00:19:13 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:19:23 Memory: optional claim of request 56 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:19:23 Memory: growth paused; waiting=1; suspended=0
00:19:33 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:19:54 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:20:15 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:20:36 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:20:57 Memory: growth paused; waiting=0; suspended=0
00:20:57 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:21:19 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:21:41 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:22:02 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:22:23 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:22:45 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:23:06 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:23:28 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:23:49 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:24:11 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:24:33 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:24:55 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:25:17 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:25:39 Memory: in-service claim of request 56 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:25:44 Memory: in-service claim of request 56 needs 33.9 MiB, 1 state buffers: met past the host (0.0 MiB now, 0.0 later)
00:25:44 Memory: in-service claim of request 56: granted
00:25:46 TTFT of request 56: 872246 ms: own prefill 512815, claim wait 49852.6, decode 69108.4, other prefill 238601, unit wait 0, rest 1868.3
00:25:46 Memory: growth paused; waiting=1; suspended=0
00:25:52 Done · request 56 · input 199,209 · cached 0 · deduplicated 4,096 · output 331 · tools 12·873d59e0 · TTFT 872.2s · 58.2 tok/s · 3.4 tok/cycle
00:25:52 Memory: in-service claim of request 58: granted
00:25:52 Started · request 58 · input 112,032 · cached 0 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
00:25:56 Memory: growth paused; waiting=0; suspended=0
00:25:56 Memory: optional claim of request 58 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
00:25:58 Memory: growth paused; waiting=1; suspended=0
00:26:06 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1068.9 MiB now, 0.0 later)
00:26:06 Memory: state_staging gave back 33.9 MiB above its cap
00:26:11 Memory: host claim needs 476.2 MiB: met, took cache 517.5 (517.5 MiB now, 0.0 later)
00:26:11 Memory: growth paused; waiting=0; suspended=0
00:26:20 Memory: host claim needs 185.0 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
00:26:35 Memory: host claim needs 29.0 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
00:26:50 Memory: host claim needs 135.6 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
00:26:55 Memory: growth available; resource wait cleared
00:26:55 Memory: optional claim of request 58: granted
00:27:11 Memory: growth paused; waiting=0; suspended=0
00:27:16 Memory: growth available; resource wait cleared
00:27:21 Thermal state: fair → nominal
00:27:31 Memory: growth paused; waiting=0; suspended=0
00:27:52 Memory: in-service claim of request 58 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:28:13 Memory: in-service claim of request 58 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:28:33 Memory: in-service claim of request 58 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:28:55 Memory: in-service claim of request 58 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:29:16 Memory: in-service claim of request 58 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:29:37 Memory: in-service claim of request 58 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:29:58 Memory: in-service claim of request 58 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:30:20 Memory: in-service claim of request 58 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:30:34 Thermal state: nominal → fair
00:30:34 Memory: growth paused; waiting=1; suspended=0
00:30:34 TTFT of request 58: 801174 ms: own prefill 282514, claim wait 214574, decode 5665.95, other prefill 298118, unit wait 0, rest 301.947
00:31:15 Memory: in-service claim of request 58 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
00:33:17 Memory: in-service claim of request 58 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
00:34:06 Thermal state: fair → nominal
00:34:46 Started · request 59 · input 201,208 · cached 0 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
00:34:46 Done · request 58 · input 112,032 · cached 0 · deduplicated 64 · output 16,072 · tools 6·8b16cef4 · TTFT 801.2s · 64.0 tok/s · 4.0 tok/cycle
00:34:50 Memory: host claim needs 103.5 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
00:34:50 Memory: growth paused; waiting=0; suspended=0
00:34:55 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
00:35:00 Memory: host claim needs 74.9 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
00:35:13 Memory: host claim needs 17.4 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
00:35:44 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:36:04 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:36:25 Thermal state: nominal → fair
00:36:25 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:36:45 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:37:06 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:37:26 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:37:46 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:37:56 Thermal state: fair → nominal
00:38:06 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:38:26 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:38:46 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:39:07 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:39:29 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:39:50 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:40:06 Thermal state: nominal → fair
00:40:12 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:40:33 Memory: in-service claim of request 59 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
00:49:48 Started · request 65 · input 55,981 · cached 53,120 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
00:49:55 TTFT of request 65: 7308.54 ms: own prefill 7308.01, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.534792
00:50:09 Done · request 65 · input 55,981 · cached 53,120 · deduplicated 128 · output 720 · tools 12·873d59e0 · TTFT 7.3s · 53.2 tok/s · 2.9 tok/cycle
00:50:09 Started · request 66 · input 56,978 · cached 55,968 · reuse ended: KV matched 704 tokens past the last state · effort xhigh · thinking on
00:50:11 TTFT of request 66: 2645.29 ms: own prefill 2644.93, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.354291
00:50:17 Done · request 66 · input 56,978 · cached 55,968 · deduplicated 352 · output 250 · tools 12·873d59e0 · TTFT 2.6s · 48.9 tok/s · 2.6 tok/cycle
00:50:17 Started · request 67 · input 59,030 · cached 56,960 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
00:50:17 Memory: in-service claim of request 67 needs 103.5 MiB, 60 pages: met past the host (0.0 MiB now, 0.0 later)
00:50:22 TTFT of request 67: 5292.17 ms: own prefill 5291.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.611542
00:50:26 Done · request 67 · input 59,030 · cached 56,960 · deduplicated 256 · output 259 · tools 12·873d59e0 · TTFT 5.3s · 70.1 tok/s · 4.0 tok/cycle
00:50:26 Started · request 68 · input 60,190 · cached 59,008 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
00:50:29 TTFT of request 68: 3126.85 ms: own prefill 3126.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.486541
00:50:42 Done · request 68 · input 60,190 · cached 59,008 · deduplicated 256 · output 649 · tools 12·873d59e0 · TTFT 3.1s · 48.3 tok/s · 2.8 tok/cycle
00:50:42 Started · request 69 · input 64,067 · cached 60,160 · reuse ended: KV matched 672 tokens past the last state · effort xhigh · thinking on
00:50:53 TTFT of request 69: 10122.5 ms: own prefill 10121.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.700833
00:50:53 Thermal state: nominal → fair
00:50:54 Done · request 69 · input 64,067 · cached 60,160 · deduplicated 672 · output 99 · tools 12·873d59e0 · TTFT 10.1s · 70.6 tok/s · 4.8 tok/cycle
00:50:54 Started · request 70 · input 65,582 · cached 64,032 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
00:50:54 Memory: in-service claim of request 70 needs 103.5 MiB, 5 pages: met past the host (0.0 MiB now, 0.0 later)
00:50:58 TTFT of request 70: 4043.33 ms: own prefill 4042.98, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.35525
00:51:01 Done · request 70 · input 65,582 · cached 64,032 · deduplicated 128 · output 168 · tools 12·873d59e0 · TTFT 4.0s · 48.8 tok/s · 3.0 tok/cycle
00:51:02 Started · request 71 · input 67,938 · cached 65,568 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
00:51:08 TTFT of request 71: 6355.95 ms: own prefill 6355.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.576458
00:51:10 Done · request 71 · input 67,938 · cached 65,568 · deduplicated 160 · output 121 · tools 12·873d59e0 · TTFT 6.4s · 61.4 tok/s · 3.9 tok/cycle
00:51:10 Started · request 72 · input 71,295 · cached 67,904 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking00:52:01 Started · request 76 · input 85,536 · cached 82,464 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
00:52:09 TTFT of request 76: 7997.48 ms: own prefill 7996.59, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.891208
00:52:11 Done · request 76 · input 85,536 · cached 82,464 · deduplicated 256 · output 95 · tools 12·873d59e0 · TTFT 8.0s · 65.9 tok/s · 4.5 tok00:51:22 Started · request 73 · input 74,310 · cached 71,264 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
00:51:27 Memory: in-service claim of request 73 needs 103.5 MiB, 18 pages: met past the host (0.0 MiB now, 0.0 later)
00:51:30 TTFT of request 73: 8004.86 ms: own prefill 8004.21, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.652959
00:51:32 Done · request 73 · input 74,310 · cached 71,264 · deduplicated 224 · output 109 · tools 12·873d59e0 · TTFT 8.0s · 73.3 tok/s · 5.1 tok/cycle
00:51:32 Started · request 74 · input 78,729 · cached 74,304 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
00:51:43 TTFT of request 74: 11679.1 ms: own prefill 11678, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.09858
00:51:47 Done · request 74 · input 78,729 · cached 74,304 · deduplicated 96 · output 224 · tools 12·873d59e0 · TTFT 11.7s · 56.8 tok/s · 3.3 tok/cycle
00:51:47 Started · request 75 · input 82,472 · cached 78,720 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
00:51:53 Memory: in-service claim of request 75 needs 103.5 MiB, 17 pages: met past the host (0.0 MiB now, 0.0 later)
00:51:57 TTFT of request 75: 9780.01 ms: own prefill 9779.39, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.616084
00:52:01 Done · request 75 · input 82,472 · cached 78,720 · deduplicated 224 · output 278 · tools 12·873d59e0 · TTFT 9.8s · 70.5 tok/s · 4.2 tok/cycle
00:52:01 Started · request 76 · input 85,536 · cached 82,464 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
00:52:09 TTFT of request 76: 7997.48 ms: own prefill 7996.59, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.891208
00:52:11 Done · request 76 · input 85,536 · cached 82,464 · deduplicated 256 · output 95 · tools 12·873d59e0 · TTFT 8.0s · 65.9 tok/s · 4.5 tok/cycle
00:52:11 Started · request 77 · input 88,870 · cached 85,504 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
00:52:19 TTFT of request 77: 8837.5 ms: own prefill 8836.78, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.722333
00:52:23 Done · request 77 · input 88,870 · cached 85,504 · deduplicated 96 · output 229 · tools 12·873d59e0 · TTFT 8.8s · 66.2 tok/s · 3.8 tok/cycle
00:52:23 Started · request 78 · input 93,174 · cached 88,864 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
00:52:23 Memory: in-service claim of request 78 needs 103.5 MiB, 32 pages: met past the host (0.0 MiB now, 0.0 later)
00:52:36 TTFT of request 78: 13569 ms: own prefill 13567.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.34658
00:52:38 Done · request 78 · input 93,174 · cached 88,864 · deduplicated 224 · output 108 · tools 12·873d59e0 · TTFT 13.6s · 73.1 tok/s · 4.9 tok/cycle
00:52:38 Started · request 79 · input 96,188 · cached 93,152 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
00:52:46 TTFT of request 79: 8082.45 ms: own prefill 8081.36, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.09296
A"00:53:02 Done · request 79 · input 96,188 · cached 93,152 · deduplicated 128 · output 791 · tools 12·873d59e0 · TTFT 8.1s · 51.0 tok/s · 2.9 tok/cycle
00:53:02 Started · request 80 · input 99,775 · cached 96,160 · reuse ended: KV matched 800 tokens past the last state · effort xhigh · thinking on
00:53:07 Memory: in-service claim of request 80 needs 103.5 MiB, 45 pages: met past the host (0.0 MiB now, 0.0 later)
00:53:11 TTFT of request 80: 9683.22 ms: own prefill 9682.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.734916
00:53:13 Done · request 80 · input 99,775 · cached 96,160 · deduplicated 96 · output 117 · tools 12·873d59e0 · TTFT 9.7s · 60.7 tok/s · 4.0 tok/cycle
00:53:13 Started · request 81 · input 102,562 · cached 99,744 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
00:53:21 TTFT of request 81: 7683.44 ms: own prefill 7682.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.009
00:53:23 Done · request 81 · input 102,562 · cached 99,744 · deduplicated 128 · output 125 · tools 12·873d59e0 · TTFT 7.7s · 64.0 tok/s · 4.2 tok/cycle
00:53:23 Started · request 82 · input 107,504 · cached 102,528 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
00:53:29 Memory: in-service claim of request 82 needs 103.5 MiB, 4 pages: met past the host (0.0 MiB now, 0.0 later)
00:53:37 TTFT of request 82: 13571.8 ms: own prefill 13568, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 3.77946
00:53:41 Done · request 82 · input 107,504 · cached 102,528 · deduplicated 128 · output 195 · tools 12·873d59e0 · TTFT 13.6s · 47.0 tok/s · 2.6 tok/cycle
00:53:41 Started · request 83 · input 109,242 · cached 107,488 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
00:53:46 TTFT of request 83: 4679.47 ms: own prefill 4678.48, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.988125
00:53:49 Done · request 83 · input 109,242 · cached 107,488 · deduplicated 192 · output 159 · tools 12·873d59e0 · TTFT 4.7s · 57.4 tok/s · 3.7 tok/cycle
00:53:49 Started · request 84 · input 112,160 · cached 109,216 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
00:53:57 TTFT of request 84: 7959.41 ms: own prefill 7958.21, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.19717
00:53:59 Done · request 84 · input 112,160 · cached 109,216 · deduplicated 160 · output 183 · tools 12·873d59e0 · TTFT 8.0s · 71.6 tok/s · 5.0 tok/cycle
00:53:59 Started · request 85 · input 115,621 · cached 112,128 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
00:54:05 Memory: in-service claim of request 85 needs 103.5 MiB, 29 pages: met past the host (0.0 MiB now, 0.0 later)
00:54:08 TTFT of request 85: 9273.32 ms: own prefill 9272.52, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.800584
00:55:01 Done · request 85 · input 115,621 · cached 112,128 · deduplicated 192 · output 2,373 · tools 12·873d59e0 · TTFT 9.3s · 45.1 tok/s · 2.4 tok/cycle
00:55:01 Started · request 86 · input 118,948 · cached 115,616 · reuse ended: KV matched 2,368 tokens past the last state · effort xhigh · thinking on
00:55:10 TTFT of request 86: 8751.33 ms: own prefill 8750.66, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.675125
00:55:11 Done · request 86 · input 118,948 · cached 115,616 · deduplicated 2,368 · output 75 · tools 12·873d59e0 · TTFT 8.8s · 51.8 tok/s · 3.1 tok/cycle
00:55:12 Started · request 87 · input 119,073 · cached 118,912 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
00:55:12 TTFT of request 87: 714.921 ms: own prefill 714.553, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.36825
00:55:13 Done · request 87 · input 119,073 · cached 118,912 · deduplicated 96 · output 77 · tools 12·873d59e0 · TTFT 0.7s · 82.6 tok/s · 5.8 tok/cycle
00:55:13 Started · request 88 · input 121,020 · cached 119,040 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
00:55:19 TTFT of request 88: 5383.41 ms: own prefill 5382.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.846667
00:55:20 Done · request 88 · input 121,020 · cached 119,040 · deduplicated 96 · output 83 · tools 12·873d59e0 · TTFT 5.4s · 69.4 tok/s · 5.1 tok/cycle
00:55:20 Started · request 89 · input 122,226 · cached 120,992 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
00:55:23 TTFT of request 89: 3302.29 ms: own prefill 3301.86, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.432583
00:55:37 Memory: in-service claim of request 89 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
00:57:03 Done · request 89 · input 122,226 · cached 120,992 · deduplicated 96 · output 4,164 · tools 12·873d59e0 · TTFT 3.3s · 41.8 tok/s · 2.2 tok/cycle
00:57:03 Started · request 90 · input 127,328 · cached 122,208 · reuse ended: KV matched 3,776 tokens past the last state · effort xhigh · thinking on
00:57:16 TTFT of request 90: 12766.1 ms: own prefill 12765.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.708042
00:57:43 Memory: growth available; resource wait cleared
00:57:44 Memory: growth paused; waiting=0; suspended=0
00:57:45 Memory: growth available; resource wait cleared
00:57:46 Memory: growth paused; waiting=0; suspended=0
00:57:47 Memory: host claim needs 33.9 MiB: met, took cache in use 0.0 (33.9 MiB now, 0.0 later)
00:57:51 Memory: growth available; resource wait cleared
00:57:53 Memory: growth paused; waiting=0; suspended=0
error: native transport stopped after an engine failure (metal_execution_failed: Metal backend is unhealthy: Metal command 33887 failed: Insufficient Memory (00000008:kIOGPUCommandBufferCallbackErrorOutOfMemory) (host steps: 1 of 1 ran; the longest worked 0.003 s, step 1; the longest pickup 0.000 s, step 1))
error: the Metal backend is unhealthy; exiting without teardown
00:57:54 Engine failed · Metal backend is unhealthy: Metal command 33887 failed: Insufficient Memory (00000008:kIOGPUCommandBufferCallbackErrorOutOfMemory) (host steps: 1 of 1 ran; the longest worked 0.003 s, step 1; the longest pickup 0.000 s, step 1)
00:57:54 Error · request 90 · runtime_unavailable
00:58:06 Waiting for sufficient available memory to start; the macOS reserve remains protected...
00:58:30 Weights loaded in 9.78 s.
00:58:30 Decode cycles verify the rows of the step their measured costs choose (--verify-rows auto): greedy and seeded outputs can differ from run to run.
00:58:30 SSD cache: up to 0.0 GiB of temporary files in /var/folders/yg/jt10cw_114z0fdrh_bmbzlsh0000gn/T/ (a quarter of the 0.0 GiB its volume has beyond the 10.0 GiB it keeps free); KV pages of 416 KiB and states of 33 MiB, a state's write staging through 33 MiB of the memory plan, held while the cache takes writes; --max-cache-disk 0 turns it off.
00:58:30 Table per_layer_token_embd.weight streams from its file: 27465 MiB stay on the SSD; row cache of 2097152 rows in 237 MiB, the most --ple-memory auto takes: the rows of every id a 128K-token prompt stages; 32 readers.
00:58:30 Routed experts load with their layers: memory holds their 24608 MiB (--expert-memory auto).
00:58:30 Memory runs 1 request at a time of the 4 lanes (--max-concurrent-requests): beside one request of the 262144-token context the plan's 3722 MiB for states and KV hold 1 lane's state of 263 MiB, and further requests wait for a lane's memory; 2 at once take --max-memory 36091M or more, or --max-context 245745 or less.
00:58:30 Long requests keep their KV on the SSD cache: 262144 tokens of context (bound: model; window 262144, resident 262144, spilled 262144, disk 262144); hot block cache 585 MiB (floor 585 MiB); history staging in 2 buffers; SSD room for active KV 0.0 GiB.
00:58:30 Decode step costs of 1 lane as an earlier start measured them: 1:8:55.901083 2:8:64.804417 3:8:84.770084 8:8:111.303334 9:16:135.218208 16:16:165.901292
00:58:30 Decode step costs of 2 lanes as an earlier start measured them: 3:8:80.49375 8:8:107.274083 9:8:134.155 16:8:168.410666 16:16:168.176125 17:16:213.209416 24:16:228.372584 25:16:244.565917 26:16:232.840958 32:16:254.80975
00:58:30 Decode step costs of 3 lanes as an earlier start measured them: 3:8:84.61025 8:8:110.320083 9:8:151.299459 16:8:205.645667 17:8:218.0045 24:8:226.199542 24:16:217.32725 25:16:248.165666 26:16:247.812375 32:16:256.766167 33:16:304.593417 48:16:319.72025
00:58:30 Decode step costs of 4 lanes as an earlier start measured them: 4:8:97.222458 8:8:119.985625 9:8:154.86475 16:8:198.509666 17:8:209.632417 24:8:239.482917 25:8:264.244959 26:8:249.232709 32:8:267.8735 32:16:274.086 33:16:315.468166 48:16:319.469667 49:16:388.199333 64:16:427.848416
00:58:36 Decode step costs as an earlier start measured them, checked: a step of 16 rows over 1 lane takes 76.91 78.57 83.46 ms, the table's 165.90 ms, more than a fifth above its median: measuring them again
00:58:37 Decode step costs of 1 lane measured: 1:8:33.358042 2:8:37.279458 3:8:43.140666 8:8:52.87125 9:16:68.57025 16:16:80.184125
00:58:40 Decode step costs of 2 lanes measured: 3:8:48.229209 8:8:59.366209 9:8:72.611167 16:8:83.790959 16:16:84.73425 17:16:101.421209 24:16:114.318375 25:16:121.825417 26:16:123.672708 32:16:134.953625
00:58:45 Decode step costs of 3 lanes measured: 3:8:53.858958 8:8:63.965 9:8:78.897 16:8:93.741583 17:8:103.083375 24:8:116.866208 24:16:120.187292 25:16:130.837375 26:16:127.980541 32:16:139.230667 33:16:167.696167 48:16:188.456792
00:58:51 Decode step costs of 4 lanes measured: 4:8:60.067 8:8:67.533542 9:8:80.718667 16:8:97.992458 17:8:106.416375 24:8:119.872791 25:8:136.944458 26:8:136.746917 32:8:147.551125 32:16:143.292792 33:16:171.37475 48:16:186.477375 49:16:227.854625 64:16:245.055
00:58:52 Runtime precision on GPU family 9 with 20 cores: weights original, as their files store them (--weights), KV cache int8 (--kv-format), cached states int8 (--cached-states), activations auto, bf16 throughout for this model on this GPU (--activations).
00:58:52 Memory: state_staging gave back 33.9 MiB above its cap
00:58:52 Engine restarted
00:59:13 Started · request 91 · input 127,328 · cached 0 · reuse ended: nothing matched · effort xhigh · thinking on
01:04:22 TTFT of request 91: 308159 ms: own prefill 308139, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 20.3003
01:04:37 Done · request 91 · input 127,328 · cached 0 · output 746 · tools 12·873d59e0 · TTFT 308.2s · 48.5 tok/s · 2.8 tok/cycle
01:04:37 Started · request 92 · input 128,927 · cached 127,296 · reuse ended: KV matched 768 tokens past the last state · effort xhigh · thinking on
01:04:41 TTFT of request 92: 4196.39 ms: own prefill 4195.74, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.648167
01:04:44 Done · request 92 · input 128,927 · cached 127,296 · deduplicated 768 · output 161 · tools 12·873d59e0 · TTFT 4.2s · 66.7 tok/s · 4.1 tok/cycle
01:04:44 Started · request 93 · input 129,236 · cached 128,896 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:04:45 TTFT of request 93: 1138.89 ms: own prefill 1138.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.495418
01:04:46 Done · request 93 · input 129,236 · cached 128,896 · deduplicated 160 · output 81 · tools 12·873d59e0 · TTFT 1.1s · 78.7 tok/s · 5.0 tok/cycle
01:04:46 Started · request 94 · input 130,857 · cached 129,216 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
01:04:50 TTFT of request 94: 4359.21 ms: own prefill 4358.85, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.361584
01:04:52 Done · request 94 · input 130,857 · cached 129,216 · deduplicated 96 · output 108 · tools 12·873d59e0 · TTFT 4.4s · 81.2 tok/s · 5.1 tok/cycle
01:04:52 Started · request 95 · input 131,168 · cached 130,848 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
01:04:53 TTFT of request 95: 1038.79 ms: own prefill 1038.46, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.331874
01:04:55 Done · request 95 · input 131,168 · cached 130,848 · deduplicated 96 · output 103 · tools 12·873d59e0 · TTFT 1.0s · 59.5 tok/s · 3.8 tok/cycle
01:04:55 Started · request 96 · input 131,438 · cached 131,136 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:04:56 TTFT of request 96: 1015.1 ms: own prefill 1014.79, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.318417
01:04:58 Done · request 96 · input 131,438 · cached 131,136 · deduplicated 128 · output 149 · tools 12·873d59e0 · TTFT 1.0s · 81.1 tok/s · 5.1 tok/cycle
01:04:58 Started · request 97 · input 132,650 · cached 131,424 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:05:01 TTFT of request 97: 3307.74 ms: own prefill 3307.29, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.453625
01:05:51 Done · request 97 · input 132,650 · cached 131,424 · deduplicated 160 · output 2,326 · tools 12·873d59e0 · TTFT 3.3s · 47.2 tok/s · 2.8 tok/cycle
01:05:51 Started · request 98 · input 136,027 · cached 132,640 · reuse ended: KV matched 2,304 tokens past the last state · effort xhigh · thinking on
01:05:59 TTFT of request 98: 8515.03 ms: own prefill 8514.54, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.489208
01:06:18 Done · request 98 · input 136,027 · cached 132,640 · deduplicated 2,304 · output 1,495 · tools 12·873d59e0 · TTFT 8.5s · 78.6 tok/s · 5.0 tok/cycle
01:06:18 Started · request 99 · input 137,550 · cached 136,000 · reuse ended: KV matched 1,504 tokens past the last state · effort xhigh · thinking on
01:06:22 TTFT of request 99: 3965 ms: own prefill 3964.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.403959
01:06:24 Done · request 99 · input 137,550 · cached 136,000 · deduplicated 1,504 · output 109 · tools 12·873d59e0 · TTFT 4.0s · 74.5 tok/s · 4.7 tok/cycle
01:06:24 Started · request 100 · input 137,787 · cached 137,536 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
01:06:25 TTFT of request 100: 871.139 ms: own prefill 870.778, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.360208
01:06:31 Done · request 100 · input 137,787 · cached 137,536 · deduplicated 96 · output 381 · tools 12·873d59e0 · TTFT 0.9s · 57.2 tok/s · 3.4 tok/cycle
01:06:32 Started · request 101 · input 138,535 · cached 137,760 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
01:06:34 TTFT of request 101: 2167.19 ms: own prefill 2166.81, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.372208
01:06:41 Done · request 101 · input 138,535 · cached 137,760 · deduplicated 384 · output 347 · tools 12·873d59e0 · TTFT 2.2s · 49.5 tok/s · 2.9 tok/cycle
01:06:41 Started · request 102 · input 139,795 · cached 138,528 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
01:06:44 TTFT of request 102: 3355.01 ms: own prefill 3354.63, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.373709
01:06:49 Done · request 102 · input 139,795 · cached 138,528 · deduplicated 352 · output 313 · tools 12·873d59e0 · TTFT 3.4s · 65.4 tok/s · 3.9 tok/cycle
01:06:49 Started · request 103 · input 140,709 · cached 139,776 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
01:06:52 TTFT of request 103: 2566.75 ms: own prefill 2566.36, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.391833
01:06:55 Done · request 103 · input 140,709 · cached 139,776 · deduplicated 320 · output 215 · tools 12·873d59e0 · TTFT 2.6s · 57.2 tok/s · 3.5 tok/cycle
01:06:56 Started · request 104 · input 140,986 · cached 140,704 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
01:06:57 TTFT of request 104: 955.163 ms: own prefill 954.796, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.366208
01:07:04 Done · request 104 · input 140,986 · cached 140,704 · deduplicated 192 · output 484 · tools 12·873d59e0 · TTFT 1.0s · 63.3 tok/s · 3.9 tok/cycle
01:07:04 Started · request 105 · input 141,497 · cached 140,960 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
01:07:06 TTFT of request 105: 1566.2 ms: own prefill 1565.76, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.437458
01:07:07 Done · request 105 · input 141,497 · cached 140,960 · deduplicated 480 · output 109 · tools 12·873d59e0 · TTFT 1.6s · 82.4 tok/s · 5.4 tok/cycle
01:07:07 Started · request 106 · input 142,028 · cached 141,472 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:07:09 TTFT of request 106: 1682.67 ms: own prefill 1682.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.371083
01:07:13 Done · request 106 · input 142,028 · cached 141,472 · deduplicated 128 · output 329 · tools 12·873d59e0 · TTFT 1.7s · 79.6 tok/s · 5.3 tok/cycle
01:07:13 Started · request 107 · input 142,385 · cached 142,016 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
01:07:14 TTFT of request 107: 1184.62 ms: own prefill 1184.26, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.365125
01:07:34 Done · request 107 · input 142,385 · cached 142,016 · deduplicated 320 · output 1,108 · tools 12·873d59e0 · TTFT 1.2s · 57.1 tok/s · 3.5 tok/cycle
01:07:34 Started · request 108 · input 143,521 · cached 142,368 · reuse ended: KV matched 1,120 tokens past the last state · effort xhigh · thinking on
01:07:37 TTFT of request 108: 3076.92 ms: own prefill 3076.53, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.391291
01:07:38 Memory: host claim needs 27.0 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:07:38 Memory: growth paused; waiting=0; suspended=0
01:07:39 Memory: growth available; resource wait cleared
01:07:40 Done · request 108 · input 143,521 · cached 142,368 · deduplicated 1,120 · output 188 · tools 12·873d59e0 · TTFT 3.1s · 56.4 tok/s · 3.4 tok/cycle
01:07:41 Started · request 109 · input 144,008 · cached 143,488 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
01:07:42 TTFT of request 109: 1584.74 ms: own prefill 1584.35, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.394957
01:07:43 Memory: host claim needs 53.9 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
01:07:43 Memory: growth paused; waiting=0; suspended=0
01:07:44 Memory: growth available; resource wait cleared
01:07:44 Done · request 109 · input 144,008 · cached 143,488 · deduplicated 192 · output 123 · tools 12·873d59e0 · TTFT 1.6s · 75.4 tok/s · 4.5 tok/cycle
01:07:44 Started · request 110 · input 144,292 · cached 144,000 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:07:45 TTFT of request 110: 996.733 ms: own prefill 996.057, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.675667
01:07:47 Done · request 110 · input 144,292 · cached 144,000 · deduplicated 128 · output 119 · tools 12·873d59e0 · TTFT 1.0s · 58.8 tok/s · 3.5 tok/cycle
01:07:47 Started · request 111 · input 144,962 · cached 144,256 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:07:49 TTFT of request 111: 2028.65 ms: own prefill 2028.15, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.498999
01:07:51 Done · request 111 · input 144,962 · cached 144,256 · deduplicated 128 · output 177 · tools 12·873d59e0 · TTFT 2.0s · 89.5 tok/s · 5.8 tok/cycle
01:07:51 Started · request 112 · input 145,178 · cached 144,928 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
01:07:52 TTFT of request 112: 875.095 ms: own prefill 874.642, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.453666
01:07:52 Memory: host claim needs 80.1 MiB: met, took cache 0.0 (101.8 MiB now, 0.0 later)
01:07:52 Memory: growth paused; waiting=0; suspended=0
01:07:53 Memory: growth available; resource wait cleared
01:07:55 Done · request 112 · input 145,178 · cached 144,928 · deduplicated 192 · output 203 · tools 12·873d59e0 · TTFT 0.9s · 78.3 tok/s · 5.0 tok/cycle
01:07:55 Started · request 113 · input 145,583 · cached 145,152 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:07:56 TTFT of request 113: 1322.24 ms: own prefill 1321.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.677875
01:08:00 Done · request 113 · input 145,583 · cached 145,152 · deduplicated 224 · output 216 · tools 12·873d59e0 · TTFT 1.3s · 58.9 tok/s · 3.5 tok/cycle
01:08:00 Started · request 114 · input 145,824 · cached 145,568 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:08:01 TTFT of request 114: 856.279 ms: own prefill 855.813, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.466208
01:08:04 Done · request 114 · input 145,824 · cached 145,568 · deduplicated 224 · output 224 · tools 12·873d59e0 · TTFT 0.9s · 62.9 tok/s · 3.9 tok/cycle
01:08:32 Memory: host claim needs 20.3 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:08:32 Memory: growth paused; waiting=0; suspended=0
01:08:33 Memory: host claim needs 179.9 MiB: met, took cache 0.0 (203.6 MiB now, 0.0 later)
01:08:34 Memory: growth available; resource wait cleared
01:08:35 Started · request 115 · input 146,086 · cached 145,792 · reuse ended: prompt parts from the cache at 145,792 · effort xhigh · thinking on
01:08:36 TTFT of request 115: 1001.33 ms: own prefill 1000.67, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.65275
01:08:51 Done · request 115 · input 146,086 · cached 145,792 · output 667 · tools 12·873d59e0 · TTFT 1.0s · 46.1 tok/s · 2.7 tok/cycle
01:08:51 Started · request 116 · input 146,959 · cached 146,080 · reuse ended: KV matched 672 tokens past the last state · effort xhigh · thinking on
01:08:53 TTFT of request 116: 2380.24 ms: own prefill 2379.84, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.396499
01:08:54 Memory: host claim needs 0.7 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:08:54 Memory: growth paused; waiting=0; suspended=0
01:08:55 Memory: growth available; resource wait cleared
01:08:57 Done · request 116 · input 146,959 · cached 146,080 · deduplicated 672 · output 192 · tools 12·873d59e0 · TTFT 2.4s · 59.0 tok/s · 3.6 tok/cycle
01:08:57 Started · request 117 · input 147,889 · cached 146,944 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
01:08:59 TTFT of request 117: 2631.15 ms: own prefill 2630.47, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.680168
01:09:01 Done · request 117 · input 147,889 · cached 146,944 · deduplicated 192 · output 95 · tools 12·873d59e0 · TTFT 2.6s · 68.0 tok/s · 4.4 tok/cycle
01:09:01 Started · request 118 · input 148,674 · cached 147,872 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
01:09:03 TTFT of request 118: 2271.8 ms: own prefill 2271.41, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.382958
01:09:04 Memory: host claim needs 154.7 MiB: met, took cache 0.0 (169.7 MiB now, 0.0 later)
01:09:04 Memory: growth paused; waiting=0; suspended=0
01:09:04 Memory: growth available; resource wait cleared
01:09:15 Done · request 118 · input 148,674 · cached 147,872 · deduplicated 96 · output 727 · tools 12·873d59e0 · TTFT 2.3s · 59.6 tok/s · 3.6 tok/cycle
01:09:15 Started · request 119 · input 149,485 · cached 148,640 · reuse ended: KV matched 736 tokens past the last state · effort xhigh · thinking on
01:09:18 TTFT of request 119: 2292.94 ms: own prefill 2292.24, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.699208
01:09:18 Memory: host claim needs 46.0 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
01:09:18 Memory: growth paused; waiting=0; suspended=0
01:09:19 Memory: growth available; resource wait cleared
01:09:20 Done · request 119 · input 149,485 · cached 148,640 · deduplicated 736 · output 133 · tools 12·873d59e0 · TTFT 2.3s · 68.8 tok/s · 4.3 tok/cycle
01:09:20 Started · request 120 · input 150,104 · cached 149,472 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:09:22 TTFT of request 120: 1850.93 ms: own prefill 1850.27, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.658292
01:09:25 Done · request 120 · input 150,104 · cached 149,472 · deduplicated 128 · output 189 · tools 12·873d59e0 · TTFT 1.9s · 53.7 tok/s · 3.2 tok/cycle
01:09:25 Started · request 121 · input 150,767 · cached 150,080 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
01:09:27 TTFT of request 121: 1992.42 ms: own prefill 1991.88, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.533
01:09:28 Memory: host claim needs 19.8 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:09:28 Memory: growth paused; waiting=0; suspended=0
01:09:29 Memory: growth available; resource wait cleared
01:09:40 Done · request 121 · input 150,767 · cached 150,080 · deduplicated 192 · output 847 · tools 12·873d59e0 · TTFT 2.0s · 68.3 tok/s · 4.2 tok/cycle
01:09:40 Started · request 122 · input 151,618 · cached 150,752 · reuse ended: KV matched 832 tokens past the last state · effort xhigh · thinking on
01:09:42 TTFT of request 122: 2353.49 ms: own prefill 2352.81, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.681792
01:09:43 Memory: host claim needs 244.8 MiB: met, took cache 0.0 (271.5 MiB now, 0.0 later)
01:09:43 Memory: growth paused; waiting=0; suspended=0
01:09:43 Memory: growth available; resource wait cleared
01:09:44 Done · request 122 · input 151,618 · cached 150,752 · deduplicated 832 · output 108 · tools 12·873d59e0 · TTFT 2.4s · 70.9 tok/s · 4.5 tok/cycle
01:09:44 Started · request 123 · input 151,997 · cached 151,584 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:09:45 TTFT of request 123: 1313.25 ms: own prefill 1312.58, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.67725
01:09:48 Done · request 123 · input 151,997 · cached 151,584 · deduplicated 128 · output 185 · tools 12·873d59e0 · TTFT 1.3s · 60.4 tok/s · 3.8 tok/cycle
01:09:48 Started · request 124 · input 152,208 · cached 151,968 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
01:09:49 TTFT of request 124: 843.764 ms: own prefill 843.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.393833
01:10:07 Done · request 124 · input 152,208 · cached 151,968 · deduplicated 192 · output 1,381 · tools 12·873d59e0 · TTFT 0.8s · 77.4 tok/s · 5.1 tok/cycle
01:10:07 Started · request 125 · input 153,795 · cached 152,192 · reuse ended: KV matched 1,376 tokens past the last state · effort xhigh · thinking on
01:10:11 TTFT of request 125: 4159.49 ms: own prefill 4159.07, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.417208
01:10:24 Done · request 125 · input 153,795 · cached 152,192 · deduplicated 1,376 · output 1,312 · tools 12·873d59e0 · TTFT 4.2s · 103.8 tok/s 
· 7.8 tok/cycle
01:10:24 Started · request 126 · input 155,133 · cached 153,760 · reuse ended: KV matched 1,344 tokens past the last state · effort xhigh · thinking on
01:10:27 TTFT of request 126: 3547.76 ms: own prefill 3547.36, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.399167
01:10:28 Memory: host claim needs 108.7 MiB: met, took cache 0.0 (135.8 MiB now, 0.0 later)
01:10:28 Memory: growth paused; waiting=0; suspended=0
01:10:29 Memory: growth available; resource wait cleared
01:10:31 Done · request 126 · input 155,133 · cached 153,760 · deduplicated 1,344 · output 290 · tools 12·873d59e0 · TTFT 3.5s · 85.4 tok/s · 5.7 tok/cycle
01:10:31 Started · request 127 · input 155,449 · cached 155,104 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
01:10:32 TTFT of request 127: 1135.77 ms: own prefill 1135.07, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.699876
01:10:33 Memory: host claim needs 13.3 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:10:33 Memory: growth paused; waiting=0; suspended=0
01:10:33 Done · request 127 · input 155,449 · cached 155,104 · deduplicated 288 · output 94 · tools 12·873d59e0 · TTFT 1.1s · 94.3 tok/s · 6.2 tok/cycle
01:10:33 Memory: growth available; resource wait cleared
01:10:38 Started · request 128 · input 155,812 · cached 155,424 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
01:10:39 TTFT of request 128: 1296.96 ms: own prefill 1296.24, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.714834
01:10:43 Done · request 128 · input 155,812 · cached 155,424 · deduplicated 96 · output 212 · tools 12·873d59e0 · TTFT 1.3s · 55.4 tok/s · 3.5 tok/cycle
01:10:43 Started · request 129 · input 156,050 · cached 155,776 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:10:44 TTFT of request 129: 956.593 ms: own prefill 956.195, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.397791
01:10:45 Done · request 129 · input 156,050 · cached 155,776 · deduplicated 224 · output 142 · tools 12·873d59e0 · TTFT 1.0s · 89.2 tok/s · 6.1 tok/cycle
01:10:45 Started · request 130 · input 156,218 · cached 156,032 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:10:46 TTFT of request 130: 743.257 ms: own prefill 742.843, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.413917
01:10:47 Memory: host claim needs 25.0 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:10:47 Memory: growth paused; waiting=0; suspended=0
01:10:48 Done · request 130 · input 156,218 · cached 156,032 · deduplicated 128 · output 121 · tools 12·873d59e0 · TTFT 0.7s · 66.2 tok/s · 4.2 tok/cycle
01:10:48 Memory: host claim needs 13.7 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:10:48 Started · request 131 · input 156,619 · cached 156,192 · reuse ended: prompt parts from the cache at 156,192 · effort xhigh · thinking on
01:10:49 TTFT of request 131: 1392.4 ms: own prefill 1391.63, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.774541
01:10:49 Memory: growth available; resource wait cleared
01:10:55 Done · request 131 · input 156,619 · cached 156,192 · output 564 · tools 12·873d59e0 · TTFT 1.4s · 102.3 tok/s · 7.5 tok/cycle
01:10:55 Started · request 132 · input 157,209 · cached 156,608 · reuse ended: KV matched 544 tokens past the last state · effort xhigh · thinking on
01:10:57 TTFT of request 132: 1785.6 ms: own prefill 1785.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.403834
01:10:57 Memory: host claim needs 101.8 MiB: met, took cache 0.0 (101.8 MiB now, 0.0 later)
01:10:57 Memory: growth paused; waiting=0; suspended=0
01:10:58 Memory: growth available; resource wait cleared
01:10:59 Memory: growth paused; waiting=0; suspended=0
01:11:00 Done · request 132 · input 157,209 · cached 156,608 · deduplicated 544 · output 174 · tools 12·873d59e0 · TTFT 1.8s · 64.5 tok/s · 4.0 tok/cycle
01:11:00 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:11:01 Memory: growth available; resource wait cleared
01:11:04 Started · request 133 · input 157,504 · cached 157,184 · reuse ended: prompt parts from the cache at 157,184 · effort xhigh · thinking on
01:11:05 TTFT of request 133: 1064.25 ms: own prefill 1063.71, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.534584
01:11:15 Done · request 133 · input 157,504 · cached 157,184 · output 569 · tools 12·873d59e0 · TTFT 1.1s · 57.1 tok/s · 3.5 tok/cycle
01:11:15 Started · request 134 · input 158,100 · cached 157,472 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
01:11:17 TTFT of request 134: 1793.51 ms: own prefill 1793.08, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.425583
01:11:18 Memory: host claim needs 27.5 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:11:18 Memory: growth paused; waiting=0; suspended=0
01:11:19 Memory: growth available; resource wait cleared
01:11:22 Done · request 134 · input 158,100 · cached 157,472 · deduplicated 576 · output 263 · tools 12·873d59e0 · TTFT 1.8s · 53.5 tok/s · 3.2 tok/cycle
01:11:22 Started · request 135 · input 158,682 · cached 158,080 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
01:11:24 TTFT of request 135: 1733.07 ms: own prefill 1732.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.574459
01:11:26 Done · request 135 · input 158,682 · cached 158,080 · deduplicated 256 · output 137 · tools 12·873d59e0 · TTFT 1.7s · 73.4 tok/s · 4.9 tok/cycle
01:11:26 Started · request 136 · input 158,846 · cached 158,656 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:11:27 TTFT of request 136: 756.638 ms: own prefill 756.249, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.389499
01:11:28 Memory: host claim needs 18.7 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:11:28 Memory: growth paused; waiting=0; suspended=0
01:11:29 Memory: growth available; resource wait cleared
01:11:45 Done · request 136 · input 158,846 · cached 158,656 · deduplicated 160 · output 934 · tools 12·873d59e0 · TTFT 0.8s · 50.8 tok/s · 3.0 tok/cycle
01:11:45 Started · request 137 · input 160,611 · cached 158,816 · reuse ended: KV matched 960 tokens past the last state · effort xhigh · thinking on
01:11:50 TTFT of request 137: 4765.59 ms: own prefill 4764.86, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.724542
01:12:09 Done · request 137 · input 160,611 · cached 158,816 · deduplicated 960 · output 1,019 · tools 12·873d59e0 · TTFT 4.8s · 52.6 tok/s · 3.2 tok/cycle
01:12:09 Started · request 138 · input 162,452 · cached 160,576 · reuse ended: KV matched 1,024 tokens past the last state · effort xhigh · thinking on
01:12:14 TTFT of request 138: 4900.58 ms: own prefill 4900.15, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.432249
01:12:25 Done · request 138 · input 162,452 · cached 160,576 · deduplicated 1,024 · output 562 · tools 12·873d59e0 · TTFT 4.9s · 51.8 tok/s · 3.1 tok/cycle
01:12:25 Started · request 139 · input 163,040 · cached 162,432 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
01:12:27 TTFT of request 139: 1759.57 ms: own prefill 1759.13, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.438458
01:12:27 Memory: start claim of request 140 needs 263.7 MiB, a state buffer no cached state holds: short (0.0 MiB now, 0.0 later)
01:12:28 Memory: host claim needs 169.7 MiB: met, took cache 0.0 (169.7 MiB now, 0.0 later)
01:12:28 Memory: growth paused; waiting=1; suspended=0
01:12:28 Memory: growth available; waiting=1; suspended=0
01:13:00 Done · request 139 · input 163,040 · cached 162,432 · deduplicated 576 · output 2,465 · tools 12·873d59e0 · TTFT 1.8s · 74.8 tok/s · 4.8 tok/cycle
01:13:00 Memory: in-service claim of request 140: granted
01:13:00 Started · request 140 · input 163,155 · cached 0 · reuse ended: KV matched 162,432 tokens past the last state · effort xhigh · thinking on
01:13:04 Memory: growth available; resource wait cleared
01:13:09 Memory: growth available; waiting=1; suspended=0
01:13:22 Memory: host claim needs 9.3 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:13:22 Memory: growth paused; waiting=1; suspended=0
01:13:27 Memory: host claim needs 28.6 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:13:32 Memory: growth available; waiting=1; suspended=0
01:15:29 Memory: host claim needs 61.9 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
01:15:29 Memory: growth paused; waiting=1; suspended=0
01:15:34 Memory: growth available; waiting=1; suspended=0
01:16:09 Memory: host claim needs 52.3 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
01:16:09 Memory: growth paused; waiting=1; suspended=0
01:16:09 Memory: optional claim of request 140 needs 33.9 MiB, 1 state buffers: short (0.0 MiB now, 0.0 later)
01:16:14 Memory: growth available; waiting=1; suspended=0
01:16:19 Memory: optional claim of request 140: granted
01:16:39 Memory: start claim of request 141 needs 260.9 MiB, a state buffer no cached state holds: short (33.9 MiB now, 0.0 later)
01:16:45 Memory: host claim needs 171.5 MiB: met, took cache 103.5 (205.3 MiB now, 0.0 later)
01:16:50 Memory: growth available; resource wait cleared
01:18:32 Memory: host claim needs 84.9 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
01:18:32 Memory: growth paused; waiting=0; suspended=0
01:18:37 Memory: growth available; resource wait cleared
01:19:18 Memory: in-service claim of request 140 needs 103.5 MiB, 64 pages: met past the host (33.9 MiB now, 0.0 later)
01:19:38 TTFT of request 140: 432514 ms: own prefill 397723, claim wait 552.022, decode 32377.1, other prefill 1738.41, unit wait 0, rest 123.296
01:19:38 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:19:38 Memory: growth paused; waiting=1; suspended=0
01:19:39 Memory: growth available; waiting=1; suspended=0
01:19:40 Memory: growth paused; waiting=1; suspended=0
01:19:42 Memory: growth available; waiting=1; suspended=0
01:19:43 Memory: growth paused; waiting=1; suspended=0
01:19:44 Memory: growth available; waiting=1; suspended=0
01:19:45 Memory: growth paused; waiting=1; suspended=0
01:19:46 Memory: growth available; waiting=1; suspended=0
01:20:12 Memory: growth paused; waiting=1; suspended=0
01:20:14 Memory: growth available; waiting=1; suspended=0
01:20:15 Memory: growth paused; waiting=1; suspended=0
01:20:16 Memory: growth available; waiting=1; suspended=0
01:20:17 Memory: growth paused; waiting=1; suspended=0
01:20:20 Memory: growth available; waiting=1; suspended=0
01:20:21 Memory: growth paused; waiting=1; suspended=0
01:20:24 Memory: growth available; waiting=1; suspended=0
01:20:25 Memory: growth paused; waiting=1; suspended=0
01:20:27 Memory: growth available; waiting=1; suspended=0
01:20:28 Memory: growth paused; waiting=1; suspended=0
01:20:30 Memory: growth available; waiting=1; suspended=0
01:20:31 Memory: growth paused; waiting=1; suspended=0
01:20:34 Memory: growth available; waiting=1; suspended=0
01:20:34 Memory: growth paused; waiting=1; suspended=0
01:20:36 Memory: growth available; waiting=1; suspended=0
01:21:01 Memory: in-service claim of request 141: granted
01:21:01 Started · request 141 · input 165,531 · cached 0 · reuse ended: KV matched 162,432 tokens past the last state · effort xhigh · thinking on
01:21:05 Memory: growth available; resource wait cleared
01:21:10 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:21:10 Memory: growth paused; waiting=0; suspended=0
01:21:14 Memory: growth available; resource wait cleared
01:21:28 Memory: host claim needs 155.0 MiB: met, took cache 103.5 (171.4 MiB now, 0.0 later)
01:21:28 Memory: growth paused; waiting=0; suspended=0
01:21:33 Memory: growth available; resource wait cleared
01:21:38 Memory: host claim needs 11.4 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
01:21:38 Memory: growth paused; waiting=0; suspended=0
01:21:42 Memory: growth available; resource wait cleared
01:22:16 Memory: host claim needs 40.6 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
01:22:16 Memory: growth paused; waiting=0; suspended=0
01:22:21 Memory: growth available; resource wait cleared
01:22:46 Memory: host claim needs 1024.0 MiB: met, took cache 1035.0 (1068.9 MiB now, 0.0 later)
01:22:46 Memory: growth paused; waiting=0; suspended=0
01:22:51 Memory: growth available; resource wait cleared
01:23:22 Memory: host claim needs 67.9 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
01:23:22 Memory: growth paused; waiting=0; suspended=0
01:23:27 Memory: growth available; resource wait cleared
01:24:04 Memory: growth paused; waiting=0; suspended=0
01:24:15 Memory: growth available; resource wait cleared
01:24:42 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (33.9 MiB now, 0.0 later)
01:24:47 Memory: growth paused; waiting=0; suspended=0
01:25:03 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
01:25:09 Memory: growth available; resource wait cleared
01:25:20 Memory: growth paused; waiting=0; suspended=0
01:25:25 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
01:25:36 Memory: growth available; resource wait cleared
01:25:41 Memory: growth paused; waiting=0; suspended=0
01:25:46 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
01:26:08 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
01:26:29 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
01:26:51 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
01:27:12 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
01:27:34 Memory: in-service claim of request 141 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
01:27:52 Memory: in-service claim of request 141 needs 103.5 MiB, 20 pages: met past the host (0.0 MiB now, 0.0 later)
01:28:00 TTFT of request 141: 900247 ms: own prefill 418848, claim wait 7129.01, decode 83204.9, other prefill 390456, unit wait 0, rest 608.7
01:28:06 Done · request 141 · input 165,531 · cached 0 · deduplicated 57,344 · output 477 · tools 12·873d59e0 · TTFT 900.2s · 83.4 tok/s · 5.6 tok/cycle
01:28:07 Started · request 142 · input 166,092 · cached 165,504 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
01:28:08 TTFT of request 142: 1796.36 ms: own prefill 1795.83, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.529375
01:28:11 Done · request 142 · input 166,092 · cached 165,504 · deduplicated 480 · output 149 · tools 12·873d59e0 · TTFT 1.8s · 69.2 tok/s · 4.4 tok/cycle
01:28:11 Started · request 143 · input 166,451 · cached 166,080 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:28:12 TTFT of request 143: 1226.58 ms: own prefill 1226.08, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.505166
01:28:21 Done · request 143 · input 166,451 · cached 166,080 · deduplicated 160 · output 631 · tools 12·873d59e0 · TTFT 1.2s · 69.9 tok/s · 4.6 tok/cycle
01:28:21 Started · request 144 · input 167,108 · cached 166,432 · reuse ended: KV matched 640 tokens past the last state · effort xhigh · thinking on
01:28:23 TTFT of request 144: 2058.8 ms: own prefill 2058.27, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.532125
01:28:27 Done · request 144 · input 167,108 · cached 166,432 · deduplicated 640 · output 217 · tools 12·873d59e0 · TTFT 2.1s · 53.8 tok/s · 3.4 tok/cycle
01:28:27 Started · request 145 · input 168,015 · cached 167,072 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:28:30 TTFT of request 145: 2776.83 ms: own prefill 2776.31, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.526458
01:28:37 Done · request 145 · input 168,015 · cached 167,072 · deduplicated 224 · output 406 · tools 12·873d59e0 · TTFT 2.8s · 61.4 tok/s · 4.1 tok/cycle
01:28:37 Started · request 146 · input 168,447 · cached 168,000 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
01:28:38 TTFT of request 146: 1438.97 ms: own prefill 1438.48, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.488958
01:28:40 Done · request 146 · input 168,447 · cached 168,000 · deduplicated 416 · output 83 · tools 12·873d59e0 · TTFT 1.4s · 66.3 tok/s · 4.3 tok/cycle
01:28:40 Started · request 147 · input 168,840 · cached 168,416 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
01:28:41 TTFT of request 147: 1423.36 ms: own prefill 1422.79, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.569541
01:28:47 Done · request 147 · input 168,840 · cached 168,416 · deduplicated 96 · output 328 · tools 12·873d59e0 · TTFT 1.4s · 55.8 tok/s · 3.6 tok/cycle
01:28:47 Started · request 148 · input 169,196 · cached 168,832 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
01:28:48 TTFT of request 148: 1214.62 ms: own prefill 1214.11, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.514875
01:29:54 Memory: in-service claim of request 148 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
01:32:06 Done · request 148 · input 169,196 · cached 168,832 · deduplicated 320 · output 9,299 · tools 12·873d59e0 · TTFT 1.2s · 47.1 tok/s · 2.9 tok/cycle
01:32:06 Started · request 149 · input 178,520 · cached 169,184 · reuse ended: KV matched 2,944 tokens past the last state · effort xhigh · thinking on
01:32:31 TTFT of request 149: 25190 ms: own prefill 25182.5, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 7.49004
01:32:35 Done · request 149 · input 178,520 · cached 169,184 · deduplicated 2,944 · output 224 · tools 12·873d59e0 · TTFT 25.2s · 51.5 tok/s · 3.2 tok/cycle
01:32:35 Started · request 150 · input 178,796 · cached 178,496 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:32:36 TTFT of request 150: 1042.96 ms: own prefill 1042.28, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.67175
01:32:50 Memory: in-service claim of request 150 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
01:32:59 Done · request 150 · input 178,796 · cached 178,496 · deduplicated 224 · output 2,351 · tools 12·873d59e0 · TTFT 1.0s · 103.8 tok/s · 8.0 tok/cycle
01:32:59 Started · request 151 · input 181,175 · cached 178,784 · reuse ended: KV matched 2,336 tokens past the last state · effort xhigh · thinking on
01:33:06 TTFT of request 151: 6631.95 ms: own prefill 6631.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.853791
01:33:08 Done · request 151 · input 181,175 · cached 178,784 · deduplicated 2,336 · output 127 · tools 12·873d59e0 · TTFT 6.6s · 70.5 tok/s · 4.8 tok/cycle
01:33:08 Started · request 152 · input 183,667 · cached 181,152 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:33:15 TTFT of request 152: 7154.86 ms: own prefill 7153.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.18075
01:33:47 Done · request 152 · input 183,667 · cached 181,152 · deduplicated 128 · output 2,166 · tools 12·873d59e0 · TTFT 7.2s · 66.7 tok/s · 4.5 tok/cycle
01:33:48 Started · request 153 · input 185,860 · cached 183,648 · reuse ended: KV matched 2,176 tokens past the last state · effort xhigh · thinking on
01:33:54 TTFT of request 153: 6311.91 ms: own prefill 6311.13, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.784167
01:33:55 Done · request 153 · input 185,860 · cached 183,648 · deduplicated 2,176 · output 101 · tools 12·873d59e0 · TTFT 6.3s · 68.2 tok/s · 4.5 tok/cycle
01:33:55 Started · request 154 · input 188,173 · cached 185,824 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:34:02 TTFT of request 154: 6722.24 ms: own prefill 6721.07, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.17188
01:34:07 Memory: in-service claim of request 154 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
01:34:08 Done · request 154 · input 188,173 · cached 185,824 · deduplicated 128 · output 286 · tools 12·873d59e0 · TTFT 6.7s · 49.5 tok/s · 3.2 tok/cycle
01:34:08 Started · request 155 · input 188,574 · cached 188,160 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
01:34:09 TTFT of request 155: 1381.24 ms: own prefill 1380.67, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.56925
01:34:15 Done · request 155 · input 188,574 · cached 188,160 · deduplicated 288 · output 315 · tools 12·873d59e0 · TTFT 1.4s · 52.5 tok/s · 3.4 tok/cycle
01:34:16 Started · request 156 · input 189,158 · cached 188,544 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
01:34:17 TTFT of request 156: 1929.14 ms: own prefill 1928.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.582917
01:34:47 Done · request 156 · input 189,158 · cached 188,544 · deduplicated 320 · output 1,256 · tools 12·873d59e0 · TTFT 1.9s · 41.9 tok/s · 2.5 tok/cycle
01:34:48 Started · request 157 · input 190,667 · cached 189,152 · reuse ended: KV matched 1,248 tokens past the last state · effort xhigh · thinking on
01:34:52 TTFT of request 157: 4177.03 ms: own prefill 4176.33, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.695167
01:35:09 Done · request 157 · input 190,667 · cached 189,152 · deduplicated 1,248 · output 1,247 · tools 12·873d59e0 · TTFT 4.2s · 73.5 tok/s ·
 5.0 tok/cycle
01:35:09 Started · request 158 · input 191,941 · cached 190,656 · reuse ended: KV matched 1,248 tokens past the last state · effort xhigh · thinking on
01:35:13 TTFT of request 158: 3650.11 ms: own prefill 3649.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.621417
01:35:16 Done · request 158 · input 191,941 · cached 190,656 · deduplicated 1,248 · output 269 · tools 12·873d59e0 · TTFT 3.7s · 72.3 tok/s · 4.9 tok/cycle
01:35:17 Started · request 159 · input 192,237 · cached 191,936 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
01:35:18 TTFT of request 159: 1058.77 ms: own prefill 1058.24, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.532208
01:35:28 Done · request 159 · input 192,237 · cached 191,936 · deduplicated 256 · output 730 · tools 12·873d59e0 · TTFT 1.1s · 71.6 tok/s · 4.9 tok/cycle
01:35:28 Started · request 160 · input 192,994 · cached 192,224 · reuse ended: KV matched 736 tokens past the last state · effort xhigh · thinking on
01:35:30 TTFT of request 160: 2301.17 ms: own prefill 2300.22, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.95125
01:35:34 Done · request 160 · input 192,994 · cached 192,224 · deduplicated 736 · output 199 · tools 12·873d59e0 · TTFT 2.3s · 48.3 tok/s · 3.1 tok/cycle
01:35:35 Started · request 161 · input 193,301 · cached 192,960 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:35:36 TTFT of request 161: 1188.06 ms: own prefill 1187.51, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.552584
01:35:38 Done · request 161 · input 193,301 · cached 192,960 · deduplicated 224 · output 205 · tools 12·873d59e0 · TTFT 1.2s · 86.2 tok/s · 6.3 tok/cycle
01:35:38 Started · request 162 · input 193,584 · cached 193,280 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:35:39 TTFT of request 162: 1056.87 ms: own prefill 1056.33, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.538792
01:35:46 Done · request 162 · input 193,584 · cached 193,280 · deduplicated 224 · output 363 · tools 12·873d59e0 · TTFT 1.1s · 52.9 tok/s · 3.4 tok/cycle
01:35:46 Started · request 163 · input 193,974 · cached 193,568 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
01:35:48 TTFT of request 163: 1333.94 ms: own prefill 1333.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.56975
01:35:50 Done · request 163 · input 193,974 · cached 193,568 · deduplicated 352 · output 217 · tools 12·873d59e0 · TTFT 1.3s · 91.0 tok/s · 6.4 tok/cycle
01:35:50 Started · request 164 · input 194,218 · cached 193,952 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:35:51 TTFT of request 164: 983.469 ms: own prefill 982.792, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.677709
01:36:02 Done · request 164 · input 194,218 · cached 193,952 · deduplicated 224 · output 1,000 · tools 12·873d59e0 · TTFT 1.0s · 87.7 tok/s · 6.3 tok/cycle
01:36:03 Started · request 165 · input 195,526 · cached 194,208 · reuse ended: KV matched 992 tokens past the last state · effort xhigh · thinking on
01:36:06 TTFT of request 165: 3771.43 ms: own prefill 3770.84, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.590917
01:36:09 Done · request 165 · input 195,526 · cached 194,208 · deduplicated 992 · output 338 · tools 12·873d59e0 · TTFT 3.8s · 111.7 tok/s · 9.3 tok/cycle
01:36:10 Started · request 166 · input 195,891 · cached 195,520 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
01:36:11 TTFT of request 166: 1234.63 ms: own prefill 1233.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.729499
01:36:12 Done · request 166 · input 195,891 · cached 195,520 · deduplicated 320 · output 119 · tools 12·873d59e0 · TTFT 1.2s · 80.0 tok/s · 5.9 tok/cycle
01:36:12 Started · request 167 · input 196,037 · cached 195,872 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:36:13 TTFT of request 167: 761.054 ms: own prefill 760.446, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.607458
01:36:21 Memory: in-service claim of request 167 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
01:36:23 Done · request 167 · input 196,037 · cached 195,872 · deduplicated 128 · output 743 · tools 12·873d59e0 · TTFT 0.8s · 75.9 tok/s · 5.3 tok/cycle
01:36:23 Started · request 168 · input 197,011 · cached 196,032 · reuse ended: KV matched 736 tokens past the last state · effort xhigh · thinking on
01:36:26 TTFT of request 168: 2847.23 ms: own prefill 2846.62, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.605167
01:36:29 Done · request 168 · input 197,011 · cached 196,032 · deduplicated 736 · output 428 · tools 12·873d59e0 · TTFT 2.8s · 124.1 tok/s · 11.5 tok/cycle
01:36:29 Started · request 169 · input 197,466 · cached 196,992 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
01:36:31 TTFT of request 169: 1504.62 ms: own prefill 1503.63, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.995041
01:36:36 Done · request 169 · input 197,466 · cached 196,992 · deduplicated 416 · output 281 · tools 12·873d59e0 · TTFT 1.5s · 58.5 tok/s · 4.0 tok/cycle
01:37:19 Started · request 170 · input 197,978 · cached 197,440 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
01:37:21 TTFT of request 170: 1726.14 ms: own prefill 1725.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.651166
01:37:24 Done · request 170 · input 197,978 · cached 197,440 · deduplicated 288 · output 164 · tools 12·873d59e0 · TTFT 1.7s · 53.4 tok/s · 3.6 tok/cycle
01:37:24 Started · request 171 · input 198,185 · cached 197,952 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:37:25 TTFT of request 171: 873.676 ms: own prefill 873.017, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.658834
01:37:27 Done · request 171 · input 198,185 · cached 197,952 · deduplicated 160 · output 114 · tools 12·873d59e0 · TTFT 0.9s · 71.1 tok/s · 5.1 tok/cycle
01:37:27 Started · request 172 · input 198,325 · cached 198,176 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
01:37:27 TTFT of request 172: 690.515 ms: own prefill 689.902, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.612792
01:37:31 Done · request 172 · input 198,325 · cached 198,176 · deduplicated 96 · output 219 · tools 12·873d59e0 · TTFT 0.7s · 59.4 tok/s · 4.0 tok/cycle
01:41:03 Started · request 173 · input 198,861 · cached 198,304 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:41:05 TTFT of request 173: 1764.22 ms: own prefill 1763.51, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.71075
01:41:13 Done · request 173 · input 198,861 · cached 198,304 · deduplicated 224 · output 507 · tools 12·873d59e0 · TTFT 1.8s · 61.3 tok/s · 4.1 tok/cycle
01:41:14 Started · request 174 · input 199,395 · cached 198,848 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
01:41:15 TTFT of request 174: 1705.14 ms: own prefill 1704.58, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.559584
01:42:14 Done · request 174 · input 199,395 · cached 198,848 · deduplicated 512 · output 3,683 · tools 12·873d59e0 · TTFT 1.7s · 62.9 tok/s · 4.0 tok/cycle
01:42:14 Started · request 175 · input 203,104 · cached 199,360 · reuse ended: KV matched 3,712 tokens past the last state · effort xhigh · thinking on
01:42:24 TTFT of request 175: 10065.6 ms: own prefill 10064.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.785625
01:42:39 Done · request 175 · input 203,104 · cached 199,360 · deduplicated 3,392 · output 1,076 · tools 12·873d59e0 · TTFT 10.1s · 73.5 tok/s 
· 5.1 tok/cycle
01:42:39 Started · request 176 · input 204,206 · cached 203,072 · reuse ended: KV matched 1,088 tokens past the last state · effort xhigh · thinking on
01:42:42 TTFT of request 176: 3235.85 ms: own prefill 3235.26, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.593125
01:42:46 Done · request 176 · input 204,206 · cached 203,072 · deduplicated 576 · output 272 · tools 12·873d59e0 · TTFT 3.2s · 79.8 tok/s · 5.9 tok/cycle
01:42:46 Started · request 177 · input 204,504 · cached 204,192 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
01:42:47 TTFT of request 177: 1050.64 ms: own prefill 1050.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.597709
01:42:49 Done · request 177 · input 204,504 · cached 204,192 · deduplicated 256 · output 233 · tools 12·873d59e0 · TTFT 1.1s · 83.8 tok/s · 6.6 tok/cycle
01:42:50 Started · request 178 · input 204,763 · cached 204,480 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
01:42:51 TTFT of request 178: 997.998 ms: own prefill 997.433, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.564834
01:42:51 Memory: in-service claim of request 178 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
01:43:07 Done · request 178 · input 204,763 · cached 204,480 · deduplicated 32 · output 1,923 · tools 12·873d59e0 · TTFT 1.0s · 119.8 tok/s · 10.5 tok/cycle
01:43:07 Started · request 179 · input 206,895 · cached 204,736 · reuse ended: KV matched 1,920 tokens past the last state · effort xhigh · thinking on
01:43:13 TTFT of request 179: 6066.65 ms: own prefill 6064.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.96771
01:43:16 Done · request 179 · input 206,895 · cached 204,736 · deduplicated 1,920 · output 142 · tools 12·873d59e0 · TTFT 6.1s · 51.2 tok/s · 3.3 tok/cycle
01:43:16 Started · request 180 · input 207,304 · cached 206,880 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:43:17 TTFT of request 180: 1371.3 ms: own prefill 1370.55, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.74975
01:43:19 Done · request 180 · input 207,304 · cached 206,880 · deduplicated 128 · output 110 · tools 12·873d59e0 · TTFT 1.4s · 53.2 tok/s · 3.5 tok/cycle
01:43:19 Started · request 181 · input 207,456 · cached 207,296 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
01:43:20 TTFT of request 181: 678.658 ms: own prefill 677.938, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.71975
01:43:51 Done · request 181 · input 207,456 · cached 207,296 · deduplicated 96 · output 3,477 · tools 12·873d59e0 · TTFT 0.7s · 113.5 tok/s · 9.6 tok/cycle
01:43:51 Started · request 182 · input 210,959 · cached 207,424 · reuse ended: KV matched 3,488 tokens past the last state · effort xhigh · thinking on
01:44:00 TTFT of request 182: 9518.49 ms: own prefill 9517.75, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.739917
01:44:27 Done · request 182 · input 210,959 · cached 207,424 · deduplicated 3,488 · output 1,318 · tools 12·873d59e0 · TTFT 9.5s · 49.4 tok/s ·
 3.1 tok/cycle
01:44:27 Started · request 183 · input 212,303 · cached 210,944 · reuse ended: KV matched 1,312 tokens past the last state · effort xhigh · thinking on
01:44:31 TTFT of request 183: 3762.68 ms: own prefill 3762.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.63575
01:44:46 Memory: in-service claim of request 183 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
01:46:06 Done · request 183 · input 212,303 · cached 210,944 · deduplicated 672 · output 5,122 · tools 12·873d59e0 · TTFT 3.8s · 54.0 tok/s · 3.4 tok/cycle
01:46:06 Started · request 184 · input 217,451 · cached 212,288 · reuse ended: KV matched 5,120 tokens past the last state · effort xhigh · thinking on
01:46:20 TTFT of request 184: 13847.5 ms: own prefill 13846.5, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.936666
01:46:52 Done · request 184 · input 217,451 · cached 212,288 · deduplicated 5,120 · output 2,988 · tools 12·873d59e0 · TTFT 13.8s · 92.9 tok/s 
· 7.1 tok/cycle
01:46:52 Started · request 185 · input 220,466 · cached 217,440 · reuse ended: KV matched 2,976 tokens past the last state · effort xhigh · thinking on
01:47:00 TTFT of request 185: 8219.8 ms: own prefill 8218.47, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.33071
01:47:05 Done · request 185 · input 220,466 · cached 217,440 · deduplicated 1,696 · output 368 · tools 12·873d59e0 · TTFT 8.2s · 76.2 tok/s · 5.7 tok/cycle
01:47:05 Started · request 186 · input 220,861 · cached 220,448 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
01:47:07 TTFT of request 186: 1375.37 ms: own prefill 1374.77, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.598083
01:47:13 Memory: in-service claim of request 186 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
01:47:40 Done · request 186 · input 220,861 · cached 220,448 · deduplicated 320 · output 2,276 · tools 12·873d59e0 · TTFT 1.4s · 68.4 tok/s · 4.5 tok/cycle
01:47:40 Started · request 187 · input 50,653 · cached 0 · reuse ended: KV matched 7,648 tokens past the last state · effort xhigh · thinking on
01:47:50 Memory: host claim needs 964.0 MiB: met, took cache 1035.0 (1035.0 MiB now, 0.0 later)
01:47:55 Memory: growth available; resource wait cleared
01:48:04 Memory: host claim needs 86.6 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
01:48:04 Memory: growth paused; waiting=0; suspended=0
01:48:09 Memory: growth available; resource wait cleared
01:48:14 Memory: host claim needs 173.8 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
01:48:14 Memory: growth paused; waiting=0; suspended=0
01:48:19 Memory: growth available; resource wait cleared
01:48:24 Memory: host claim needs 169.9 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
01:48:24 Memory: growth paused; waiting=0; suspended=0
01:48:28 Memory: growth available; resource wait cleared
01:48:34 Memory: host claim needs 6.0 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
01:48:34 Memory: growth paused; waiting=0; suspended=0
01:48:39 Memory: growth available; resource wait cleared
01:48:44 Memory: host claim needs 120.3 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
01:48:44 Memory: growth paused; waiting=0; suspended=0
01:48:49 Memory: growth available; resource wait cleared
01:49:04 Memory: host claim needs 110.7 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
01:49:04 Memory: growth paused; waiting=0; suspended=0
01:49:09 Memory: growth available; resource wait cleared
01:49:42 TTFT of request 187: 121645 ms: own prefill 120756, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 889.247
01:49:57 Done · request 187 · input 50,653 · cached 0 · deduplicated 7,648 · output 749 · tools 12·873d59e0 · TTFT 121.6s · 48.1 tok/s · 2.6 tok/cycle
01:49:58 Started · request 188 · input 52,713 · cached 50,624 · reuse ended: KV matched 768 tokens past the last state · effort xhigh · thinking on
01:50:03 TTFT of request 188: 5181.76 ms: own prefill 5181.11, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.652293
01:50:04 Memory: host claim needs 22.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:50:04 Memory: growth paused; waiting=0; suspended=0
01:50:05 Memory: growth available; resource wait cleared
01:50:06 Done · request 188 · input 52,713 · cached 50,624 · deduplicated 768 · output 213 · tools 12·873d59e0 · TTFT 5.2s · 58.7 tok/s · 3.5 tok/cycle
01:50:07 Started · request 189 · input 53,502 · cached 52,704 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
01:50:09 TTFT of request 189: 2118.81 ms: own prefill 2117.52, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.29454
01:50:11 Done · request 189 · input 53,502 · cached 52,704 · deduplicated 192 · output 162 · tools 12·873d59e0 · TTFT 2.1s · 79.5 tok/s · 4.6 tok/cycle
01:50:11 Started · request 190 · input 55,493 · cached 53,472 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:50:16 TTFT of request 190: 4930.2 ms: own prefill 4929.92, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.275042
01:50:57 Done · request 190 · input 55,493 · cached 53,472 · deduplicated 160 · output 1,874 · tools 12·873d59e0 · TTFT 4.9s · 45.8 tok/s · 2.5 tok/cycle
01:50:57 Started · request 191 · input 57,393 · cached 55,488 · reuse ended: KV matched 1,856 tokens past the last state · effort xhigh · thinking on
01:51:01 TTFT of request 191: 4631.99 ms: own prefill 4631.68, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.306083
01:51:05 Done · request 191 · input 57,393 · cached 55,488 · deduplicated 1,856 · output 233 · tools 12·873d59e0 · TTFT 4.6s · 61.6 tok/s · 3.5 tok/cycle
01:51:05 Started · request 192 · input 57,674 · cached 57,376 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:51:06 TTFT of request 192: 955.066 ms: own prefill 954.746, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.319791
01:51:07 Done · request 192 · input 57,674 · cached 57,376 · deduplicated 224 · output 83 · tools 12·873d59e0 · TTFT 1.0s · 58.6 tok/s · 3.3 tok/cycle
01:51:08 Started · request 193 · input 62,688 · cached 57,664 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
01:51:20 TTFT of request 193: 12893.3 ms: own prefill 12892.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.602084
01:51:21 Memory: host claim needs 91.8 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
01:51:21 Memory: growth paused; waiting=0; suspended=0
01:51:22 Memory: growth available; resource wait cleared
01:51:23 Memory: host claim needs 132.1 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
01:51:23 Memory: growth paused; waiting=0; suspended=0
01:51:23 Done · request 193 · input 62,688 · cached 57,664 · deduplicated 64 · output 211 · tools 12·873d59e0 · TTFT 12.9s · 77.1 tok/s · 4.7 tok/cycle
01:51:23 Started · request 194 · input 62,962 · cached 62,656 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:51:24 TTFT of request 194: 992.782 ms: own prefill 992.36, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.421751
01:51:24 Memory: growth available; resource wait cleared
01:51:27 Done · request 194 · input 62,962 · cached 62,656 · deduplicated 224 · output 171 · tools 12·873d59e0 · TTFT 1.0s · 58.8 tok/s · 3.5 tok/cycle
01:51:27 Started · request 195 · input 64,166 · cached 62,944 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:51:30 TTFT of request 195: 3115.78 ms: own prefill 3115.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.288751
01:51:36 Done · request 195 · input 64,166 · cached 62,944 · deduplicated 160 · output 387 · tools 12·873d59e0 · TTFT 3.1s · 63.9 tok/s · 3.7 tok/cycle
01:51:36 Started · request 196 · input 67,490 · cached 64,160 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
01:51:45 TTFT of request 196: 8251.3 ms: own prefill 8250.85, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.453835
01:51:51 Done · request 196 · input 67,490 · cached 64,160 · deduplicated 384 · output 316 · tools 12·873d59e0 · TTFT 8.3s · 48.6 tok/s · 2.7 tok/cycle
01:51:51 Started · request 197 · input 69,676 · cached 67,456 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
01:51:57 TTFT of request 197: 5741.71 ms: own prefill 5741.23, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.482834
01:52:00 Memory: host claim needs 32.0 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:52:00 Memory: growth paused; waiting=0; suspended=0
01:52:01 Memory: growth available; resource wait cleared
01:52:06 Done · request 197 · input 69,676 · cached 67,456 · deduplicated 320 · output 457 · tools 12·873d59e0 · TTFT 5.7s · 51.0 tok/s · 3.0 tok/cycle
01:52:06 Started · request 198 · input 70,757 · cached 69,664 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
01:52:09 TTFT of request 198: 2900.3 ms: own prefill 2899.79, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.511833
01:52:13 Done · request 198 · input 70,757 · cached 69,664 · deduplicated 448 · output 242 · tools 12·873d59e0 · TTFT 2.9s · 64.5 tok/s · 4.0 tok/cycle
01:52:13 Started · request 199 · input 71,740 · cached 70,752 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
01:52:15 TTFT of request 199: 2607.79 ms: own prefill 2607.47, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.315208
01:52:22 Memory: host claim needs 34.9 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
01:52:22 Memory: growth paused; waiting=0; suspended=0
01:52:23 Memory: growth available; resource wait cleared
01:52:44 Memory: host claim needs 1.1 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:52:44 Memory: growth paused; waiting=0; suspended=0
01:52:45 Memory: host claim needs 163.5 MiB: met, took cache 0.0 (169.7 MiB now, 0.0 later)
01:52:45 Memory: growth available; resource wait cleared
01:53:09 Memory: host claim needs 18.2 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:53:09 Memory: growth paused; waiting=0; suspended=0
01:53:10 Memory: growth available; resource wait cleared
01:53:33 Done · request 199 · input 71,740 · cached 70,752 · deduplicated 224 · output 4,515 · tools 12·873d59e0 · TTFT 2.6s · 58.3 tok/s · 3.4 tok/cycle
01:53:33 Started · request 200 · input 76,280 · cached 71,712 · reuse ended: KV matched 2,848 tokens past the last state · effort xhigh · thinking on
01:53:44 TTFT of request 200: 11093 ms: own prefill 11092.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.741292
01:53:50 Done · request 200 · input 76,280 · cached 71,712 · deduplicated 2,848 · output 409 · tools 12·873d59e0 · TTFT 11.1s · 63.9 tok/s · 4.0 tok/cycle
01:53:51 Started · request 201 · input 76,717 · cached 76,256 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
01:53:52 TTFT of request 201: 1390.51 ms: own prefill 1389.11, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.39575
01:53:55 Done · request 201 · input 76,717 · cached 76,256 · deduplicated 416 · output 167 · tools 12·873d59e0 · TTFT 1.4s · 65.3 tok/s · 4.1 tok/cycle
01:53:55 Started · request 202 · input 76,912 · cached 76,704 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:53:55 TTFT of request 202: 797.571 ms: own prefill 796.254, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.31717
01:54:24 Done · request 202 · input 76,912 · cached 76,704 · deduplicated 160 · output 1,219 · tools 12·873d59e0 · TTFT 0.8s · 43.4 tok/s · 2.5 tok/cycle
01:54:24 Started · request 203 · input 79,026 · cached 76,896 · reuse ended: KV matched 1,216 tokens past the last state · effort xhigh · thinking on
01:54:29 TTFT of request 203: 5427.52 ms: own prefill 5427.07, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.447792
01:54:29 Memory: host claim needs 66.5 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
01:54:29 Memory: growth paused; waiting=0; suspended=0
01:54:30 Memory: host claim needs 43.1 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
01:54:31 Memory: growth available; resource wait cleared
01:54:31 Done · request 203 · input 79,026 · cached 76,896 · deduplicated 1,216 · output 146 · tools 12·873d59e0 · TTFT 5.4s · 63.0 tok/s · 3.9 tok/cycle
01:54:31 Started · request 204 · input 79,247 · cached 79,008 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:54:32 TTFT of request 204: 818.318 ms: own prefill 817.793, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.52475
01:54:32 Memory: host claim needs 101.8 MiB: met, took cache 0.0 (101.8 MiB now, 0.0 later)
01:54:32 Memory: growth paused; waiting=0; suspended=0
01:54:34 Memory: growth available; resource wait cleared
01:54:35 Done · request 204 · input 79,247 · cached 79,008 · deduplicated 160 · output 161 · tools 12·873d59e0 · TTFT 0.8s · 54.9 tok/s · 3.2 tok/cycle
01:54:35 Started · request 205 · input 80,414 · cached 79,232 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
01:54:38 TTFT of request 205: 3084.6 ms: own prefill 3084.22, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.383959
01:54:47 Done · request 205 · input 80,414 · cached 79,232 · deduplicated 160 · output 457 · tools 12·873d59e0 · TTFT 3.1s · 51.2 tok/s · 3.0 tok/cycle
01:56:44 Memory: host claim needs 6.7 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:56:44 Memory: growth paused; waiting=0; suspended=0
01:56:46 Memory: growth available; resource wait cleared
01:58:00 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:58:00 Memory: growth paused; waiting=0; suspended=0
01:58:01 Memory: growth available; resource wait cleared
01:58:01 Started · request 206 · input 81,144 · cached 80,384 · reuse ended: prompt parts from the cache at 80,384 · effort xhigh · thinking on
01:58:03 TTFT of request 206: 2038.94 ms: own prefill 2038.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.511208
01:58:13 Done · request 206 · input 81,144 · cached 80,384 · output 497 · tools 12·873d59e0 · TTFT 2.0s · 52.4 tok/s · 3.1 tok/cycle
01:58:13 Started · request 207 · input 81,896 · cached 81,120 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
01:58:15 TTFT of request 207: 2092.14 ms: own prefill 2091.78, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.358625
01:58:26 Done · request 207 · input 81,896 · cached 81,120 · deduplicated 512 · output 529 · tools 12·873d59e0 · TTFT 2.1s · 47.4 tok/s · 2.8 tok/cycle
01:58:26 Started · request 208 · input 82,898 · cached 81,888 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
01:58:29 TTFT of request 208: 2643.33 ms: own prefill 2642.95, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.387583
01:58:29 Memory: host claim needs 16.0 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:58:29 Memory: growth paused; waiting=0; suspended=0
01:58:30 Memory: growth available; resource wait cleared
01:58:30 Done · request 208 · input 82,898 · cached 81,888 · deduplicated 512 · output 133 · tools 12·873d59e0 · TTFT 2.6s · 71.4 tok/s · 4.6 tok/cycle
01:58:30 Started · request 209 · input 83,462 · cached 82,880 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
01:58:32 TTFT of request 209: 1707.54 ms: own prefill 1707.09, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.450708
01:58:33 Memory: host claim needs 15.0 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:58:33 Memory: growth paused; waiting=0; suspended=0
01:58:34 Memory: growth available; resource wait cleared
01:58:37 Done · request 209 · input 83,462 · cached 82,880 · deduplicated 128 · output 254 · tools 12·873d59e0 · TTFT 1.7s · 57.1 tok/s · 3.5 tok/cycle
01:58:37 Started · request 210 · input 83,896 · cached 83,456 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
01:58:38 TTFT of request 210: 1342.67 ms: own prefill 1342.19, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.479208
01:59:22 Done · request 210 · input 83,896 · cached 83,456 · deduplicated 256 · output 2,724 · tools 12·873d59e0 · TTFT 1.3s · 61.5 tok/s · 3.7 tok/cycle
01:59:22 Started · request 211 · input 86,647 · cached 83,872 · reuse ended: KV matched 2,720 tokens past the last state · effort xhigh · thinking on
01:59:29 TTFT of request 211: 6904.48 ms: own prefill 6904.01, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.467375
01:59:40 Done · request 211 · input 86,647 · cached 83,872 · deduplicated 2,720 · output 564 · tools 12·873d59e0 · TTFT 6.9s · 50.5 tok/s · 3.0 tok/cycle
01:59:41 Started · request 212 · input 88,502 · cached 86,624 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
01:59:45 TTFT of request 212: 4727.09 ms: own prefill 4726.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.396791
01:59:52 Done · request 212 · input 88,502 · cached 86,624 · deduplicated 576 · output 362 · tools 12·873d59e0 · TTFT 4.7s · 53.4 tok/s · 3.1 tok/cycle
01:59:52 Started · request 213 · input 89,468 · cached 88,480 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
01:59:55 TTFT of request 213: 2622.1 ms: own prefill 2621.64, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.458083
01:59:55 Memory: host claim needs 30.3 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:59:55 Memory: growth paused; waiting=0; suspended=0
01:59:56 Memory: host claim needs 17.3 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
01:59:57 Memory: growth available; resource wait cleared
02:00:10 Memory: host claim needs 18.2 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:00:10 Memory: growth paused; waiting=0; suspended=0
02:00:10 Memory: growth available; resource wait cleared
02:00:11 Memory: host claim needs 36.1 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
02:00:11 Memory: growth paused; waiting=0; suspended=0
02:00:12 Memory: growth available; resource wait cleared
02:00:48 Done · request 213 · input 89,468 · cached 88,480 · deduplicated 352 · output 3,917 · tools 12·873d59e0 · TTFT 2.6s · 72.9 tok/s · 4.6 tok/cycle
02:00:49 Started · request 214 · input 93,413 · cached 89,440 · reuse ended: KV matched 3,936 tokens past the last state · effort xhigh · thinking on
02:00:58 TTFT of request 214: 9713.12 ms: own prefill 9712.53, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.588791
02:01:02 Done · request 214 · input 93,413 · cached 89,440 · deduplicated 3,936 · output 257 · tools 12·873d59e0 · TTFT 9.7s · 74.8 tok/s · 4.9 tok/cycle
02:01:02 Started · request 215 · input 93,698 · cached 93,408 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:01:03 TTFT of request 215: 998.12 ms: own prefill 997.732, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.388167
02:01:13 Done · request 215 · input 93,698 · cached 93,408 · deduplicated 256 · output 896 · tools 12·873d59e0 · TTFT 1.0s · 86.8 tok/s · 5.7 tok/cycle
02:01:13 Started · request 216 · input 94,622 · cached 93,664 · reuse ended: KV matched 928 tokens past the last state · effort xhigh · thinking on
02:01:16 TTFT of request 216: 2570.41 ms: own prefill 2569.94, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.470959
02:01:21 Done · request 216 · input 94,622 · cached 93,664 · deduplicated 928 · output 275 · tools 12·873d59e0 · TTFT 2.6s · 54.3 tok/s · 3.3 tok/cycle
02:01:21 Started · request 217 · input 95,682 · cached 94,592 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:01:24 TTFT of request 217: 2882.91 ms: own prefill 2882.44, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.469124
02:01:26 Done · request 217 · input 95,682 · cached 94,592 · deduplicated 288 · output 118 · tools 12·873d59e0 · TTFT 2.9s · 60.0 tok/s · 3.8 tok/cycle
02:01:26 Started · request 218 · input 96,592 · cached 95,648 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:01:28 TTFT of request 218: 2509.97 ms: own prefill 2509.53, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.434458
02:01:43 Done · request 218 · input 96,592 · cached 95,648 · deduplicated 128 · output 997 · tools 12·873d59e0 · TTFT 2.5s · 69.4 tok/s · 4.4 tok/cycle
02:01:43 Started · request 219 · input 97,617 · cached 96,576 · reuse ended: KV matched 992 tokens past the last state · effort xhigh · thinking on
02:01:46 TTFT of request 219: 2742.48 ms: own prefill 2742.05, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.425917
02:01:48 Done · request 219 · input 97,617 · cached 96,576 · deduplicated 672 · output 217 · tools 12·873d59e0 · TTFT 2.7s · 83.1 tok/s · 5.8 tok/cycle
02:01:48 Started · request 220 · input 97,862 · cached 97,600 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
02:01:49 TTFT of request 220: 940.668 ms: own prefill 939.678, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.989584
02:01:49 Memory: host claim needs 169.7 MiB: met, took cache 0.0 (169.7 MiB now, 0.0 later)
02:01:49 Memory: growth paused; waiting=0; suspended=0
02:01:51 Done · request 220 · input 97,862 · cached 97,600 · deduplicated 224 · output 141 · tools 12·873d59e0 · TTFT 0.9s · 64.8 tok/s · 4.0 tok/cycle
02:01:51 Started · request 221 · input 98,084 · cached 97,856 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:01:52 TTFT of request 221: 825.513 ms: own prefill 824.105, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.40804
02:01:52 Memory: growth available; resource wait cleared
02:01:54 Done · request 221 · input 98,084 · cached 97,856 · deduplicated 128 · output 117 · tools 12·873d59e0 · TTFT 0.8s · 79.9 tok/s · 5.5 tok/cycle
02:01:54 Started · request 222 · input 98,229 · cached 98,048 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:01:55 TTFT of request 222: 760.826 ms: own prefill 760.372, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.453542
02:01:55 Memory: host claim needs 50.7 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
02:01:55 Memory: growth paused; waiting=0; suspended=0
02:01:55 Memory: growth available; resource wait cleared
02:01:56 Done · request 222 · input 98,229 · cached 98,048 · deduplicated 128 · output 118 · tools 12·873d59e0 · TTFT 0.8s · 91.1 tok/s · 6.5 tok/cycle
02:01:56 Started · request 223 · input 98,375 · cached 98,208 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:01:57 TTFT of request 223: 745.924 ms: own prefill 744.694, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.22992
02:02:01 Memory: growth paused; waiting=0; suspended=0
02:02:02 Memory: growth available; resource wait cleared
02:03:05 Done · request 223 · input 98,375 · cached 98,208 · deduplicated 128 · output 4,455 · tools 12·873d59e0 · TTFT 0.7s · 65.1 tok/s · 4.0 tok/cycle
02:03:05 Started · request 224 · input 102,974 · cached 98,368 · reuse ended: KV matched 4,448 tokens past the last state · effort xhigh · thinking on
02:03:17 TTFT of request 224: 11340.1 ms: own prefill 11339.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.68525
02:03:19 Done · request 224 · input 102,974 · cached 98,368 · deduplicated 4,448 · output 147 · tools 12·873d59e0 · TTFT 11.3s · 69.9 tok/s · 4.3 tok/cycle
02:03:19 Started · request 225 · input 103,656 · cached 102,944 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:03:21 TTFT of request 225: 2018.41 ms: own prefill 1994.87, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 23.534
02:03:21 Memory: host claim needs 53.0 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
02:03:21 Memory: growth paused; waiting=0; suspended=0
02:03:23 Memory: growth available; resource wait cleared
02:03:23 Memory: growth paused; waiting=0; suspended=0
02:03:25 Memory: growth available; resource wait cleared
02:03:31 Done · request 225 · input 103,656 · cached 102,944 · deduplicated 96 · output 511 · tools 12·873d59e0 · TTFT 2.0s · 52.0 tok/s · 3.1 tok/cycle
02:03:31 Started · request 226 · input 105,025 · cached 103,648 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
02:03:35 TTFT of request 226: 3554.1 ms: own prefill 3553.55, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.552626
02:03:48 Done · request 226 · input 105,025 · cached 103,648 · deduplicated 512 · output 690 · tools 12·873d59e0 · TTFT 3.6s · 50.3 tok/s · 2.9 tok/cycle
02:03:48 Started · request 227 · input 106,382 · cached 104,992 · reuse ended: KV matched 704 tokens past the last state · effort xhigh · thinking on
02:03:52 TTFT of request 227: 3598.81 ms: own prefill 3598.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.440833
02:03:53 Memory: host claim needs 0.5 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:03:53 Memory: growth paused; waiting=0; suspended=0
02:03:54 Memory: growth available; resource wait cleared
02:03:54 Memory: in-service claim of request 227 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:03:55 Memory: growth paused; waiting=0; suspended=0
02:03:55 Done · request 227 · input 106,382 · cached 104,992 · deduplicated 96 · output 198 · tools 12·873d59e0 · TTFT 3.6s · 66.3 tok/s · 4.1 tok/cycle
02:03:55 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:03:55 Started · request 228 · input 106,882 · cached 106,368 · reuse ended: prompt parts from the cache at 106,368 · effort xhigh · thinking on
02:03:57 TTFT of request 228: 1549.28 ms: own prefill 1548.92, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.365209
02:03:57 Memory: growth available; resource wait cleared
02:03:57 Memory: growth paused; waiting=0; suspended=0
02:03:58 Done · request 228 · input 106,882 · cached 106,368 · output 97 · tools 12·873d59e0 · TTFT 1.5s · 67.2 tok/s · 4.0 tok/cycle
02:03:58 Memory: growth available; resource wait cleared
02:03:58 Started · request 229 · input 107,974 · cached 106,848 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:04:01 TTFT of request 229: 3010.09 ms: own prefill 3009.67, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.413707
02:04:03 Memory: growth paused; waiting=0; suspended=0
02:04:04 Memory: growth available; resource wait cleared
02:04:04 Memory: growth paused; waiting=0; suspended=0
02:04:06 Memory: growth available; resource wait cleared
02:04:09 Done · request 229 · input 107,974 · cached 106,848 · deduplicated 128 · output 400 · tools 12·873d59e0 · TTFT 3.0s · 53.2 tok/s · 3.2 tok/cycle
02:04:09 Started · request 230 · input 109,532 · cached 107,968 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
02:04:13 TTFT of request 230: 4014.74 ms: own prefill 4014.33, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.404916
02:04:13 Memory: growth paused; waiting=0; suspended=0
02:04:14 Memory: growth available; resource wait cleared
02:04:23 Done · request 230 · input 109,532 · cached 107,968 · deduplicated 384 · output 518 · tools 12·873d59e0 · TTFT 4.0s · 53.2 tok/s · 3.1 tok/cycle
02:04:23 Started · request 231 · input 110,237 · cached 109,504 · reuse ended: KV matched 544 tokens past the last state · effort xhigh · thinking on
02:04:25 TTFT of request 231: 1998.94 ms: own prefill 1998.44, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.504374
02:04:25 Memory: growth paused; waiting=0; suspended=0
02:04:27 Done · request 231 · input 110,237 · cached 109,504 · deduplicated 544 · output 150 · tools 12·873d59e0 · TTFT 2.0s · 64.2 tok/s · 3.8 tok/cycle
02:04:27 Started · request 232 · input 110,395 · cached 110,208 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:04:28 TTFT of request 232: 736.044 ms: own prefill 735.604, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.439249
02:04:28 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:04:29 Memory: growth available; resource wait cleared
02:04:30 Memory: growth paused; waiting=0; suspended=0
02:04:31 Memory: growth available; resource wait cleared
02:04:32 Memory: growth paused; waiting=0; suspended=0
02:04:33 Memory: growth available; resource wait cleared
02:04:37 Done · request 232 · input 110,395 · cached 110,208 · deduplicated 128 · output 425 · tools 12·873d59e0 · TTFT 0.7s · 48.4 tok/s · 2.8 tok/cycle
02:04:37 Started · request 233 · input 110,847 · cached 110,368 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
02:04:38 TTFT of request 233: 1393.39 ms: own prefill 1390.71, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.67933
02:04:39 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:04:39 Memory: growth paused; waiting=0; suspended=0
02:04:40 Done · request 233 · input 110,847 · cached 110,368 · deduplicated 448 · output 116 · tools 12·873d59e0 · TTFT 1.4s · 71.9 tok/s · 4.6 tok/cycle
02:04:40 Memory: growth available; resource wait cleared
02:04:40 Started · request 234 · input 111,054 · cached 110,816 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:04:41 TTFT of request 234: 821.436 ms: own prefill 819.133, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.30304
02:04:41 Memory: growth paused; waiting=0; suspended=0
02:04:42 Memory: growth available; resource wait cleared
02:04:42 Done · request 234 · input 111,054 · cached 110,816 · deduplicated 128 · output 115 · tools 12·873d59e0 · TTFT 0.8s · 78.4 tok/s · 5.0 tok/cycle
02:04:42 Started · request 235 · input 111,517 · cached 111,040 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:04:44 TTFT of request 235: 1406.66 ms: own prefill 1404.35, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.31321
02:04:44 Memory: growth paused; waiting=0; suspended=0
02:04:45 Memory: growth available; resource wait cleared
02:04:46 Memory: growth paused; waiting=0; suspended=0
02:04:48 Memory: growth available; resource wait cleared
02:04:48 Done · request 235 · input 111,517 · cached 111,040 · deduplicated 128 · output 280 · tools 12·873d59e0 · TTFT 1.4s · 57.2 tok/s · 3.5 tok/cycle
02:04:49 Started · request 236 · input 111,824 · cached 111,488 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:04:50 TTFT of request 236: 1124.32 ms: own prefill 1122.45, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.86988
02:04:51 Done · request 236 · input 111,824 · cached 111,488 · deduplicated 288 · output 142 · tools 12·873d59e0 · TTFT 1.1s · 91.6 tok/s · 6.7 tok/cycle
02:04:51 Started · request 237 · input 111,993 · cached 111,808 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:04:52 TTFT of request 237: 764.205 ms: own prefill 762.299, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.90617
02:04:52 Memory: host claim needs 12.8 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:04:52 Memory: growth paused; waiting=0; suspended=0
02:04:53 Memory: growth available; resource wait cleared
02:05:02 Done · request 237 · input 111,993 · cached 111,808 · deduplicated 128 · output 452 · tools 12·873d59e0 · TTFT 0.8s · 44.4 tok/s · 2.6 tok/cycle
02:05:02 Started · request 238 · input 112,463 · cached 111,968 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
02:05:04 TTFT of request 238: 1448.14 ms: own prefill 1445.75, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.39392
02:05:06 Done · request 238 · input 112,463 · cached 111,968 · deduplicated 448 · output 148 · tools 12·873d59e0 · TTFT 1.4s · 62.7 tok/s · 3.9 tok/cycle
02:05:06 Started · request 239 · input 113,241 · cached 112,448 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:05:09 TTFT of request 239: 2240.1 ms: own prefill 2239.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.609916
02:05:09 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:05:09 Memory: growth paused; waiting=0; suspended=0
02:05:10 Memory: growth available; resource wait cleared
02:05:10 Memory: growth paused; waiting=0; suspended=0
02:05:11 Memory: growth available; resource wait cleared
02:05:33 Memory: growth paused; waiting=0; suspended=0
02:05:35 Memory: growth available; resource wait cleared
02:05:36 Memory: growth paused; waiting=0; suspended=0
02:05:38 Memory: growth available; resource wait cleared
02:05:43 Memory: growth paused; waiting=0; suspended=0
02:05:45 Memory: growth available; resource wait cleared
02:05:45 Memory: growth paused; waiting=0; suspended=0
02:05:47 Memory: growth available; resource wait cleared
02:05:47 Memory: growth paused; waiting=0; suspended=0
02:05:49 Memory: growth available; resource wait cleared
02:05:49 Memory: growth paused; waiting=0; suspended=0
02:05:51 Memory: growth available; resource wait cleared
02:05:51 Memory: growth paused; waiting=0; suspended=0
02:05:53 Memory: growth available; resource wait cleared
02:05:54 Memory: growth paused; waiting=0; suspended=0
02:05:56 Memory: growth available; resource wait cleared
02:05:57 Memory: growth paused; waiting=0; suspended=0
02:05:59 Memory: growth available; resource wait cleared
02:06:00 Memory: growth paused; waiting=0; suspended=0
02:06:03 Memory: growth available; resource wait cleared
02:06:04 Memory: growth paused; waiting=0; suspended=0
02:06:05 Memory: growth available; resource wait cleared
02:06:05 Done · request 239 · input 113,241 · cached 112,448 · deduplicated 160 · output 2,658 · tools 12·873d59e0 · TTFT 2.2s · 46.8 tok/s · 2.7 tok/cycle
02:06:05 Started · request 240 · input 116,601 · cached 113,216 · reuse ended: KV matched 2,656 tokens past the last state · effort xhigh · thinking on
02:06:14 TTFT of request 240: 8466.28 ms: own prefill 8465.39, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.886167
02:06:14 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:06:14 Memory: growth paused; waiting=0; suspended=0
02:06:16 Memory: growth available; resource wait cleared
02:07:01 Memory: growth paused; waiting=0; suspended=0
02:07:03 Memory: growth available; resource wait cleared
02:07:03 Memory: growth paused; waiting=0; suspended=0
02:07:05 Memory: growth available; resource wait cleared
02:07:10 Memory: growth paused; waiting=0; suspended=0
02:07:10 Done · request 240 · input 116,601 · cached 113,216 · deduplicated 2,656 · output 3,102 · tools 12·873d59e0 · TTFT 8.5s · 55.3 tok/s ·
 3.2 tok/cycle
02:07:10 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:07:10 Started · request 241 · input 119,730 · cached 116,576 · reuse ended: prompt parts from the cache at 116,576 · effort xhigh · thinking on
02:07:15 Memory: growth available; resource wait cleared
02:07:18 TTFT of request 241: 7937.42 ms: own prefill 7936.74, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.682918
02:07:19 Memory: growth paused; waiting=0; suspended=0
02:07:20 Memory: growth available; resource wait cleared
02:07:21 Memory: growth paused; waiting=0; suspended=0
02:07:23 Memory: growth available; resource wait cleared
02:07:24 Memory: growth paused; waiting=0; suspended=0
02:07:26 Memory: growth available; resource wait cleared
02:07:26 Memory: growth paused; waiting=0; suspended=0
02:07:28 Memory: growth available; resource wait cleared
02:07:28 Memory: growth paused; waiting=0; suspended=0
02:07:30 Memory: growth available; resource wait cleared
02:07:31 Memory: growth paused; waiting=0; suspended=0
02:07:34 Memory: growth available; resource wait cleared
02:07:34 Memory: growth paused; waiting=0; suspended=0
02:07:36 Memory: growth available; resource wait cleared
02:07:36 Memory: growth paused; waiting=0; suspended=0
02:07:38 Memory: growth available; resource wait cleared
02:07:38 Memory: growth paused; waiting=0; suspended=0
02:07:40 Memory: growth available; resource wait cleared
02:07:41 Memory: growth paused; waiting=0; suspended=0
02:07:43 Memory: growth available; resource wait cleared
02:07:44 Memory: growth paused; waiting=0; suspended=0
02:07:44 Done · request 241 · input 119,730 · cached 116,576 · output 1,208 · tools 12·873d59e0 · TTFT 7.9s · 45.9 tok/s · 2.6 tok/cycle
02:07:45 Started · request 242 · input 122,332 · cached 119,712 · reuse ended: KV matched 1,216 tokens past the last state · effort xhigh · thinking on
02:07:50 Memory: growth available; resource wait cleared
02:07:51 TTFT of request 242: 6737.48 ms: own prefill 6736.88, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.6015
02:07:52 Memory: growth paused; waiting=0; suspended=0
02:07:54 Memory: growth available; resource wait cleared
02:07:54 Memory: growth paused; waiting=0; suspended=0
02:07:57 Memory: growth available; resource wait cleared
02:07:58 Memory: growth paused; waiting=0; suspended=0
02:08:02 Done · request 242 · input 122,332 · cached 119,712 · deduplicated 1,120 · output 510 · tools 12·873d59e0 · TTFT 6.7s · 47.9 tok/s · 2.8 tok/cycle
02:08:02 Started · request 243 · input 124,391 · cached 122,304 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
02:08:02 Memory: in-service claim of request 243 needs 103.5 MiB, 62 pages: met past the host (0.0 MiB now, 0.0 later)
02:08:07 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:08:07 TTFT of request 243: 5415.61 ms: own prefill 5414.84, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.763958
02:08:15 Memory: growth available; resource wait cleared
02:08:16 Memory: growth paused; waiting=0; suspended=0
02:08:17 Memory: growth available; resource wait cleared
02:08:18 Memory: growth paused; waiting=0; suspended=0
02:08:20 Memory: growth available; resource wait cleared
02:08:21 Memory: growth paused; waiting=0; suspended=0
02:08:23 Memory: growth available; resource wait cleared
02:08:24 Memory: growth paused; waiting=0; suspended=0
02:08:25 Memory: growth available; resource wait cleared
02:08:26 Memory: growth paused; waiting=0; suspended=0
02:09:35 Memory: in-service claim of request 243 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:10:09 Done · request 243 · input 124,391 · cached 122,304 · deduplicated 512 · output 9,446 · tools 12·873d59e0 · TTFT 5.4s · 77.8 tok/s · 4.9 tok/cycle
02:10:09 Started · request 244 · input 133,864 · cached 124,384 · reuse ended: KV matched 5,632 tokens past the last state · effort xhigh · thinking on
02:10:33 TTFT of request 244: 23916.8 ms: own prefill 23910.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 6.50742
02:10:44 Done · request 244 · input 133,864 · cached 124,384 · deduplicated 5,632 · output 581 · tools 12·873d59e0 · TTFT 23.9s · 52.9 tok/s · 3.1 tok/cycle
02:10:44 Started · request 245 · input 135,548 · cached 133,856 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
02:10:48 TTFT of request 245: 4423.02 ms: own prefill 4422.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.456666
02:10:56 Done · request 245 · input 135,548 · cached 133,856 · deduplicated 576 · output 391 · tools 12·873d59e0 · TTFT 4.4s · 50.5 tok/s · 2.9 tok/cycle
02:10:56 Started · request 246 · input 135,967 · cached 135,520 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
02:10:58 TTFT of request 246: 1355.76 ms: own prefill 1355.35, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.413751
02:10:59 Done · request 246 · input 135,967 · cached 135,520 · deduplicated 416 · output 135 · tools 12·873d59e0 · TTFT 1.4s · 72.4 tok/s · 4.4 tok/cycle
02:11:00 Started · request 247 · input 136,456 · cached 135,936 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:11:01 TTFT of request 247: 1627.34 ms: own prefill 1626.92, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.421041
02:11:59 Memory: in-service claim of request 247 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:12:12 Done · request 247 · input 136,456 · cached 135,936 · deduplicated 160 · output 3,413 · tools 12·873d59e0 · TTFT 1.6s · 48.4 tok/s · 2.8 tok/cycle
02:12:12 Started · request 248 · input 139,943 · cached 136,448 · reuse ended: KV matched 3,392 tokens past the last state · effort xhigh · thinking on
02:12:21 TTFT of request 248: 8739.8 ms: own prefill 8739.22, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.587333
02:12:31 Done · request 248 · input 139,943 · cached 136,448 · deduplicated 3,392 · output 558 · tools 12·873d59e0 · TTFT 8.7s · 52.9 tok/s · 3.1 tok/cycle
02:12:31 Started · request 249 · input 141,433 · cached 139,936 · reuse ended: KV matched 544 tokens past the last state · effort xhigh · thinking on
02:12:35 TTFT of request 249: 3898.58 ms: own prefill 3898.13, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.457791
02:12:52 Done · request 249 · input 141,433 · cached 139,936 · deduplicated 544 · output 1,150 · tools 12·873d59e0 · TTFT 3.9s · 67.0 tok/s · 4.1 tok/cycle
02:12:53 Started · request 250 · input 142,610 · cached 141,408 · reuse ended: KV matched 1,152 tokens past the last state · effort xhigh · thinking on
02:12:56 TTFT of request 250: 3156.45 ms: own prefill 3155.99, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.461292
02:12:57 Done · request 250 · input 142,610 · cached 141,408 · deduplicated 1,152 · output 71 · tools 12·873d59e0 · TTFT 3.2s · 66.1 tok/s · 4.1 tok/cycle
02:12:57 Started · request 251 · input 142,803 · cached 142,592 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
02:12:58 TTFT of request 251: 811.59 ms: own prefill 809.309, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.28125
02:13:01 Done · request 251 · input 142,803 · cached 142,592 · deduplicated 64 · output 182 · tools 12·873d59e0 · TTFT 0.8s · 59.3 tok/s · 3.8 tok/cycle
02:13:01 Started · request 252 · input 143,314 · cached 142,784 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
02:13:02 TTFT of request 252: 1605.87 ms: own prefill 1605.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.440416
02:13:05 Done · request 252 · input 143,314 · cached 142,784 · deduplicated 192 · output 158 · tools 12·873d59e0 · TTFT 1.6s · 66.6 tok/s · 4.0 tok/cycle
02:13:05 Started · request 253 · input 143,799 · cached 143,296 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:13:06 TTFT of request 253: 1493.25 ms: own prefill 1492.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.446083
02:13:09 Done · request 253 · input 143,799 · cached 143,296 · deduplicated 160 · output 198 · tools 12·873d59e0 · TTFT 1.5s · 63.4 tok/s · 4.0 tok/cycle
02:13:10 Started · request 254 · input 144,024 · cached 143,776 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
02:13:10 TTFT of request 254: 886.425 ms: own prefill 884.268, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.15717
02:13:13 Done · request 254 · input 144,024 · cached 143,776 · deduplicated 192 · output 282 · tools 12·873d59e0 · TTFT 0.9s · 96.3 tok/s · 6.5 tok/cycle
02:13:14 Started · request 255 · input 144,333 · cached 144,000 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:13:15 TTFT of request 255: 1108.03 ms: own prefill 1107.57, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.455374
02:13:54 Done · request 255 · input 144,333 · cached 144,000 · deduplicated 288 · output 2,207 · tools 12·873d59e0 · TTFT 1.1s · 56.6 tok/s · 3.4 tok/cycle
02:13:54 Started · request 256 · input 146,987 · cached 144,320 · reuse ended: KV matched 2,208 tokens past the last state · effort xhigh · thinking on
02:14:01 TTFT of request 256: 6923.62 ms: own prefill 6922.77, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.855209
02:14:08 Memory: in-service claim of request 256 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:14:12 Done · request 256 · input 146,987 · cached 144,320 · deduplicated 1,088 · output 701 · tools 12·873d59e0 · TTFT 6.9s · 61.6 tok/s · 3.8 tok/cycle
02:14:12 Started · request 257 · input 148,621 · cached 146,976 · reuse ended: KV matched 704 tokens past the last state · effort xhigh · thinking on
02:14:17 TTFT of request 257: 4341.85 ms: own prefill 4341.27, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.577459
02:14:26 Done · request 257 · input 148,621 · cached 146,976 · deduplicated 704 · output 511 · tools 12·873d59e0 · TTFT 4.3s · 52.6 tok/s · 3.1 tok/cycle
02:14:26 Started · request 258 · input 149,931 · cached 148,608 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
02:14:30 TTFT of request 258: 3483.65 ms: own prefill 3482.93, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.720207
02:14:37 Done · request 258 · input 149,931 · cached 148,608 · deduplicated 512 · output 386 · tools 12·873d59e0 · TTFT 3.5s · 53.1 tok/s · 3.1 tok/cycle
02:14:37 Started · request 259 · input 150,700 · cached 149,920 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
02:14:39 TTFT of request 259: 2168.12 ms: own prefill 2167.66, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.458209
02:14:44 Done · request 259 · input 150,700 · cached 149,920 · deduplicated 384 · output 444 · tools 12·873d59e0 · TTFT 2.2s · 90.6 tok/s · 6.1 tok/cycle
02:14:44 Started · request 260 · input 151,171 · cached 150,688 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
02:14:46 TTFT of request 260: 1459.03 ms: own prefill 1456.76, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.26613
02:15:41 Memory: in-service claim of request 260 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:15:57 Done · request 260 · input 151,171 · cached 150,688 · deduplicated 448 · output 6,022 · tools 12·873d59e0 · TTFT 1.5s · 84.8 tok/s · 5.7 tok/cycle
02:15:57 Started · request 261 · input 157,220 · cached 151,136 · reuse ended: KV matched 6,048 tokens past the last state · effort xhigh · thinking on
02:16:12 TTFT of request 261: 15235 ms: own prefill 15234.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.731917
02:16:14 Done · request 261 · input 157,220 · cached 151,136 · deduplicated 6,048 · output 132 · tools 12·873d59e0 · TTFT 15.2s · 80.6 tok/s · 5.7 tok/cycle
02:16:14 Started · request 262 · input 157,379 · cached 157,184 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:16:15 TTFT of request 262: 785.693 ms: own prefill 785.077, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.616125
02:16:20 Done · request 262 · input 157,379 · cached 157,184 · deduplicated 160 · output 327 · tools 12·873d59e0 · TTFT 0.8s · 60.2 tok/s · 3.8 tok/cycle
02:16:20 Started · request 263 · input 157,733 · cached 157,344 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
02:16:22 TTFT of request 263: 1263.89 ms: own prefill 1263.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.693834
02:16:27 Done · request 263 · input 157,733 · cached 157,344 · deduplicated 352 · output 284 · tools 12·873d59e0 · TTFT 1.3s · 54.5 tok/s · 3.3 tok/cycle
02:16:27 Started · request 264 · input 158,079 · cached 157,728 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:16:28 TTFT of request 264: 1131.66 ms: own prefill 1131.16, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.495458
02:17:29 Done · request 264 · input 158,079 · cached 157,728 · deduplicated 288 · output 4,004 · tools 12·873d59e0 · TTFT 1.1s · 66.0 tok/s · 4.1 tok/cycle
02:17:29 Started · request 265 · input 162,110 · cached 158,048 · reuse ended: KV matched 4,032 tokens past the last state · effort xhigh · thinking on
02:17:39 TTFT of request 265: 10268.7 ms: own prefill 10268.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.64479
02:17:44 Done · request 265 · input 162,110 · cached 158,048 · deduplicated 3,744 · output 313 · tools 12·873d59e0 · TTFT 10.3s · 61.5 tok/s · 3.9 tok/cycle
02:17:44 Started · request 266 · input 162,450 · cached 162,080 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:17:46 TTFT of request 266: 1211.62 ms: own prefill 1211.15, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.465251
02:17:47 Done · request 266 · input 162,450 · cached 162,080 · deduplicated 320 · output 75 · tools 12·873d59e0 · TTFT 1.2s · 72.1 tok/s · 4.9 tok/cycle
02:17:47 Started · request 267 · input 162,713 · cached 162,432 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
02:17:48 TTFT of request 267: 967.3 ms: own prefill 966.836, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.463916
02:17:57 Done · request 267 · input 162,713 · cached 162,432 · deduplicated 64 · output 800 · tools 12·873d59e0 · TTFT 1.0s · 81.1 tok/s · 5.3 tok/cycle
02:17:58 Started · request 268 · input 163,416 · cached 162,688 · reuse ended: prompt parts from the cache at 162,688 · effort xhigh · thinking on
02:18:00 TTFT of request 268: 2071.65 ms: own prefill 2071.13, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.518916
02:18:00 Memory: growth paused; waiting=1; suspended=0
02:18:09 Memory: in-service claim of request 268 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:19:18 Done · request 268 · input 163,416 · cached 162,688 · output 4,644 · tools 12·873d59e0 · TTFT 2.1s · 59.0 tok/s · 3.6 tok/cycle
02:19:18 Started · request 269 · input 163,540 · cached 0 · reuse ended: KV matched 162,688 tokens past the last state · effort xhigh · thinking on
02:19:23 Memory: growth paused; waiting=0; suspended=0
02:19:27 Memory: host claim needs 362.7 MiB: met, took cache 414.0 (414.0 MiB now, 0.0 later)
02:19:32 Memory: growth available; resource wait cleared
02:20:14 Memory: growth paused; waiting=0; suspended=0
02:20:19 Memory: growth available; resource wait cleared
02:20:33 Memory: host claim needs 204.2 MiB: met, took cache 207.0 (240.9 MiB now, 0.0 later)
02:20:33 Memory: growth paused; waiting=0; suspended=0
02:20:38 Memory: growth available; resource wait cleared
02:21:47 Memory: growth paused; waiting=0; suspended=0
02:21:52 Memory: growth available; resource wait cleared
02:22:02 Memory: host claim needs 110.2 MiB: met, took cache 103.5 (137.4 MiB now, 0.0 later)
02:22:02 Memory: growth paused; waiting=0; suspended=0
02:22:07 Memory: growth available; resource wait cleared
02:23:02 Memory: growth paused; waiting=0; suspended=0
02:23:07 Memory: growth available; resource wait cleared
02:23:42 Memory: growth paused; waiting=0; suspended=0
02:23:47 Memory: growth available; resource wait cleared
02:23:52 Memory: in-service claim of request 269 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
02:23:57 Memory: host claim needs 33.9 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:23:57 Memory: growth paused; waiting=0; suspended=0
02:24:12 Memory: in-service claim of request 269 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
02:24:18 Memory: growth available; resource wait cleared
02:24:23 Memory: growth paused; waiting=0; suspended=0
02:24:33 Memory: in-service claim of request 269 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
02:24:53 Memory: in-service claim of request 269 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
02:25:14 Memory: in-service claim of request 269 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
02:25:34 Memory: in-service claim of request 269 needs 103.5 MiB, 64 pages: met past the host (0.0 MiB now, 0.0 later)
02:25:54 TTFT of request 269: 476604 ms: own prefill 395563, claim wait 0, decode 78661.4, other prefill 1990.95, unit wait 0, rest 388.439
02:25:59 Memory: in-service claim of request 269 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:25:59 Done · request 269 · input 163,540 · cached 0 · deduplicated 106,496 · output 304 · tools 12·873d59e0 · TTFT 476.6s · 68.8 tok/s · 4.3 tok/cycle
02:25:59 Started · request 270 · input 164,405 · cached 163,520 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:26:01 TTFT of request 270: 2424.7 ms: own prefill 2424.18, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.521667
02:26:22 Done · request 270 · input 164,405 · cached 163,520 · deduplicated 320 · output 1,861 · tools 12·873d59e0 · TTFT 2.4s · 88.1 tok/s · 6.0 tok/cycle
02:26:23 Started · request 271 · input 166,293 · cached 164,384 · reuse ended: KV matched 1,856 tokens past the last state · effort xhigh · thinking on
02:26:28 TTFT of request 271: 4929.52 ms: own prefill 4928.99, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.529668
02:26:32 Done · request 271 · input 166,293 · cached 164,384 · deduplicated 1,856 · output 347 · tools 12·873d59e0 · TTFT 4.9s · 78.5 tok/s · 5.3 tok/cycle
02:26:32 Started · request 272 · input 166,667 · cached 166,272 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
02:26:33 TTFT of request 272: 1285.6 ms: own prefill 1284.98, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.617583
02:26:41 Done · request 272 · input 166,667 · cached 166,272 · deduplicated 352 · output 584 · tools 12·873d59e0 · TTFT 1.3s · 74.6 tok/s · 4.9 tok/cycle
02:26:41 Started · request 273 · input 167,278 · cached 166,656 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
02:26:43 TTFT of request 273: 1824.87 ms: own prefill 1824.28, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.586833
02:26:46 Done · request 273 · input 167,278 · cached 166,656 · deduplicated 576 · output 250 · tools 12·873d59e0 · TTFT 1.8s · 93.2 tok/s · 7.1 tok/cycle
02:26:46 Started · request 274 · input 167,555 · cached 167,264 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:26:47 TTFT of request 274: 1027.28 ms: own prefill 1026.81, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.472917
02:26:52 Done · request 274 · input 167,555 · cached 167,264 · deduplicated 256 · output 317 · tools 12·873d59e0 · TTFT 1.0s · 69.1 tok/s · 4.7 tok/cycle
02:26:52 Started · request 275 · input 167,899 · cached 167,520 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:26:53 TTFT of request 275: 1208.27 ms: own prefill 1207.78, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.489874
02:26:56 Done · request 275 · input 167,899 · cached 167,520 · deduplicated 320 · output 265 · tools 12·873d59e0 · TTFT 1.2s · 88.5 tok/s · 6.6 tok/cycle
02:26:56 Started · request 276 · input 168,191 · cached 167,872 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:26:57 TTFT of request 276: 1061.69 ms: own prefill 1061.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.48775
02:26:59 Done · request 276 · input 168,191 · cached 167,872 · deduplicated 288 · output 151 · tools 12·873d59e0 · TTFT 1.1s · 72.6 tok/s · 4.7 tok/cycle
02:26:59 Started · request 277 · input 168,369 · cached 168,160 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:27:00 TTFT of request 277: 803.222 ms: own prefill 802.744, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.478166
02:27:03 Done · request 277 · input 168,369 · cached 168,160 · deduplicated 160 · output 167 · tools 12·873d59e0 · TTFT 0.8s · 56.7 tok/s · 3.5 tok/cycle
02:27:03 Started · request 278 · input 168,600 · cached 168,352 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:27:04 TTFT of request 278: 883.266 ms: own prefill 880.615, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.65142
02:27:07 Done · request 278 · input 168,600 · cached 168,352 · deduplicated 160 · output 283 · tools 12·873d59e0 · TTFT 0.9s · 87.1 tok/s · 6.8 tok/cycle
02:27:07 Started · request 279 · input 168,910 · cached 168,576 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:27:09 TTFT of request 279: 1131.65 ms: own prefill 1131.17, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.483625
02:27:11 Done · request 279 · input 168,910 · cached 168,576 · deduplicated 288 · output 159 · tools 12·873d59e0 · TTFT 1.1s · 71.6 tok/s · 4.5 tok/cycle
02:27:11 Started · request 280 · input 169,096 · cached 168,896 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:27:12 TTFT of request 280: 811.934 ms: own prefill 809.412, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.52175
02:27:17 Done · request 280 · input 169,096 · cached 168,896 · deduplicated 160 · output 277 · tools 12·873d59e0 · TTFT 0.8s · 53.5 tok/s · 3.4 tok/cycle
02:27:17 Started · request 281 · input 169,529 · cached 169,088 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:27:18 TTFT of request 281: 1380.57 ms: own prefill 1380.08, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.490458
02:27:35 Done · request 281 · input 169,529 · cached 169,088 · deduplicated 256 · output 1,095 · tools 12·873d59e0 · TTFT 1.4s · 65.3 tok/s · 4.1 tok/cycle
02:27:35 Started · request 282 · input 170,650 · cached 169,504 · reuse ended: KV matched 1,088 tokens past the last state · effort xhigh · thinking on
02:27:38 TTFT of request 282: 3072.88 ms: own prefill 3072.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.504833
02:27:43 Done · request 282 · input 170,650 · cached 169,504 · deduplicated 1,088 · output 245 · tools 12·873d59e0 · TTFT 3.1s · 56.5 tok/s · 3.6 tok/cycle
02:27:43 Started · request 283 · input 170,922 · cached 170,624 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:27:44 TTFT of request 283: 1026.36 ms: own prefill 1025.88, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.485209
02:27:49 Done · request 283 · input 170,922 · cached 170,624 · deduplicated 256 · output 260 · tools 12·873d59e0 · TTFT 1.0s · 50.8 tok/s · 3.1 tok/cycle
02:27:49 Started · request 284 · input 171,575 · cached 170,912 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:27:51 TTFT of request 284: 1988.21 ms: own prefill 1987.59, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.626291
02:27:55 Done · request 284 · input 171,575 · cached 170,912 · deduplicated 256 · output 332 · tools 12·873d59e0 · TTFT 2.0s · 87.0 tok/s · 6.0 tok/cycle
02:27:55 Started · request 285 · input 171,934 · cached 171,552 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
02:27:56 TTFT of request 285: 1224.59 ms: own prefill 1224.11, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.479417
02:27:58 Memory: in-service claim of request 285 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:28:07 Done · request 285 · input 171,934 · cached 171,552 · deduplicated 96 · output 739 · tools 12·873d59e0 · TTFT 1.2s · 71.2 tok/s · 4.5 tok/cycle
02:28:07 Started · request 286 · input 172,700 · cached 171,904 · reuse ended: KV matched 768 tokens past the last state · effort xhigh · thinking on
02:28:09 TTFT of request 286: 2206.64 ms: own prefill 2206.13, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.514667
02:28:13 Done · request 286 · input 172,700 · cached 171,904 · deduplicated 768 · output 379 · tools 12·873d59e0 · TTFT 2.2s · 91.4 tok/s · 6.6 tok/cycle
02:28:13 Started · request 287 · input 173,106 · cached 172,672 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
02:28:15 TTFT of request 287: 1378.6 ms: own prefill 1378.09, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.512083
02:28:19 Done · request 287 · input 173,106 · cached 172,672 · deduplicated 384 · output 305 · tools 12·873d59e0 · TTFT 1.4s · 62.2 tok/s · 4.1 tok/cycle
02:28:20 Started · request 288 · input 173,438 · cached 173,088 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:28:21 TTFT of request 288: 1176.96 ms: own prefill 1176.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.533416
02:28:26 Done · request 288 · input 173,438 · cached 173,088 · deduplicated 320 · output 406 · tools 12·873d59e0 · TTFT 1.2s · 72.7 tok/s · 4.6 tok/cycle
02:28:27 Started · request 289 · input 174,405 · cached 173,408 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
02:28:29 TTFT of request 289: 2771.25 ms: own prefill 2770.72, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.523042
02:28:33 Done · request 289 · input 174,405 · cached 173,408 · deduplicated 416 · output 341 · tools 12·873d59e0 · TTFT 2.8s · 101.3 tok/s · 7.7 tok/cycle
02:28:33 Started · request 290 · input 174,772 · cached 174,400 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:28:34 TTFT of request 290: 1221.96 ms: own prefill 1221.46, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.499042
02:28:47 Done · request 290 · input 174,772 · cached 174,400 · deduplicated 320 · output 779 · tools 12·873d59e0 · TTFT 1.2s · 58.4 tok/s · 3.6 tok/cycle
02:28:47 Started · request 291 · input 175,574 · cached 174,752 · reuse ended: KV matched 768 tokens past the last state · effort xhigh · thinking on
02:28:50 TTFT of request 291: 2298.64 ms: own prefill 2298.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.541833
02:28:52 Done · request 291 · input 175,574 · cached 174,752 · deduplicated 768 · output 136 · tools 12·873d59e0 · TTFT 2.3s · 55.9 tok/s · 3.5 tok/cycle
02:28:52 Started · request 292 · input 175,802 · cached 175,552 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:28:53 TTFT of request 292: 891.193 ms: own prefill 890.689, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.503291
02:28:55 Done · request 292 · input 175,802 · cached 175,552 · deduplicated 128 · output 83 · tools 12·873d59e0 · TTFT 0.9s · 65.0 tok/s · 4.3 tok/cycle
02:28:55 Started · request 293 · input 176,491 · cached 175,776 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:28:57 TTFT of request 293: 2072.97 ms: own prefill 2072.44, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.526458
02:29:07 Done · request 293 · input 176,491 · cached 175,776 · deduplicated 96 · output 937 · tools 12·873d59e0 · TTFT 2.1s · 88.5 tok/s · 5.8 tok/cycle
02:29:07 Started · request 294 · input 177,452 · cached 176,480 · reuse ended: KV matched 928 tokens past the last state · effort xhigh · thinking on
02:29:10 TTFT of request 294: 2646.06 ms: own prefill 2645.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.506
02:29:11 Done · request 294 · input 177,452 · cached 176,480 · deduplicated 928 · output 81 · tools 12·873d59e0 · TTFT 2.6s · 72.2 tok/s · 5.6 tok/cycle
02:29:12 Started · request 295 · input 177,777 · cached 177,440 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
02:29:13 TTFT of request 295: 1159.05 ms: own prefill 1158.53, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.517249
02:29:24 Done · request 295 · input 177,777 · cached 177,440 · deduplicated 64 · output 700 · tools 12·873d59e0 · TTFT 1.2s · 67.5 tok/s · 4.5 tok/cycle
02:29:24 Started · request 296 · input 178,505 · cached 177,760 · reuse ended: KV matched 704 tokens past the last state · effort xhigh · thinking on
02:29:26 TTFT of request 296: 2111.07 ms: own prefill 2110.53, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.542292
02:29:31 Done · request 296 · input 178,505 · cached 177,760 · deduplicated 704 · output 335 · tools 12·873d59e0 · TTFT 2.1s · 64.8 tok/s · 4.1 tok/cycle
02:29:31 Started · request 297 · input 178,868 · cached 178,496 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:29:32 TTFT of request 297: 1184.7 ms: own prefill 1184.17, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.523542
02:29:37 Done · request 297 · input 178,868 · cached 178,496 · deduplicated 320 · output 313 · tools 12·873d59e0 · TTFT 1.2s · 71.5 tok/s · 4.9 tok/cycle
02:29:37 Started · request 298 · input 179,208 · cached 178,848 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:29:38 TTFT of request 298: 1180.71 ms: own prefill 1180.2, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.510583
02:29:44 Done · request 298 · input 179,208 · cached 178,848 · deduplicated 320 · output 650 · tools 12·873d59e0 · TTFT 1.2s · 109.1 tok/s · 8.7 tok/cycle
02:29:44 Started · request 299 · input 179,885 · cached 179,200 · reuse ended: KV matched 640 tokens past the last state · effort xhigh · thinking on
02:29:46 TTFT of request 299: 1990.82 ms: own prefill 1990.29, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.534875
02:29:48 Done · request 299 · input 179,885 · cached 179,200 · deduplicated 320 · output 167 · tools 12·873d59e0 · TTFT 2.0s · 92.5 tok/s · 6.9 tok/cycle
02:29:48 Started · request 300 · input 180,079 · cached 179,872 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:29:49 TTFT of request 300: 810.11 ms: own prefill 809.597, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.513043
02:29:51 Memory: in-service claim of request 300 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:29:54 Done · request 300 · input 180,079 · cached 179,872 · deduplicated 128 · output 455 · tools 12·873d59e0 · TTFT 0.8s · 94.9 tok/s · 7.0 tok/cycle
02:29:54 Started · request 301 · input 180,561 · cached 180,064 · reuse ended: KV matched 448 tokens past the last state · effort xhigh · thinking on
02:29:55 TTFT of request 301: 1491.44 ms: own prefill 1490.92, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.527042
02:29:56 Done · request 301 · input 180,561 · cached 180,064 · deduplicated 448 · output 67 · tools 12·873d59e0 · TTFT 1.5s · 61.4 tok/s · 4.4 tok/cycle
02:29:57 Started · request 302 · input 180,644 · cached 180,544 · reuse ended: KV matched 64 tokens past the last state · effort xhigh · thinking on
02:29:57 TTFT of request 302: 522.788 ms: own prefill 522.257, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.531208
02:30:00 Done · request 302 · input 180,644 · cached 180,544 · deduplicated 64 · output 233 · tools 12·873d59e0 · TTFT 0.5s · 71.6 tok/s · 5.0 tok/cycle
02:30:00 Started · request 303 · input 180,901 · cached 180,608 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:30:01 TTFT of request 303: 1019.03 ms: own prefill 1018.53, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.496
02:30:06 Done · request 303 · input 180,901 · cached 180,608 · deduplicated 256 · output 227 · tools 12·873d59e0 · TTFT 1.0s · 51.6 tok/s · 3.3 tok/cycle
02:30:06 Started · request 304 · input 181,152 · cached 180,896 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
02:30:07 TTFT of request 304: 902.288 ms: own prefill 901.635, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.653167
02:30:10 Done · request 304 · input 181,152 · cached 180,896 · deduplicated 224 · output 177 · tools 12·873d59e0 · TTFT 0.9s · 56.4 tok/s · 3.7 tok/cycle
02:30:10 Started · request 305 · input 181,567 · cached 181,120 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
02:30:11 TTFT of request 305: 1396.6 ms: own prefill 1396.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.500541
02:30:14 Done · request 305 · input 181,567 · cached 181,120 · deduplicated 192 · output 145 · tools 12·873d59e0 · TTFT 1.4s · 66.7 tok/s · 4.4 tok/cycle
02:30:14 Started · request 306 · input 181,884 · cached 181,536 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:30:16 TTFT of request 306: 1168.05 ms: own prefill 1167.52, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.533292
02:30:21 Done · request 306 · input 181,884 · cached 181,536 · deduplicated 160 · output 319 · tools 12·873d59e0 · TTFT 1.2s · 61.3 tok/s · 4.0 tok/cycle
02:30:21 Started · request 307 · input 182,231 · cached 181,856 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:30:22 TTFT of request 307: 1223.62 ms: own prefill 1223.11, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.5155
02:30:23 Done · request 307 · input 182,231 · cached 181,856 · deduplicated 320 · output 94 · tools 12·873d59e0 · TTFT 1.2s · 72.8 tok/s · 5.2 tok/cycle
02:30:24 Started · request 308 · input 182,528 · cached 182,208 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:30:25 TTFT of request 308: 1073.92 ms: own prefill 1073.38, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.538333
02:30:32 Done · request 308 · input 182,528 · cached 182,208 · deduplicated 96 · output 460 · tools 12·873d59e0 · TTFT 1.1s · 64.1 tok/s · 4.1 tok/cycle
02:30:32 Started · request 309 · input 183,016 · cached 182,496 · reuse ended: KV matched 480 tokens past the last state · effort xhigh · thinking on
02:30:33 TTFT of request 309: 1603.29 ms: own prefill 1602.77, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.522791
02:30:35 Done · request 309 · input 183,016 · cached 182,496 · deduplicated 480 · output 101 · tools 12·873d59e0 · TTFT 1.6s · 74.3 tok/s · 5.2 tok/cycle
02:30:36 Started · request 310 · input 183,253 · cached 183,008 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:30:37 TTFT of request 310: 899.029 ms: own prefill 898.429, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.600292
02:30:40 Done · request 310 · input 183,253 · cached 183,008 · deduplicated 96 · output 145 · tools 12·873d59e0 · TTFT 0.9s · 58.7 tok/s · 3.5 tok/cycle
02:30:40 Started · request 311 · input 183,596 · cached 183,232 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:30:41 TTFT of request 311: 1201.86 ms: own prefill 1201.35, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.504458
02:30:42 Done · request 311 · input 183,596 · cached 183,232 · deduplicated 160 · output 104 · tools 12·873d59e0 · TTFT 1.2s · 75.4 tok/s · 5.4 tok/cycle
02:30:42 Started · request 312 · input 183,724 · cached 183,584 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:30:43 TTFT of request 312: 663.418 ms: own prefill 660.468, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 2.9505
02:30:45 Done · request 312 · input 183,724 · cached 183,584 · deduplicated 96 · output 112 · tools 12·873d59e0 · TTFT 0.7s · 60.8 tok/s · 4.2 tok/cycle
02:30:47 Started · request 313 · input 183,988 · cached 183,712 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:30:48 TTFT of request 313: 1014.6 ms: own prefill 1014.07, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.532916
02:30:54 Done · request 313 · input 183,988 · cached 183,712 · deduplicated 96 · output 496 · tools 12·873d59e0 · TTFT 1.0s · 73.2 tok/s · 4.9 tok/cycle
02:30:55 Started · request 314 · input 184,512 · cached 183,968 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
02:30:56 TTFT of request 314: 1636.96 ms: own prefill 1636.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.532625
02:31:01 Done · request 314 · input 184,512 · cached 183,968 · deduplicated 512 · output 270 · tools 12·873d59e0 · TTFT 1.6s · 53.4 tok/s · 3.2 tok/cycle
02:31:04 Started · request 315 · input 184,906 · cached 184,480 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:31:06 TTFT of request 315: 1353.59 ms: own prefill 1353.08, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.511543
02:31:13 Done · request 315 · input 184,906 · cached 184,480 · deduplicated 288 · output 426 · tools 12·873d59e0 · TTFT 1.4s · 55.9 tok/s · 3.4 tok/cycle
02:31:13 Started · request 316 · input 185,463 · cached 184,896 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
02:31:15 TTFT of request 316: 1681.4 ms: own prefill 1680.86, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.541916
02:31:17 Done · request 316 · input 185,463 · cached 184,896 · deduplicated 416 · output 124 · tools 12·873d59e0 · TTFT 1.7s · 83.4 tok/s · 6.2 tok/cycle
02:31:17 Started · request 317 · input 185,614 · cached 185,440 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:31:18 TTFT of request 317: 762.723 ms: own prefill 762.21, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.513083
02:31:19 Done · request 317 · input 185,614 · cached 185,440 · deduplicated 128 · output 122 · tools 12·873d59e0 · TTFT 0.8s · 70.3 tok/s · 4.8 tok/cycle
02:31:19 Started · request 318 · input 185,763 · cached 185,600 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:31:20 TTFT of request 318: 735.565 ms: own prefill 735.061, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.504584
02:31:22 Done · request 318 · input 185,763 · cached 185,600 · deduplicated 128 · output 127 · tools 12·873d59e0 · TTFT 0.7s · 72.2 tok/s · 5.5 tok/cycle
02:31:22 Started · request 319 · input 185,917 · cached 185,728 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:31:23 TTFT of request 319: 772.471 ms: own prefill 771.951, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.519833
02:31:25 Done · request 319 · input 185,917 · cached 185,728 · deduplicated 160 · output 247 · tools 12·873d59e0 · TTFT 0.8s · 92.8 tok/s · 6.6 tok/cycle
02:31:26 Started · request 320 · input 186,199 · cached 185,888 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:31:27 TTFT of request 320: 1041.66 ms: own prefill 1041.12, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.545084
02:31:28 Done · request 320 · input 186,199 · cached 185,888 · deduplicated 256 · output 108 · tools 12·873d59e0 · TTFT 1.0s · 74.1 tok/s · 4.9 tok/cycle
02:31:28 Started · request 321 · input 186,325 · cached 186,176 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:31:29 TTFT of request 321: 676.776 ms: own prefill 676.27, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.505333
02:32:10 Memory: in-service claim of request 321 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:32:20 Done · request 321 · input 186,325 · cached 186,176 · deduplicated 128 · output 2,881 · tools 12·873d59e0 · TTFT 0.7s · 55.9 tok/s · 3.3 tok/cycle
02:32:21 Started · request 322 · input 189,232 · cached 186,304 · reuse ended: KV matched 2,880 tokens past the last state · effort xhigh · thinking on
02:32:28 TTFT of request 322: 7535.14 ms: own prefill 7534.5, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.638292
02:32:38 Done · request 322 · input 189,232 · cached 186,304 · deduplicated 2,880 · output 1,053 · tools 12·873d59e0 · TTFT 7.5s · 103.1 tok/s 
· 8.0 tok/cycle
02:32:38 Started · request 323 · input 190,492 · cached 189,216 · reuse ended: KV matched 1,056 tokens past the last state · effort xhigh · thinking on
02:32:42 TTFT of request 323: 3385.94 ms: own prefill 3385.39, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.546293
02:32:46 Done · request 323 · input 190,492 · cached 189,216 · deduplicated 1,056 · output 320 · tools 12·873d59e0 · TTFT 3.4s · 74.9 tok/s · 5.0 tok/cycle
02:32:46 Started · request 324 · input 190,838 · cached 190,464 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:32:47 TTFT of request 324: 1201.96 ms: own prefill 1201.4, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.554417
02:32:58 Done · request 324 · input 190,838 · cached 190,464 · deduplicated 320 · output 606 · tools 12·873d59e0 · TTFT 1.2s · 56.1 tok/s · 3.5 tok/cycle
02:32:58 Started · request 325 · input 191,470 · cached 190,816 · reuse ended: KV matched 608 tokens past the last state · effort xhigh · thinking on
02:33:00 TTFT of request 325: 1951.72 ms: own prefill 1951.17, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.553583
02:33:23 Done · request 325 · input 191,470 · cached 190,816 · deduplicated 608 · output 1,519 · tools 12·873d59e0 · TTFT 2.0s · 67.8 tok/s · 4.4 tok/cycle
02:33:23 Started · request 326 · input 193,016 · cached 191,456 · reuse ended: KV matched 1,024 tokens past the last state · effort xhigh · thinking on
02:33:27 TTFT of request 326: 4119.93 ms: own prefill 4119.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.5595
02:33:32 Done · request 326 · input 193,016 · cached 191,456 · deduplicated 1,024 · output 392 · tools 12·873d59e0 · TTFT 4.1s · 83.4 tok/s · 5.9 tok/cycle
02:33:32 Started · request 327 · input 193,459 · cached 192,992 · reuse ended: KV matched 384 tokens past the last state · effort xhigh · thinking on
02:33:33 TTFT of request 327: 1436.27 ms: own prefill 1435.73, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.541126
02:33:34 Done · request 327 · input 193,459 · cached 192,992 · deduplicated 384 · output 85 · tools 12·873d59e0 · TTFT 1.4s · 69.7 tok/s · 4.4 tok/cycle
02:33:34 Started · request 328 · input 194,174 · cached 193,440 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:33:37 TTFT of request 328: 2134.23 ms: own prefill 2133.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.531583
02:33:39 Done · request 328 · input 194,174 · cached 193,440 · deduplicated 96 · output 299 · tools 12·873d59e0 · TTFT 2.1s · 126.7 tok/s · 11.0 tok/cycle
02:33:39 Started · request 329 · input 194,500 · cached 194,144 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:33:40 TTFT of request 329: 1201.03 ms: own prefill 1200.48, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.544542
02:33:42 Done · request 329 · input 194,500 · cached 194,144 · deduplicated 320 · output 127 · tools 12·873d59e0 · TTFT 1.2s · 73.7 tok/s · 5.4 tok/cycle
02:33:42 Started · request 330 · input 194,654 · cached 194,464 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:33:43 TTFT of request 330: 764.272 ms: own prefill 763.741, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.531083
02:33:45 Done · request 330 · input 194,654 · cached 194,464 · deduplicated 160 · output 139 · tools 12·873d59e0 · TTFT 0.8s · 72.0 tok/s · 5.3 tok/cycle
02:33:45 Started · request 331 · input 194,820 · cached 194,624 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:33:46 TTFT of request 331: 797.171 ms: own prefill 796.625, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.545999
02:33:56 Done · request 331 · input 194,820 · cached 194,624 · deduplicated 160 · output 917 · tools 12·873d59e0 · TTFT 0.8s · 91.7 tok/s · 6.7 tok/cycle
02:33:56 Started · request 332 · input 195,764 · cached 194,784 · reuse ended: KV matched 928 tokens past the last state · effort xhigh · thinking on
02:33:59 TTFT of request 332: 2692.7 ms: own prefill 2692.17, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.537292
02:34:00 Done · request 332 · input 195,764 · cached 194,784 · deduplicated 832 · output 149 · tools 12·873d59e0 · TTFT 2.7s · 89.7 tok/s · 6.7 tok/cycle
02:34:00 Started · request 333 · input 195,940 · cached 195,744 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:34:01 TTFT of request 333: 819.921 ms: own prefill 819.385, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.536041
02:34:06 Done · request 333 · input 195,940 · cached 195,744 · deduplicated 160 · output 245 · tools 12·873d59e0 · TTFT 0.8s · 57.7 tok/s · 3.7 tok/cycle
02:34:09 Started · request 334 · input 196,323 · cached 195,904 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:34:10 TTFT of request 334: 1368.44 ms: own prefill 1367.86, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.574124
02:34:12 Done · request 334 · input 196,323 · cached 195,904 · deduplicated 256 · output 128 · tools 12·873d59e0 · TTFT 1.4s · 59.7 tok/s · 3.8 tok/cycle
02:34:12 Started · request 335 · input 197,314 · cached 196,288 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:34:12 Memory: in-service claim of request 335 needs 103.5 MiB, 26 pages: met past the host (0.0 MiB now, 0.0 later)
02:34:15 TTFT of request 335: 2872.62 ms: own prefill 2872.05, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.577291
02:34:39 Done · request 335 · input 197,314 · cached 196,288 · deduplicated 160 · output 1,230 · tools 12·873d59e0 · TTFT 2.9s · 50.9 tok/s · 3.0 tok/cycle
02:34:40 Started · request 336 · input 199,794 · cached 197,280 · reuse ended: KV matched 1,248 tokens past the last state · effort xhigh · thinking on
02:34:46 TTFT of request 336: 6535.12 ms: own prefill 6534.13, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.986708
02:34:59 Done · request 336 · input 199,794 · cached 197,280 · deduplicated 1,248 · output 664 · tools 12·873d59e0 · TTFT 6.5s · 51.3 tok/s · 3.1 tok/cycle
02:34:59 Started · request 337 · input 200,503 · cached 199,776 · reuse ended: KV matched 672 tokens past the last state · effort xhigh · thinking on
02:35:01 TTFT of request 337: 2031.99 ms: own prefill 2031.43, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.5585
02:35:27 Done · request 337 · input 200,503 · cached 199,776 · deduplicated 672 · output 1,992 · tools 12·873d59e0 · TTFT 2.0s · 77.9 tok/s · 5.2 tok/cycle
02:35:27 Started · request 338 · input 202,520 · cached 200,480 · reuse ended: KV matched 1,984 tokens past the last state · effort xhigh · thinking on
02:35:32 TTFT of request 338: 5145.13 ms: own prefill 5144.56, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.564666
02:35:52 Done · request 338 · input 202,520 · cached 200,480 · deduplicated 1,984 · output 887 · tools 12·873d59e0 · TTFT 5.1s · 45.4 tok/s · 2.7 tok/cycle
02:35:52 Started · request 339 · input 203,904 · cached 202,496 · reuse ended: KV matched 896 tokens past the last state · effort xhigh · thinking on
02:35:55 TTFT of request 339: 3738.56 ms: own prefill 3737.91, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.6495
02:36:13 Memory: in-service claim of request 339 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:36:24 Done · request 339 · input 203,904 · cached 202,496 · deduplicated 896 · output 1,666 · tools 12·873d59e0 · TTFT 3.7s · 59.2 tok/s · 3.7 tok/cycle
02:36:24 Started · request 340 · input 205,595 · cached 203,872 · reuse ended: KV matched 1,696 tokens past the last state · effort xhigh · thinking on
02:36:28 TTFT of request 340: 4505.84 ms: own prefill 4505.28, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.560708
02:36:38 Done · request 340 · input 205,595 · cached 203,872 · deduplicated 1,696 · output 823 · tools 12·873d59e0 · TTFT 4.5s · 82.0 tok/s · 5.5 tok/cycle
02:36:38 Started · request 341 · input 206,443 · cached 205,568 · reuse ended: KV matched 832 tokens past the last state · effort xhigh · thinking on
02:36:41 TTFT of request 341: 2433.33 ms: own prefill 2432.73, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.600625
02:38:03 Done · request 341 · input 206,443 · cached 205,568 · deduplicated 832 · output 5,180 · tools 12·873d59e0 · TTFT 2.4s · 62.7 tok/s · 3.9 tok/cycle
02:38:04 Started · request 342 · input 211,649 · cached 206,432 · reuse ended: KV matched 5,184 tokens past the last state · effort xhigh · thinking on
02:38:17 TTFT of request 342: 13526.6 ms: own prefill 13522, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 4.62588
02:38:25 Done · request 342 · input 211,649 · cached 206,432 · deduplicated 4,512 · output 499 · tools 12·873d59e0 · TTFT 13.5s · 66.1 tok/s · 4.4 tok/cycle
02:38:25 Started · request 343 · input 212,175 · cached 211,616 · reuse ended: KV matched 512 tokens past the last state · effort xhigh · thinking on
02:38:26 TTFT of request 343: 1725.66 ms: own prefill 1725.07, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.596625
02:38:31 Done · request 343 · input 212,175 · cached 211,616 · deduplicated 512 · output 325 · tools 12·873d59e0 · TTFT 1.7s · 79.6 tok/s · 5.4 tok/cycle
02:38:31 Started · request 344 · input 212,527 · cached 212,160 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:38:32 TTFT of request 344: 1207.91 ms: own prefill 1207.29, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.617792
02:38:35 Done · request 344 · input 212,527 · cached 212,160 · deduplicated 320 · output 259 · tools 12·873d59e0 · TTFT 1.2s · 91.6 tok/s · 7.1 tok/cycle
02:38:35 Started · request 345 · input 212,813 · cached 212,512 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:38:36 TTFT of request 345: 1066.6 ms: own prefill 1066, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.604875
02:38:39 Memory: in-service claim of request 345 needs 103.5 MiB, 1 pages: met past the host (0.0 MiB now, 0.0 later)
02:39:07 Done · request 345 · input 212,813 · cached 212,512 · deduplicated 160 · output 1,667 · tools 12·873d59e0 · TTFT 1.1s · 53.6 tok/s · 3.2 tok/cycle
02:39:07 Started · request 346 · input 214,507 · cached 212,800 · reuse ended: KV matched 1,664 tokens past the last state · effort xhigh · thinking on
02:39:12 TTFT of request 346: 4490.68 ms: own prefill 4490.1, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.585834
02:39:14 Done · request 346 · input 214,507 · cached 212,800 · deduplicated 1,664 · output 192 · tools 12·873d59e0 · TTFT 4.5s · 70.4 tok/s · 4.8 tok/cycle
02:39:15 Started · request 347 · input 214,726 · cached 214,496 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
02:39:15 TTFT of request 347: 863.53 ms: own prefill 862.955, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.575208
02:39:36 Done · request 347 · input 214,726 · cached 214,496 · deduplicated 192 · output 1,186 · tools 12·873d59e0 · TTFT 0.9s · 58.0 tok/s · 3.6 tok/cycle
02:39:36 Started · request 348 · input 215,939 · cached 214,720 · reuse ended: KV matched 1,184 tokens past the last state · effort xhigh · thinking on
02:39:39 TTFT of request 348: 3293.94 ms: own prefill 3293.33, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.605834
02:39:59 Done · request 348 · input 215,939 · cached 214,720 · deduplicated 1,184 · output 1,306 · tools 12·873d59e0 · TTFT 3.3s · 66.8 tok/s ·
 4.3 tok/cycle
02:39:59 Started · request 349 · input 217,272 · cached 215,904 · reuse ended: KV matched 1,312 tokens past the last state · effort xhigh · thinking on
02:40:03 TTFT of request 349: 3640.64 ms: own prefill 3640.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.602209
02:40:04 Done · request 349 · input 217,272 · cached 215,904 · deduplicated 1,312 · output 142 · tools 12·873d59e0 · TTFT 3.6s · 79.7 tok/s · 5.6 tok/cycle
02:40:05 Started · request 350 · input 217,442 · cached 217,248 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:40:05 TTFT of request 350: 804.9 ms: own prefill 804.323, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.577042
02:40:07 Done · request 350 · input 217,442 · cached 217,248 · deduplicated 160 · output 182 · tools 12·873d59e0 · TTFT 0.8s · 94.3 tok/s · 7.2 tok/cycle
02:40:07 Started · request 351 · input 217,652 · cached 217,408 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
02:40:08 TTFT of request 351: 898.282 ms: own prefill 897.674, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.607792
02:40:10 Done · request 351 · input 217,652 · cached 217,408 · deduplicated 192 · output 99 · tools 12·873d59e0 · TTFT 0.9s · 68.3 tok/s · 4.8 tok/cycle
02:40:12 Started · request 352 · input 218,308 · cached 217,632 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:40:14 TTFT of request 352: 2028.95 ms: own prefill 2028.21, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.738417
02:40:16 Done · request 352 · input 218,308 · cached 217,632 · deduplicated 96 · output 161 · tools 12·873d59e0 · TTFT 2.0s · 88.1 tok/s · 6.7 tok/cycle
02:40:16 Started · request 353 · input 218,496 · cached 218,272 · reuse ended: KV matched 192 tokens past the last state · effort xhigh · thinking on
02:40:17 TTFT of request 353: 841.431 ms: own prefill 840.806, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.624626
02:40:20 Done · request 353 · input 218,496 · cached 218,272 · deduplicated 192 · output 252 · tools 12·873d59e0 · TTFT 0.8s · 64.5 tok/s · 4.2 tok/cycle
02:40:21 Started · request 354 · input 218,775 · cached 218,464 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:40:22 TTFT of request 354: 1057 ms: own prefill 1056.38, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.614875
02:40:24 Done · request 354 · input 218,775 · cached 218,464 · deduplicated 256 · output 155 · tools 12·873d59e0 · TTFT 1.1s · 80.6 tok/s · 5.5 tok/cycle
02:40:24 Started · request 355 · input 219,069 · cached 218,752 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:40:25 TTFT of request 355: 1074.72 ms: own prefill 1074.12, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.59625
02:40:27 Done · request 355 · input 219,069 · cached 218,752 · deduplicated 160 · output 226 · tools 12·873d59e0 · TTFT 1.1s · 103.5 tok/s · 7.8 tok/cycle
02:40:27 Started · request 356 · input 219,322 · cached 219,040 · reuse ended: KV matched 224 tokens past the last state · effort xhigh · thinking on
02:40:28 TTFT of request 356: 1005.71 ms: own prefill 1005.12, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.589167
02:40:29 Done · request 356 · input 219,322 · cached 219,040 · deduplicated 224 · output 107 · tools 12·873d59e0 · TTFT 1.0s · 73.8 tok/s · 5.3 tok/cycle
02:40:35 Started · request 357 · input 220,134 · cached 219,296 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:40:38 TTFT of request 357: 2429.24 ms: own prefill 2428.64, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.606125
02:40:42 Done · request 357 · input 220,134 · cached 219,296 · deduplicated 128 · output 260 · tools 12·873d59e0 · TTFT 2.4s · 54.5 tok/s · 3.4 tok/cycle
02:40:42 Started · request 358 · input 221,246 · cached 220,128 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:40:42 Memory: in-service claim of request 358 needs 103.5 MiB, 9 pages: met past the host (0.0 MiB now, 0.0 later)
02:40:46 TTFT of request 358: 3146.91 ms: own prefill 3146.31, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.595708
02:40:56 Done · request 358 · input 221,246 · cached 220,128 · deduplicated 256 · output 655 · tools 12·873d59e0 · TTFT 3.1s · 65.9 tok/s · 4.2 tok/cycle
02:40:56 Started · request 359 · input 221,927 · cached 221,216 · reuse ended: KV matched 672 tokens past the last state · effort xhigh · thinking on
02:40:58 TTFT of request 359: 2090.62 ms: own prefill 2090.01, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.605959
02:41:02 Done · request 359 · input 221,927 · cached 221,216 · deduplicated 672 · output 289 · tools 12·873d59e0 · TTFT 2.1s · 67.0 tok/s · 4.5 tok/cycle
02:41:02 Started · request 360 · input 222,243 · cached 221,920 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:41:03 TTFT of request 360: 1117.16 ms: own prefill 1116.57, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.586707
02:41:06 Done · request 360 · input 222,243 · cached 221,920 · deduplicated 288 · output 260 · tools 12·873d59e0 · TTFT 1.1s · 92.7 tok/s · 6.6 tok/cycle
02:41:06 Started · request 361 · input 222,530 · cached 222,208 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:41:07 TTFT of request 361: 1119.94 ms: own prefill 1119.37, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.569875
02:41:11 Done · request 361 · input 222,530 · cached 222,208 · deduplicated 288 · output 357 · tools 12·873d59e0 · TTFT 1.1s · 92.6 tok/s · 7.2 tok/cycle
02:41:11 Started · request 362 · input 46,199 · cached 0 · reuse ended: KV matched 7,776 tokens past the last state · effort xhigh · thinking on
02:41:21 Memory: host claim needs 900.9 MiB: met, took cache 931.5 (931.5 MiB now, 0.0 later)
02:41:25 Memory: growth available; resource wait cleared
02:41:39 Memory: host claim needs 2.5 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:41:39 Memory: growth paused; waiting=0; suspended=0
02:41:44 Memory: host claim needs 21.4 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
02:41:48 Memory: host claim needs 264.5 MiB: met, took cache 310.5 (310.5 MiB now, 0.0 later)
02:41:53 Memory: growth available; resource wait cleared
02:42:17 Memory: host claim needs 159.4 MiB: met, took cache 207.0 (240.9 MiB now, 0.0 later)
02:42:17 Memory: growth paused; waiting=0; suspended=0
02:42:22 Memory: growth available; resource wait cleared
02:42:59 TTFT of request 362: 107795 ms: own prefill 107090, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 704.983
02:42:59 Memory: host claim needs 154.8 MiB: met, took cache 207.0 (240.9 MiB now, 0.0 later)
02:42:59 Memory: growth paused; waiting=0; suspended=0
02:43:00 Memory: host claim needs 33.4 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
02:43:01 Memory: growth available; resource wait cleared
02:43:12 Done · request 362 · input 46,199 · cached 0 · deduplicated 7,776 · output 577 · tools 12·873d59e0 · TTFT 107.8s · 43.9 tok/s · 2.5 tok/cycle
02:43:12 Started · request 363 · input 46,822 · cached 46,176 · reuse ended: KV matched 160 tokens past the last state · effort xhigh · thinking on
02:43:14 TTFT of request 363: 1788.4 ms: own prefill 1787.98, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.420251
02:43:18 Done · request 363 · input 46,822 · cached 46,176 · deduplicated 160 · output 284 · tools 12·873d59e0 · TTFT 1.8s · 80.2 tok/s · 5.0 tok/cycle
02:43:18 Started · request 364 · input 47,129 · cached 46,816 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:43:19 TTFT of request 364: 1008 ms: own prefill 1007.07, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.926292
02:43:20 Done · request 364 · input 47,129 · cached 46,816 · deduplicated 288 · output 88 · tools 12·873d59e0 · TTFT 1.0s · 62.7 tok/s · 3.6 tok/cycle
02:43:20 Started · request 365 · input 47,458 · cached 47,104 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:43:21 TTFT of request 365: 1141.51 ms: own prefill 1140.7, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.812916
02:43:21 Memory: host claim needs 56.5 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
02:43:21 Memory: growth paused; waiting=0; suspended=0
02:43:22 Memory: growth available; resource wait cleared
02:43:23 Memory: host claim needs 132.7 MiB: met, took cache 207.0 (207.0 MiB now, 0.0 later)
02:43:23 Memory: growth paused; waiting=0; suspended=0
02:43:24 Memory: growth available; resource wait cleared
02:43:29 Done · request 365 · input 47,458 · cached 47,104 · deduplicated 96 · output 540 · tools 12·873d59e0 · TTFT 1.1s · 72.7 tok/s · 4.6 tok/cycle
02:43:29 Started · request 366 · input 48,022 · cached 47,424 · reuse ended: KV matched 544 tokens past the last state · effort xhigh · thinking on
02:43:31 TTFT of request 366: 1676.74 ms: own prefill 1676.24, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.494166
02:43:34 Done · request 366 · input 48,022 · cached 47,424 · deduplicated 544 · output 289 · tools 12·873d59e0 · TTFT 1.7s · 80.9 tok/s · 5.1 tok/cycle
02:43:34 Started · request 367 · input 48,424 · cached 48,000 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:43:36 TTFT of request 367: 1286.95 ms: own prefill 1286.69, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.264042
02:43:38 Done · request 367 · input 48,424 · cached 48,000 · deduplicated 288 · output 149 · tools 12·873d59e0 · TTFT 1.3s · 55.6 tok/s · 3.2 tok/cycle
02:43:38 Started · request 368 · input 48,591 · cached 48,416 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:43:39 TTFT of request 368: 693.082 ms: own prefill 692.827, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.254374
02:43:40 Done · request 368 · input 48,591 · cached 48,416 · deduplicated 128 · output 102 · tools 12·873d59e0 · TTFT 0.7s · 70.4 tok/s · 4.6 tok/cycle
02:43:41 Started · request 369 · input 48,999 · cached 48,576 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:43:42 TTFT of request 369: 1274.52 ms: own prefill 1273.51, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.00742
02:43:50 Done · request 369 · input 48,999 · cached 48,576 · deduplicated 96 · output 426 · tools 12·873d59e0 · TTFT 1.3s · 52.4 tok/s · 3.1 tok/cycle
02:43:50 Started · request 370 · input 50,206 · cached 48,992 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
02:43:53 TTFT of request 370: 3077.61 ms: own prefill 3077.18, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.430374
02:43:57 Done · request 370 · input 50,206 · cached 48,992 · deduplicated 416 · output 248 · tools 12·873d59e0 · TTFT 3.1s · 66.7 tok/s · 4.0 tok/cycle
02:43:57 Started · request 371 · input 51,233 · cached 50,176 · reuse ended: KV matched 256 tokens past the last state · effort xhigh · thinking on
02:44:00 TTFT of request 371: 2721.81 ms: own prefill 2721.53, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.281583
02:44:00 Memory: host claim needs 24.4 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
02:44:00 Memory: growth paused; waiting=0; suspended=0
02:44:01 Memory: growth available; resource wait cleared
02:44:07 Done · request 371 · input 51,233 · cached 50,176 · deduplicated 256 · output 411 · tools 12·873d59e0 · TTFT 2.7s · 56.9 tok/s · 3.4 tok/cycle
02:44:07 Started · request 372 · input 53,048 · cached 51,200 · reuse ended: KV matched 416 tokens past the last state · effort xhigh · thinking on
02:44:11 TTFT of request 372: 4498.72 ms: own prefill 4498.38, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.340124
02:44:30 Done · request 372 · input 53,048 · cached 51,200 · deduplicated 416 · output 918 · tools 12·873d59e0 · TTFT 4.5s · 48.3 tok/s · 2.8 tok/cycle
02:44:31 Started · request 373 · input 53,984 · cached 53,024 · reuse ended: KV matched 928 tokens past the last state · effort xhigh · thinking on
02:44:33 TTFT of request 373: 2455.28 ms: own prefill 2454.75, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.5295
02:44:34 Done · request 373 · input 53,984 · cached 53,024 · deduplicated 928 · output 100 · tools 12·873d59e0 · TTFT 2.5s · 75.5 tok/s · 4.7 tok/cycle
02:44:34 Started · request 374 · input 54,109 · cached 53,952 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:44:35 TTFT of request 374: 681.706 ms: own prefill 680.75, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.956291
02:44:37 Done · request 374 · input 54,109 · cached 53,952 · deduplicated 128 · output 131 · tools 12·873d59e0 · TTFT 0.7s · 78.2 tok/s · 5.0 tok/cycle
02:44:37 Started · request 375 · input 55,291 · cached 54,080 · reuse ended: KV matched 128 tokens past the last state · effort xhigh · thinking on
02:44:40 TTFT of request 375: 3147.01 ms: own prefill 3146.72, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.288292
02:44:41 Done · request 375 · input 55,291 · cached 54,080 · deduplicated 128 · output 96 · tools 12·873d59e0 · TTFT 3.1s · 66.1 tok/s · 4.0 tok/cycle
02:44:42 Started · request 376 · input 57,257 · cached 55,264 · reuse ended: KV matched 96 tokens past the last state · effort xhigh · thinking on
02:44:46 TTFT of request 376: 4930.28 ms: own prefill 4929.98, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.305874
02:45:00 Done · request 376 · input 57,257 · cached 55,264 · deduplicated 96 · output 766 · tools 12·873d59e0 · TTFT 4.9s · 54.6 tok/s · 3.2 tok/cycle
02:45:01 Started · request 377 · input 58,990 · cached 57,248 · reuse ended: KV matched 768 tokens past the last state · effort xhigh · thinking on
02:45:05 TTFT of request 377: 4330.23 ms: own prefill 4329.9, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.326292
02:45:05 Memory: host claim needs 15.9 MiB: met, took cache 103.5 (103.5 MiB now, 0.0 later)
02:45:05 Memory: growth paused; waiting=0; suspended=0
02:45:06 Memory: growth available; resource wait cleared
02:45:16 Done · request 377 · input 58,990 · cached 57,248 · deduplicated 768 · output 677 · tools 12·873d59e0 · TTFT 4.3s · 59.6 tok/s · 3.4 tok/cycle
02:45:16 Started · request 378 · input 61,034 · cached 58,976 · reuse ended: KV matched 672 tokens past the last state · effort xhigh · thinking on
02:45:22 TTFT of request 378: 5103.83 ms: own prefill 5103.08, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.747125
02:45:23 Memory: host claim needs 194.9 MiB: met, took cache 0.0 (203.6 MiB now, 0.0 later)
02:45:23 Memory: growth paused; waiting=0; suspended=0
02:45:24 Memory: growth available; resource wait cleared
02:45:40 Done · request 378 · input 61,034 · cached 58,976 · deduplicated 672 · output 1,062 · tools 12·873d59e0 · TTFT 5.1s · 56.2 tok/s · 3.2 tok/cycle
02:45:41 Started · request 379 · input 62,345 · cached 61,024 · reuse ended: KV matched 1,056 tokens past the last state · effort xhigh · thinking on
02:45:44 TTFT of request 379: 3357.01 ms: own prefill 3356.5, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.506999
02:45:49 Done · request 379 · input 62,345 · cached 61,024 · deduplicated 1,056 · output 298 · tools 12·873d59e0 · TTFT 3.4s · 60.0 tok/s · 3.5 tok/cycle
02:45:49 Started · request 380 · input 62,763 · cached 62,336 · reuse ended: KV matched 288 tokens past the last state · effort xhigh · thinking on
02:45:50 TTFT of request 380: 1293.91 ms: own prefill 1292.64, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.26987
02:45:55 Done · request 380 · input 62,763 · cached 62,336 · deduplicated 288 · output 352 · tools 12·873d59e0 · TTFT 1.3s · 78.4 tok/s · 4.6 tok/cycle
02:45:55 Started · request 381 · input 64,227 · cached 62,752 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
02:45:59 TTFT of request 381: 3724.47 ms: own prefill 3724.04, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.429583
02:46:08 Done · request 381 · input 64,227 · cached 62,752 · deduplicated 352 · output 568 · tools 12·873d59e0 · TTFT 3.7s · 62.3 tok/s · 3.7 tok/cycle
02:46:08 Started · request 382 · input 66,009 · cached 64,192 · reuse ended: KV matched 576 tokens past the last state · effort xhigh · thinking on
02:46:13 TTFT of request 382: 4513.7 ms: own prefill 4513.3, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.404709
02:46:18 Done · request 382 · input 66,009 · cached 64,192 · deduplicated 576 · output 317 · tools 12·873d59e0 · TTFT 4.5s · 59.5 tok/s · 3.4 tok/cycle
02:46:18 Started · request 383 · input 67,998 · cached 65,984 · reuse ended: KV matched 320 tokens past the last state · effort xhigh · thinking on
02:46:23 TTFT of request 383: 4970.32 ms: own prefill 4969.95, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.374666
02:46:33 Memory: host claim needs 86.8 MiB: met, took cache 0.0 (101.8 MiB now, 0.0 later)
02:46:33 Memory: growth paused; waiting=0; suspended=0
02:46:34 Memory: growth available; resource wait cleared
02:47:08 Done · request 383 · input 67,998 · cached 65,984 · deduplicated 320 · output 2,435 · tools 12·873d59e0 · TTFT 5.0s · 53.9 tok/s · 3.1 tok/cycle
02:47:08 Started · request 384 · input 71,426 · cached 67,968 · reuse ended: KV matched 2,464 tokens past the last state · effort xhigh · thinking on
02:47:17 TTFT of request 384: 8457.69 ms: own prefill 8456.99, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.701832
02:47:20 Done · request 384 · input 71,426 · cached 67,968 · deduplicated 2,464 · output 184 · tools 12·873d59e0 · TTFT 8.5s · 54.1 tok/s · 3.2 tok/cycle
02:47:20 Memory: host claim needs 23.7 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:47:20 Memory: growth paused; waiting=0; suspended=0
02:47:20 Started · request 385 · input 72,467 · cached 71,392 · reuse ended: prompt parts from the cache at 71,392 · effort xhigh · thinking on
02:47:23 TTFT of request 385: 2810.82 ms: own prefill 2810.49, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.326292
02:47:23 Memory: growth available; resource wait cleared
02:47:54 Done · request 385 · input 72,467 · cached 71,392 · output 1,611 · tools 12·873d59e0 · TTFT 2.8s · 51.6 tok/s · 3.0 tok/cycle
02:47:54 Started · request 386 · input 74,521 · cached 72,448 · reuse ended: KV matched 1,600 tokens past the last state · effort xhigh · thinking on
02:47:59 TTFT of request 386: 5097.27 ms: own prefill 5096.54, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.726208
02:48:04 Done · request 386 · input 74,521 · cached 72,448 · deduplicated 1,600 · output 235 · tools 12·873d59e0 · TTFT 5.1s · 54.9 tok/s · 3.1 tok/cycle
02:48:04 Memory: host claim needs 49.5 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
02:48:04 Memory: growth paused; waiting=0; suspended=0
02:48:04 Started · request 387 · input 75,181 · cached 74,496 · reuse ended: prompt parts from the cache at 74,496 · effort xhigh · thinking on
02:48:06 TTFT of request 387: 1910.14 ms: own prefill 1909.8, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.339959
02:48:06 Memory: growth available; resource wait cleared
02:48:12 Done · request 387 · input 75,181 · cached 74,496 · output 356 · tools 12·873d59e0 · TTFT 1.9s · 55.8 tok/s · 3.3 tok/cycle
02:48:12 Started · request 388 · input 75,877 · cached 75,168 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
02:48:14 TTFT of request 388: 1962.05 ms: own prefill 1960.62, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.42863
02:48:22 Memory: host claim needs 162.2 MiB: met, took cache 0.0 (169.7 MiB now, 0.0 later)
02:48:22 Memory: growth paused; waiting=0; suspended=0
02:48:23 Memory: growth available; resource wait cleared
02:48:33 Memory: host claim needs 7.6 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:48:33 Memory: growth paused; waiting=0; suspended=0
02:48:34 Memory: growth available; resource wait cleared
02:48:55 Done · request 388 · input 75,877 · cached 75,168 · deduplicated 352 · output 2,196 · tools 12·873d59e0 · TTFT 2.0s · 53.2 tok/s · 3.1 tok/cycle
02:48:56 Started · request 389 · input 78,327 · cached 75,872 · reuse ended: KV matched 2,176 tokens past the last state · effort xhigh · thinking on
02:49:02 TTFT of request 389: 6220.4 ms: own prefill 6219.79, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.606208
02:49:02 Memory: host claim needs 98.1 MiB: met, took cache 0.0 (101.8 MiB now, 0.0 later)
02:49:02 Memory: growth paused; waiting=0; suspended=0
02:49:03 Memory: growth available; resource wait cleared
02:51:01 Memory: host claim needs 47.5 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
02:51:01 Memory: growth paused; waiting=0; suspended=0
02:51:02 Memory: growth available; resource wait cleared
02:48:12 Done · request 387 · input 75,181 · cached 74,496 · output 356 · tools 12·873d59e0 · TTFT 1.9s · 55.8 tok/s · 3.3 tok/cycle
02:48:12 Started · request 388 · input 75,877 · cached 75,168 · reuse ended: KV matched 352 tokens past the last state · effort xhigh · thinking on
02:48:14 TTFT of request 388: 1962.05 ms: own prefill 1960.62, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.42863
02:48:22 Memory: host claim needs 162.2 MiB: met, took cache 0.0 (169.7 MiB now, 0.0 later)
02:48:22 Memory: growth paused; waiting=0; suspended=0
02:48:23 Memory: growth available; resource wait cleared
02:48:33 Memory: host claim needs 7.6 MiB: met, took cache 0.0 (33.9 MiB now, 0.0 later)
02:48:33 Memory: growth paused; waiting=0; suspended=0
02:48:34 Memory: growth available; resource wait cleared
02:48:55 Done · request 388 · input 75,877 · cached 75,168 · deduplicated 352 · output 2,196 · tools 12·873d59e0 · TTFT 2.0s · 53.2 tok/s · 3.1 tok/cycle
02:48:56 Started · request 389 · input 78,327 · cached 75,872 · reuse ended: KV matched 2,176 tokens past the last state · effort xhigh · thinking on
02:49:02 TTFT of request 389: 6220.4 ms: own prefill 6219.79, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 0.606208
02:49:02 Memory: host claim needs 98.1 MiB: met, took cache 0.0 (101.8 MiB now, 0.0 later)
02:49:02 Memory: growth paused; waiting=0; suspended=0
02:49:03 Memory: growth available; resource wait cleared
02:51:01 Memory: host claim needs 47.5 MiB: met, took cache 0.0 (67.9 MiB now, 0.0 later)
02:51:01 Memory: growth paused; waiting=0; suspended=0
02:51:02 Memory: growth available; resource wait cleared
02:51:02 Done · request 389 · input 78,327 · cached 75,872 · deduplicated 2,176 · output 8,299 · tools 12·873d59e0 · TTFT 6.2s · 68.9 tok/s · 4.2 tok/cycle
02:51:03 Started · request 390 · input 86,653 · cached 78,304 · reuse ended: KV matched 8,320 tokens past the last state · effort xhigh · thinking on
02:51:23 TTFT of request 390: 20481.9 ms: own prefill 20480.6, claim wait 0, decode 0, other prefill 0, unit wait 0, rest 1.25929
02:51:24 Memory: host claim needs 127.2 MiB: met, took cache 0.0 (135.8 MiB now, 0.0 later)
02:51:24 Memory: growth paused; waiting=0; suspended=0
02:51:25 Memory: growth available; resource wait cleared
02:52:03 Done · request 390 · input 86,653 · cached 78,304 · deduplicated 8,320 · output 2,249 · tools 12·873d59e0 · TTFT 20.5s · 56.4 tok/s · 3.3 tok/cycle
