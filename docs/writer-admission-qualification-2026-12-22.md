# Writer admission qualification · 22 December 2026

**GO for one operator-approved, single-commit experiment using the corrected working tree.** Keep `b-a47068d8ddfd49259f0fb6b70a45445c`, its checkout and `7446979682` isolated. Its prompt was unsent and the original activity remains unattributed. The batch and ordinary profile stayed untouched. No paid calls or real migration ran.

## Findings and correction

- **620c117** held early but sent on a negative final inventory at IMPLEMENT read 3, readiness read 4 and final read 4. Each scripted case validated and moved its disposable ref. After lost acknowledgement it reused the negative result. **7816cc9** retried the early and final samples and sent once on a positive observation. After the old method lost an acknowledgement, 7816cc9 blocked all three negative records on resume with `DIRECTED_ADMISSION_CONFLICT`.
- **7816cc9 could forget a peer after POST.** A terminal wait replaced simultaneous activity with idle. ForkSync never queried the surviving scripted job and promoted `a994c465cc`. ForkSync now records sightings before polling again and checks descendant jobs without adopting or cancelling peers. Peers get a bounded wait. Removing just the terminal callback restored the erroneous acceptance.
- **7816cc9 could reuse a foreign conversation.** A new role session lacked a previous dispatch boundary. On native OpenCode, inserting a scripted external prompt into the new IMPLEMENT or readiness session allowed three controller POSTs, one validation and promotion to `543332fa6d` or `2dffa119cf`. The first POST now requires empty history. Existing checks protect reuse. The corrected controller withheld each affected POST.

Under the repository lock, reserve one intent with `sent=false`, recheck identity, history, decisions, activity, jobs, processes and checkout within the allowance, then persist positive admission and `sent=true` together **before POST**. Reconcile that ID without replay. Both intent and retained dispatch must show positive admission. Later idle cannot repair a conflict. Validation and local CAS retain their independent gates. Review now reuses the completed-effect check. The three production files grew from 5,703 to 5,730 lines (+57/−30), including one bounded history read per first-use check. No new role, protocol or schema.

## Native evidence

Apple Silicon macOS, Python 3.15.3, Git 2.56.0, unchanged OpenCode `0.0.0-dev-202612221049`, SHA-256 `bb11a7cce3b6b76b2ecd55ef9cbe4a7301a04cc0b349c9b74161643710415322`. Public CLI, disposable Git and SQLite, private profiles, loopback scripted provider. Observed prompt IDs against committed intents, actual fixture validation launches, checkpoints and refs. Triples follow IMPLEMENT / readiness / final ACCEPT. All matrix holds kept the destination at F0 `16d962a282`.

| Condition | Observed outcome |
|---|---|
| Clean / concurrent second service | 3 controller POSTs, 3 corresponding provider calls, 1 launch. Validated tip = destination `592f1419c4` / `8e2b4a8e1e`. Second service answered again. |
| Private peer at early / last inventory | Each run continued automatically with the original ID, 3 POSTs and 1 launch. Last-read destinations `0aa22f8be3` / `a33da8e379` / `33f1a3aedc`. |
| Persistent peer / SIGINT before send / unexplained edit | 0/1/2 POSTs and 0/0/1 launches. Across 13–14 busy samples, remaining time fell from 2.8–2.9 s to 13–22 ms before separate release checks. Busy and interrupted cases resumed the reserved ID after release. Edits held at `3731277fd7` / `f9c7840b5b` / `13c963843e`. |
| Concurrent owned and peer prompts | Both left the active map while a peer shell still ran. ForkSync observed its exit. Foreign session history blocked dispatch at all three stages. |
| Injected acknowledgement loss after real POST | Resume reached 3 distinct POSTs and 1 launch total. Destinations `9426c4b6d0` / `908439aba3` / `3de02ed365`. |
| Constructed negative SQLite admissions | Pending recovery stayed at 1/2/3 POSTs. Completed readiness / final negatives held at 2/3 POSTs, 0/1 launches, checkpoints `88667735e5` / `57246f5e84`. |
| Interruption boundary | Injected loss between the sent marker and HTTP held on resume with 0/1/2 POSTs. SIGINT following native completion held with 1/2/3 POSTs and 0/0/1 launches. |

