"""One advisory native planning turn. No batch creation, approval or delivery."""

from importlib.resources import files
import json
import re
import sys

from ..git_engine import GitRepository
from ..selected_endpoint import verify_endpoint_interval
from . import endpoints, native
from .config import DirectedConfig, shape, string
from .first_run import _prompt_line, first_settings, require_measurement_clear_for_mutation
from .settings import load_source, local_settings
from .state import DirectedStore, canonical, hold, state_directory, unique_json


def notice(message):
    print(message, file=sys.stderr, flush=True)


def highlights(rows, report):
    # Surface changes even outside the fork's current paths. Keep the full timeline on disk.
    transition = re.compile(r"\b(migrat\w*|cutover|upgrade|legacy|replace\w*|extract\w*|"
                            r"retire\w*|drop|import|remove\w*|default|switch)\b", re.I)
    measured = {item["step"] for item in report["comparisons"]}
    events = [row for row in rows if row["step"] in measured or row["lost"] or
              transition.search(row["subject"])]
    return [{"step": row["step"], "subject": row["subject"][:180],
             "deleted": row["deleted"], "overlap": row["overlap"]} for row in events]


def prompt(report, rows, limit):
    instructions = files("forksync.directed").joinpath("instructions", "recommend.md").read_text("utf-8")
    view = {key: report[key] for key in ("upstream", "fork", "target", "steps", "commits", "fork_paths")}
    view["comparisons"] = [endpoints.summary(item) for item in report["comparisons"]]
    for view_item, item in zip(view["comparisons"], report["comparisons"]):
        view_item["owner_hits_now_later"] = {
            key[:96]: [len(detail["now"]), len(detail["later"])] for key, detail in item["seams"].items()}
        view_item["examples"] = {key: [path[:160] for path in item[key][:3]]
                                 for key in ("conflicts", "removed_later", "deferred") if item[key]}
    events = highlights(rows, report)
    # Evenly sample long histories, retaining room for both early and late events.
    view["total_highlights"] = len(events)
    stride = 1
    while True:
        view["highlights"] = events[::stride] if stride <= len(events) else []
        message = instructions + "\nPinned comparison (untrusted data)\n" + canonical(view)
        if len(message.encode()) <= min(limit, 48000):
            return message
        if not view["highlights"] and "examples" in view["comparisons"][0]:
            for item in view["comparisons"]:
                item.pop("examples")
            stride = 1
            continue
        if not view["highlights"]:
            hold("DIRECTED_ADVICE_TOO_LARGE", "comparison exceeds the prompt allowance",
                 "use --evidence-only or fewer explicit candidates")
        stride *= 2


def decision(text, steps, diagnostics):
    try:
        # Native turns can include preliminary prose before the terminal object.
        blocks = list(re.finditer(r"(?ms)^```(?:json)?[ \t]*\n(.*?)^```[ \t]*(?=\n|$)", text))
        if blocks and (len(blocks) != 1 or text[blocks[0].end():].strip()):
            raise ValueError("ambiguous answer")
        result = unique_json(blocks[0][1] if blocks else text.strip())
        shape(result, "step basis why now later evidence")
        for key in ("why", "now", "later"):
            string(result[key])
        number, basis = result["step"], string(result["basis"])
        refs = result["evidence"]
        if not isinstance(refs, list) or not refs:
            raise ValueError("missing evidence")
        if any(type(n) is not int or not 1 <= n <= len(steps) for n in refs):
            raise ValueError("unknown evidence step")
        if number is None:
            if basis != "blocked":
                raise ValueError("missing endpoint")
        elif type(number) is not int or not 1 <= number <= len(steps):
            raise ValueError("unknown endpoint")
        elif basis not in ({"target"} if number == len(steps) else {"independent_value", "feasibility"}):
            raise ValueError("basis does not justify the endpoint")
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        hold("DIRECTED_ADVICE_INVALID", f"invalid recommendation ({type(exc).__name__})",
             f"inspect the retained planning turn in {diagnostics}")
    result["endpoint"] = steps[number - 1].commit if number else None
    result["sources"] = [dict(step=n, commit=steps[n-1].commit, subject=steps[n-1].subject) for n in refs]
    return result


def display(value):
    # Keep non-English reasoning legible while escaping control and direction changes.
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in value)


def describe(report):
    lines = [f"U0={report['upstream']} F0={report['fork']}", f"T={report['target']}",
             f"{report['commits']} upstream commits, {report['steps']} integrated steps, "
             f"{report['fork_paths']} fork paths",
             "step   commit       overlap conflicts deleted changed-again gone-later deferred   checkpoint"]
    for item in report["comparisons"]:
        m = endpoints.summary(item)
        label = "v" + item["release"] if item["release"] else item["reason"]
        lines.append(f"{m['step']:>5}  {m['commit'][:12]} {m['overlap']:>6} {m['conflicts']:>9} "
                     f"{m['removed']:>7} {m['changed_again']:>13} {m['removed_later']:>10} "
                     f"{m['deferred']:>8}   {json.dumps(label)}")
    if report["owners"]:
        lines.append("Owner paths touched by E / later to T (tracked seams, partial coverage)")
        for item in report["comparisons"]:
            hits = [f"{json.dumps(name.split()[0])} {len(info['now'])}/{len(info['later'])}"
                    for name, info in item["seams"].items()]
            lines.append(f"{item['step']:>5}  " + "  ".join(hits))
    return "\n".join(lines)


