# OpenCode ten-commit trial

[Documentation index](../README.md) · [Trial outcome](../../specs/001-directed-maintenance/research.md#accepted-ten-commit-update-2026-12-18) · [Current operator guide](../../specs/001-directed-maintenance/quickstart.md)

These commands describe a historical setup. They can create clones,
use a live model and change local branches if executed and approved.
The product-branch example below follows this trial's accepted pair.

For current maintenance use
the actual accepted upstream base and committed product tip, and a wanted new
target. See [choosing the first independent update](../../specs/001-directed-maintenance/quickstart.md#choosing-the-first-independent-update)
and [next update after product commits](../../specs/001-directed-maintenance/quickstart.md#next-update-after-product-commits).

Use an ordinary maintenance clone. The examples use `~/git/forksync-opencode` when it has no pending batch. Leave `~/git/opencode` available for development with its local `core.hooksPath`. The trial creates and switches branches only in the maintenance clone. Do not delete or reclone a directory to clear a HOLD.

| Role | What belongs there |
|---|---|
| `~/git/opencode` | Original development checkout. It can supply a missing Git object. Its local hook configuration blocks direct ForkSync use. |
| `~/git/forksync-opencode` | Run here or select this checkout with `--checkout`. Each maintenance clone has its own journal and local destination. |
| OpenCode runtime | Use the existing native build in the original development checkout and the existing native profile. ForkSync's maintained repository is the clone. |

The [original trial](../../specs/001-directed-maintenance/research.md#ten-commit-trial-outcome-2026-12-18) stopped on HOLD with F0 `fe50b73`. Preserve that checkout and its frozen inputs. The example below uses the revised `dev` at `fb2bd8f` for a separate first update.

It assumes a clean maintenance checkout with no active batch and the existing independent Mac executable and profile. The [native recipe](https://github.com/DmytroOrlov/opencode/blob/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7/script/n.py) checks Bash 5 or later, Bun 1.4.4 and Node v26.4.0. Its durable Node cache is outside the checkout. Admission records the identity of the newly selected executable, then verifies it on reuse. The [earlier experimental executable](coordination.md#native-validation-onboarding-and-first-use-boundary-2026-12-12) remains historical evidence.

To reproduce this historical trial with those exact inputs, use the block below. It creates a fresh checkout, prints its path and supplies the [observations from the previous attempt](../../specs/001-directed-maintenance/opencode-first-10.md) to both roles. The note carries no acceptance authority. The new clone has a separate branch and journal. The runtime uses the selected profile.

```sh
(
  set -e
  fs="$HOME/git/forksync"
  source_repo="$HOME/git/opencode"
  base=fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7
  target=2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491
  test "$(git -C "$source_repo" rev-parse refs/heads/dev)" = "$base"
  checkout=$(mktemp -d "$HOME/git/forksync-opencode-10.XXXXXX")
  printf 'Maintenance checkout %s\n' "$checkout"
  git clone --no-hardlinks --branch dev "$source_repo" "$checkout"
  cd "$checkout"
  test "$(git rev-parse HEAD)" = "$base"
  git cat-file -e "$target^{commit}" 2>/dev/null ||
    git fetch --no-tags --no-write-fetch-head --no-recurse-submodules "$source_repo" "$target" ||
    git fetch --no-tags --no-write-fetch-head --no-recurse-submodules https://github.com/anomalyco/opencode.git "$target"
  "$fs/.venv/bin/forksync" directed run --target "$target" --destination forksync/first-10 \
    --engineering-context "$fs/specs/001-directed-maintenance/opencode-first-10.md"
)
```

Use the selected path for the repository check in the plan. Follow the [first-use prompts](../../specs/001-directed-maintenance/quickstart.md#first-use-without-a-settings-file) in that clone.

| Check the plan before approving | Expected value |
|---|---|
| Repository | The printed maintenance path for the independent trial, or the existing clean clone you selected |
| Source branch and fork tip F0 | `dev` at `fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7` |
| Initial recipe SHA256 | `1c4a349b2b0975d3c5973c45fee7eff7d9e50a8934cb2e6fbbb75ea370b62997` |
| Common upstream base U0 | `c617e0993708983edb469fef5508c0d023507d25` |
| Endpoint and target E = T | `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491` |
| Local destination | `forksync/first-10` for the command above |
| Runtime and scope | Expected IMPLEMENT and ACCEPT models, limits, executable, profile, validation environment, full tracked fork obligations and local delivery only |

The [comparison](https://github.com/DmytroOrlov/opencode/compare/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7...2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491) has five fork commits and ten upstream commits. Receipts for earlier tips such as `cff22b3` or `fe50b73` cannot qualify the new F0. If the short ID is ambiguous, use the full target above. Decline a plan with an unexpected identity, model, budget or scope.

The [revised OpenCode recipe](https://github.com/DmytroOrlov/opencode/blob/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7/docs/fork/validation.md#L61-L76) can quarantine two exact tabs tests during full validation. The native receipt records applicability in `known_flaky_scope` and any omissions in `known_flaky_exclusions`. A change to the recorded platform, any of the 18 pinned files or a relevant lock resolution brings both tests back into scope. Focused runs keep the native selection. Jump to latest remains required.

## Verify the trial result

```sh
forksync directed status --json
git status --short --branch
git show -s --format='%H %T %P' forksync/first-10
git rev-parse dev
```

Expect `accepted/done`, no blocker or pending effect, zero open findings, and a clean checkout on the destination. The result is **one local commit** carrying the integrated fork changes. Its sole parent is the full target above. Its commit and tree must match the final candidate and completed, reconciled, exit-zero validation. The source branch stays at F0. There is no push or application installation.

Record baseline and update time separately, hands-on minutes, model turns, validation runs, interventions and their causes, and the accepted SHA or precise HOLD. This small trial tests operability. It cannot by itself establish SC-005.


## Product branch after the ten-commit trial

The following worked example assumes the historical delivery is already
available in the development repository. For current work use
[the general procedure](../../specs/001-directed-maintenance/quickstart.md#next-update-after-product-commits).

Reuse the delivered fork as a real development base. The [accepted ten-commit update](../../specs/001-directed-maintenance/research.md#accepted-ten-commit-update-2026-12-18) has accepted fork `c6b8f73543c45938ebbc07257be615aa2c3166f6` and upstream `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491`. Its receipt qualifies that exact tree.

In the development repository, create a product branch from the delivered `forksync/first-10` branch (the operator already pushed it to this local repository).

```sh
git -C "$HOME/git/opencode" switch -c product/next forksync/first-10
```

Develop, test and commit the wanted product changes there. Keep the fork contract, keepers, seams, constitution and validation authority aligned with those changes, including the actual native recipe. The old accepted branch and its journal need no mutation. After committing the product changes, run the following block. Enter a wanted upstream commit ID from the newer upstream history. The target must be a strict descendant of the accepted upstream and available locally or through the source repository/upstream.

```sh
(
  set -e
  fs="$HOME/git/forksync"
  source_repo="$HOME/git/opencode"
  branch=product/next
  base=2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491
  printf 'Next upstream target (commit ID): '
  read -r target
  test -n "$target"
  checkout=$(mktemp -d "$HOME/git/forksync-opencode-next.XXXXXX")
  git clone --no-hardlinks --branch "$branch" "$source_repo" "$checkout"
  cd "$checkout"
  git cat-file -e "$target^{commit}" 2>/dev/null ||
    git fetch --no-tags --no-write-fetch-head --no-recurse-submodules "$source_repo" "$target" ||
    git fetch --no-tags --no-write-fetch-head --no-recurse-submodules https://github.com/anomalyco/opencode.git "$target"
  target=$(git rev-parse --verify "$target^{commit}")
  test "$target" != "$base"
  test "$(git merge-base --all HEAD "$target")" = "$base"
  printf 'Maintenance checkout %s; product F0 %s\n' "$checkout" "$(git rev-parse HEAD)"
  "$fs/.venv/bin/forksync" directed run --target "$target" --upstream "$base" \
    --destination forksync/next
)
```

Approve only if U0 is the previous endpoint, F0 is the committed product tip, E=T is the new target, and the runtime, roles, recipe and scope are correct. Select the trusted executable and model in this clone. Retain the two useful project-specific lessons from the [review](../../specs/001-directed-maintenance/opencode-first-10.md#accepted-update-review) in the product branch’s tracked seams when applicable, or supply the note with `--engineering-context "$fs/specs/001-directed-maintenance/opencode-first-10.md"` in the launch block as attributed evidence. The new F0 is unmeasured by default; choose `--measure-f0` when a new baseline measurement is materially useful. The ordinary target path requires a complete green profile and final ACCEPT. On success, push the new destination back to the development repository if wanted. Continue using the same accepted pair in the old maintenance journal only when the checkout is at its exact recorded accepted fork.

The same workflow applies if you reorganize the fork delta into product commits: preserve the intended fork behavior and verify the actual common base and resulting F0 before the new run. The old acceptance cannot certify a changed tree. If the common base differs, choose the actual verified one rather than asserting the previous endpoint.