Two services shared an isolated database. Each reported its own active map. The other service could read session location and running jobs by session ID. With both maps empty, a parent's recursive query still included its child's live shell. In a separate run with peer shells first seen after each POST, all three drained automatically and the tested tip `1d9a16a966` advanced. Activity cannot establish a checkout write. Polling leaves a race before POST. Keep checkout and role sessions exclusive. Scripted answers cannot establish engineering quality, model costs or autonomous reliability.

## Regression and compatibility

**383 passed, 2 skipped** across directed discovery, session protocol, Git draft and validation recipe, combining runs by test ID. This includes all 21 foreground, 5 PTY writer, 20 session protocol and installed-wheel instruction checks. Skips were the opt-in live provider and historical indistinguishable concurrent edit outside exclusive ownership. **[Native qualification](../tests/directed/native_qualification.py) passed 5/5** on the final tree, including 18 controller cases. Python warned about detached supervisor processes at launch. The reported PIDs had exited when checked.

The six-worker pass recorded 379 passes, two skips and two failures. The retirement comparison rejected new peer evidence. Its revised test verifies retention, unchanged prior history and refusal while a peer job survives. It and [two added controls](../tests/directed/test_prompt_admission.py) passed separately. A one-second pre-session drain expired safely under load and passed unchanged alone. The wait bound covers repeated inventories. In isolation, dispatch followed the first wait notice by 1.063 s including final Git checks and persistence. The turn deadline is checked again before POST.

My first harness misidentified the frozen recipe by filename, waited on a stopped service and counted a peer follow-up as a controller request. I corrected the observers and repeated affected cases. The native tool and disconnect tests expected four provider calls and failed on six. Both held safely. Two synthetic empty-response continuations explained the difference within the same turn. The updated assertion checks the exact sequence and user count.

Fresh clones reached the expected plans with a disposable profile and scripted binding. I declined approval and verified unchanged refs. The successful ten-commit input was `fb2bd8f` on `c617e09` → `2a8604c`. I also checked the earlier `fe50b73` attempt. The 290-commit `ac31884e0c` / `a19d5e2ca2` → `9b31adad77` and next 599-commit plans passed their 41- and 42-lane recipe preflights. No full product profile ran. Bash 5.3, Bun 1.4.4 and cached Node v26.4.0 were present. PowerShell was absent on PATH, relevant to separate Desktop Web checks. Single-commit workflows remain supported. Five-commit delivery remains outside this experiment.

## Operator only

Use this local working tree on main at `7816cc9` with the unstaged correction. The published commit alone lacks both fixes. Select the checked executable and the operator-authorized model. Verify provider allowance, profile, full scope, deferred F0 policy and recipe digest `672d38a5ae6ace502aa3ad5946333d76eb846997afc8f3cac2f744e37e2f56e1` before approval. Live authorization and capacity remain untested. Use the exact endpoint below. The release tag differs.

```sh
(
  unset TELEGRAM TELEGRAM_CHAT_ID
  set -eu
  fs="$HOME/git/forksync"
  src="$HOME/git/opencode"
  u=9b31adad77abef9b98e00ac0453dd05cc91c4e41
  f=6bf8b54212e22a5f171e639f1db08a9dec768323
  t=e1434687982ae26bb507bd67f981fceaa8505902
  cd "$fs/src/forksync"
  test "$(cat directed/controller.py directed/native.py runtime/session.py | shasum -a 256 | cut -d' ' -f1)" = 2781c391a4ad569a4732a546ef13786589e27c719a97ec32639416150794fda1
  exe="$src/packages/cli/dist/cli-darwin-arm64/bin/opencode"
  test "$(shasum -a 256 "$exe" | cut -d' ' -f1)" = bb11a7cce3b6b76b2ecd55ef9cbe4a7301a04cc0b349c9b74161643710415322
  d=$(mktemp -d "$HOME/git/forksync-e1434687.XXXXXX")
  echo "$d"
  git clone --no-hardlinks --branch dev "$src" "$d"
  cd "$d"
  test "$(git rev-parse HEAD)" = "$f"
  test "$(git merge-base --all "$f" "$t")" = "$u"
  test -z "$(git status --porcelain)"
  "$fs/.venv/bin/python" script/n.py --quick
  "$fs/.venv/bin/forksync" directed run --target "$t" --destination forksync/trial-e143468798
)
```