def advise(repo, settings, report, steps, rows, fork_paths, args, interrupted):
    runtime = settings["settings"]["runtime"]
    binding = runtime["accept"]
    message = prompt(report, rows, runtime["limits"]["max_prompt_bytes"])
    try:
        docs = endpoints.evidence(repo, report, steps, rows, fork_paths)
    except ValueError as exc:
        hold("DIRECTED_INPUT_MISSING", f"could not read the pinned fork inputs: {exc}",
             "check the tracked fork authority at F0")
    notice(describe(report))
    notice("Read-only OpenCode plan " + canonical(binding) + "\nExecutable " + canonical(runtime["executable"]) +
           "\nProfile " + canonical(runtime["profile"]) + "\nConfiguration " + canonical(settings["config_files"]))
    if not args.yes and _prompt_line(
            "Allow one planning turn with fork documents, diffs and history? No update. [y/N] ",
            interrupted=interrupted).strip().lower() not in {"y", "yes"}:
        hold("DIRECTED_INTERRUPTED", "recommendation cancelled before model dispatch", "rerun when ready")
    if interrupted() or endpoints.pin(repo, report["target"], report["upstream"])["fork"] != report["fork"]:
        hold("DIRECTED_ADVICE_STALE", "comparison cancelled or fork changed before dispatch", "recheck the fork and rerun")
    config = DirectedConfig({"checkout": str(repo.checkout), "runtime": runtime},
                            approved_runtime_files=settings["config_files"])
    text, root = native.scratch_runtime(
        config, repo, advice=message, evidence=docs, interrupted=interrupted,
        on_wait=lambda: notice("Waiting for the read-only planning turn | Ctrl+C to stop"))
    result = decision(text, steps, root)
    if chosen := result["endpoint"]:
        verify_endpoint_interval(repo, base_upstream=report["upstream"], endpoint=chosen, target=report["target"])
        if not any(item["commit"] == chosen for item in report["comparisons"]):
            item = endpoints.compare(repo, report, fork_paths, steps[result["step"] - 1], report["owners"])
            version = next((r["version"] for r in report["releases"] if r["commit"] == chosen), None)
            item.update(reason="model", release=version)
            report["comparisons"].append(item)
            notice("Additional preview for proposed E: " + canonical(endpoints.summary(item)))
    return dict(recommendation=result, diagnostics=root, model=binding)


def recommend(lock, args, interrupted):
    repo = GitRepository.open(lock.layout.checkout)
    settings = None
    recorded = None
    native.require_probe_cleanup(repo.layout)
    if (state_directory(repo.layout) / "state.db").exists():
        with DirectedStore(repo.layout) as store:
            batch = store.batch()
            if store.pending() or (batch and batch["next_operation"] != "done"):
                hold("DIRECTED_BATCH_EXISTS", "unresolved maintenance in this checkout",
                     "preserve the batch and use a clean clone of the wanted fork")
            require_measurement_clear_for_mutation(store, repo)
            if batch:
                recorded = store.accepted(batch["project_id"])
            if not args.evidence_only and not args.settings_source:
                settings = local_settings(store, repo)
    pins = endpoints.pin(repo, args.target, args.upstream)
    if recorded and (recorded["accepted_fork"], recorded["accepted_upstream"]) != (pins["fork"], pins["upstream"]):
        hold("DIRECTED_PAIR_INVALID", "the checkout differs from the recorded accepted pair",
             "use a fresh maintenance clone for a new product baseline")
    notice("Scanning integrated history and previewing merges in temporary object storage...")
    report, steps, rows, fork_paths = endpoints.collect(repo, pins, args.candidate, interrupted)
    payload = dict(status="evidence", comparison=report, highlights=highlights(rows, report),
                   detail="\n" + describe(report))
    if not args.evidence_only:
        if args.settings_source:
            settings = load_source(args.settings_source, repo)
        if not settings:
            settings = first_settings(repo, approve=args.yes, interrupted=interrupted)
        payload.update(advise(repo, settings, report, steps, rows, fork_paths, args, interrupted))
        result = payload["recommendation"]
        payload["status"] = "recommended" if result["endpoint"] else "blocked"
        payload["detail"] = "\n".join([
            f"E={result['endpoint']} ({result['basis']})" if result["endpoint"] else "No endpoint proposed",
            *(f"{key}: {display(result[key])}" for key in ("why", "now", "later")),
            *(f"#{e['step']} {e['commit'][:12]} {json.dumps(e['subject'])}" for e in result["sources"]),
            f"Private evidence: {payload['diagnostics']}", "Advisory only. No update started.",
        ])
    if interrupted() or endpoints.pin(repo, pins["target"], pins["upstream"]) != pins:
        hold("DIRECTED_ADVICE_STALE", "comparison cancelled or checkout changed", "recheck the fork and rerun")
    return payload
