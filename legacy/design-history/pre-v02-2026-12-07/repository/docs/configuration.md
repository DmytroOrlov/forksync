# ForkSync v0.1 configuration

ForkSync v0.1 is configured by explicit operator documents. There is no
discovery, no global calibration and no implicit authority. Every input below is
verified at onboarding and frozen into the acceptance authority; a mutable
candidate cannot weaken it.

## State location

The operational store is a single SQLite database. Its path is `--state`, the
`FORKSYNC_STATE` environment variable, or `~/.local/state/forksync/forksync.db`.
Git owns source and draft snapshots; the store owns only operational state.

## Project inputs (`--inputs`)

A JSON document with exactly these fields:

```json
{
  "location": "/absolute/authorized/checkout",
  "executable": {
    "path": "/absolute/path/to/opencode",
    "sha256": "<64-hex-digest>",
    "version": "<executable version>"
  },
  "profile": {
    "name": "profile-name",
    "root": "/absolute/private/native/profile/root",
    "provider": "provider-id",
    "model": "model-id",
    "variant": "variant-id",
    "route": "http://127.0.0.1:PORT/v1",
    "roles": {
      "planning": "planner-agent",
      "implementation": "implementation-agent",
      "review": "reviewer-agent"
    }
  },
  "limits": {
    "startup_seconds": 20,
    "request_seconds": 30,
    "wait_seconds": 1800,
    "shutdown_seconds": 10,
    "max_response_bytes": 2097152,
    "max_prompt_bytes": 131072,
    "max_message_pages": 50,
    "max_message_entries": 10000,
    "log_tail_bytes": 65536
  },
  "knowledge_manifest": "/absolute/path/to/knowledge.json",
  "validation": {
    "commands": [["bun", "run", "typecheck"]],
    "documents": {"relative/doc.md": "<64-hex-digest>"}
  },
  "approved_instruction_hashes": {
    "AGENTS.md": "<64-hex-digest>"
  }
}
```

Authority rules enforced at load time:

- `location` must be an existing absolute directory; the native profile `root`
  must be outside it.
- `executable.path` must be absolute; its SHA-256 and version are re-verified
  against the actual bytes before any native launch.
- `profile.route` must be a literal loopback route.
- `profile.roles` must name exactly the planning, implementation and review
  roles.
- `limits` must be finite, positive and non-contradictory (the request deadline
  cannot exceed the protected-turn deadline).
- Unknown fields are rejected; contradictory limits fail closed.

## Knowledge manifest (`knowledge_manifest`)

Exactly three documents — Contract, Keepers and Seams — each with its exact
SHA-256:

```json
{
  "documents": [
    {"kind": "contract", "path": "contract.md", "sha256": "<digest>"},
    {"kind": "keepers",  "path": "keepers.md",  "sha256": "<digest>"},
    {"kind": "seams",    "path": "seams.md",    "sha256": "<digest>"}
  ]
}
```

Place the manifest and its UTF-8 documents outside the maintained checkout.
Document paths are relative to the resolved manifest directory and must stay
within it. ForkSync hashes the same bytes it decodes. Before initial acceptance,
a changed bootstrap document fails admission.

After acceptance, ForkSync loads the exact document snapshots recorded in the
latest checkpoint. The Contract stays fixed. Independent review can record
verified Keeper and Seam updates against an exact candidate and its validation
evidence. ForkSync records the resulting identities with the checkpoint. The
bootstrap files are never rewritten.

## Validation authority (`validation`)

`validation.commands` is the operator-approved list of exact argv vectors the
controller may run. Each is executed with the checkout as cwd, `shell=False`,
`stdin=DEVNULL`, an explicit minimal environment, a bounded timeout, and the
real exit status retained. No shell command is ever assembled from model text.
`validation.documents` optionally pins additional exact document identities.

## Native profile (`--profile`)

The operator-provisioned native profile JSON names the provider, package,
settings, models, the selected model/variant, the loopback route and the three
role agents. ForkSync does not reconstruct providers, credentials or inference;
it selects this approved profile and verifies the actual executable identity
before launch.

## Frozen acceptance authority

Onboarding freezes a `FrozenAuthority` containing the Contract/Keepers/Seams
SHA-256 identities, the flat profile identity (selected executable, provider,
model, variant, route, trusted-config digest and role agents), the Constitution
version and the validation authority. This authority is independent of any
mutable candidate: the store rejects a candidate, run or checkpoint whose frozen
authority differs, so a candidate can never remove obligations, lower validation
requirements or silently alter the Contract or profile identity.

## Runnable example

```sh
forksync onboard --checkout /srv/fork --inputs project.json \
  --profile profile.json --project-id prj_demo \
  --upstream 7828491cc9d8e482eda4f7ca7bb2287fdbecca00 \
  --fork 75eac78b27f20096e95b832034208aab0882693f --branch main

forksync run --checkout /srv/fork --inputs project.json \
  --profile profile.json --project-id prj_demo \
  --upstream 7828491cc9d8e482eda4f7ca7bb2287fdbecca00 \
  --fork 75eac78b27f20096e95b832034208aab0882693f \
  --endpoint 73215c55ebba6ce79c4e8597e047eb024ea64bb5 \
  --slice-review --evidence-dir /srv/forksync-evidence
```

ForkSync v0.1 has no OS sandbox and makes no containment claim against malicious
upstream code or dependencies; the authorized checkout is a trusted engineering
environment.
