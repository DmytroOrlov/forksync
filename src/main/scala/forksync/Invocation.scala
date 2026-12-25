package forksync

import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, Path, StandardOpenOption}
import java.nio.file.attribute.PosixFilePermissions
import java.util.Base64
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

private[forksync] object Invocation:
  val locator = ImplementAuthority.locator
  val statePath = locator + "/batch-state.json"
  def prompt(p: DraftPlan, d: Provisional): String =
    val fence = "```"
    s"""${p.runtime.get.instruction}
## Controller invocation
Batch: ${p.id}  Role: implement  Purpose: implement
Current checkpoint: ${d.commit} (tree ${d.merge.tree})
Batch state: $statePath
Use the frozen documents and Git evidence there. changes.patch supplies Git diffs with expanded source context. The shell and complete validation are unavailable. Inspect the ordered reference changes and their new owners, including clean merges. Preserve legitimate upstream changes.
One engineering turn only. No Git mutations, controller changes, subagents or complete validation. F0 measurement deferred, exit unknown. Final exit must be zero.
No open findings. Use [] for findings_addressed. Only keepers and seams may appear in knowledge_proposals, with nonblank text values. At readiness use owners for unresolved series assignments. Explain any transfer.
Choose status ready_for_acceptance, continue or hold. List concrete remaining_obligations for continue, blockers for hold, neither for readiness.
End with one JSON object in one text part. Use a JSON fence, the object alone, or a blank line between prose and the object. No following text. Example of a blocked result (forksync-text/2), replace with your actual decision.
${fence}json
{"schema_version":"forksync-implement-result/1","status":"hold","summary":"A required check could not run.","remaining_obligations":[],"findings_addressed":[],"blockers":["The required test environment is unavailable."],"knowledge_proposals":{}}
$fence
"""

  def write(path: Path, bytes: Array[Byte]): Unit =
    Files.createFile(path, PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")))
    Files.write(path, bytes, StandardOpenOption.WRITE, StandardOpenOption.SYNC)

  def preflight(root: Path): Unit =
    val parent = root.resolve("node_modules")
    if exists(parent) then directory(parent)
    if exists(root.resolve(locator)) then unsafe("preserve the existing node_modules/.forksync-inputs directory. Use a fresh clone")

/** Publish only evidence for this invocation. The private runtime, SQLite
  * journal and any other sessions are never inputs to the model.
  */
private[forksync] final class Invocation(repo: Checkout, p: DraftPlan, d: Provisional):
  import Invocation.*
  val root: Path = repo.root.resolve(locator)
  val privateRoot: Path = repo.journal.resolve(p.id)
  private val runtime = p.runtime.get
  private val docs = p.inputs.map(i => i.path -> (locator + "/" + Path.of(i.path).getFileName)).toMap
  private def bytes(s: String) = s.getBytes(UTF_8)

  private def state = Obj(
    "schema_version" -> Num(1), "repository" -> Str(p.checkout),
    "U0" -> Str(p.base), "F0" -> Str(p.fork), "E" -> Str(p.endpoint), "T" -> Str(p.endpoint),
    "current_checkpoint" -> Str(d.commit), "allow_inherited_preexisting" -> Bool(false),
    "draft" -> Obj("commit" -> Str(d.commit), "tree" -> Str(d.merge.tree), "clean" -> Bool(d.merge.clean),
      "conflicted_paths" -> Arr(d.merge.paths.map(MergeEvidence.display)*)),
    "batch_id" -> Str(p.id), "role" -> Str("implement"), "review_purpose" -> Null,
    "checkout" -> Str(p.checkout), "work_branch" -> Str(p.work), "destination_branch" -> Str(p.destination),
    "accepted_upstream" -> Str(p.base), "accepted_fork" -> Str(p.fork), "endpoint" -> Str(p.endpoint),
    "ultimate_target" -> Str(p.endpoint), "current_commit" -> Str(d.commit), "current_tree" -> Str(d.merge.tree),
    "reference_series" -> Arr(p.history.ids.map(Str(_))*), "history" -> Str(locator + "/history.json"),
    "git_evidence" -> Obj("patch" -> Str(locator + "/changes.patch"), "merge" -> d.merge.fields,
      "stages" -> Arr(d.merge.paths.map { path =>
        val available = d.merge.stages.filter(_.path == path)
        Obj("path" -> MergeEvidence.display(path), "missing" -> Arr((1 to 3).filterNot(n => available.exists(_.stage == n)).map(Num(_))*))
      }*)), "f0_qualification" -> p.qualification, "frozen_inputs" -> Obj(docs.toList.map((k,v) => k -> Str(v))*),
    "contract" -> Str(docs("docs/fork/contract.md")), "keepers" -> Str(docs("docs/fork/keepers.md")),
    "seams" -> Str(docs("docs/fork/seams.md")), "constitution" -> Str(docs(".specify/memory/constitution.md")),
    "repository_instructions" -> docs.get("AGENTS.md").map(Str(_)).getOrElse(Null),
    "knowledge_paths" -> Obj("keepers" -> Str("docs/fork/keepers.md"), "seams" -> Str("docs/fork/seams.md")),
    "validation_authority" -> Str(docs("docs/fork/validation.md")), "validation_recipe" -> runtime.validation,
    "original_recipe" -> p.input("script/n.py").fields.updated("path" -> Str(docs("script/n.py")), "baseline" -> Str(p.fork)),
    "runtime" -> Obj("executable_sha256" -> Str(runtime.sha256), "implement" -> runtime.binding),
    "protected_paths" -> Arr(ImplementAuthority.protectedPaths.map(Str(_))*),
    "limits" -> runtime.fields.obj("limits"), "open_findings" -> Arr(), "remaining_obligations" -> Arr(),
    "previous_owners" -> Obj.empty, "previous_owners_sha256" -> Str(identityHash(Obj.empty)), "proposals" -> Null, "latest_validation" -> Null)

  private val files = p.inputs.map(i => Path.of(i.path).getFileName.toString -> Base64.getDecoder.decode(i.content)).toMap ++
    Map("batch-state.json" -> bytes(render(state)), "history.json" -> bytes("""{"turns":[],"focused_commands":[]}"""))
  def hash(patch: Array[Byte]): String = identityHash(Obj((files + ("changes.patch" -> patch)).toList.map((k,v) => k -> Str(digest(v)))*))

  def publish(patch: Array[Byte], t: EngineeringTurn): List[String] =
    preflight(repo.root)
    if t.inputsHash != hash(patch) then reject("DIRECTED_EVIDENCE_CHANGED", "invocation differs from approved inputs")
    mkdir(root.getParent)
    Files.createDirectory(root, PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rwx------")))
    for (name, data) <- files + ("changes.patch" -> patch) do write(root.resolve(name), data)
    keys

  private def keys =
    directory(root.getParent)
    directory(root)
    val paths = children(root).sortBy(_.getFileName.toString)
    if paths.map(_.getFileName.toString).toSet != files.keySet + "changes.patch" then unsafe("unexpected files at the protected state locator")
    val owner = Files.getOwner(repo.journal)
    for path <- root.getParent :: root :: paths do
      if path != root && path != root.getParent then regular(path)
      if Files.getOwner(path) != owner then unsafe("state locator ownership changed")
    (root.getParent :: root :: paths).map(key)

  def verify(t: EngineeringTurn): Unit =
    if t.locatorKeys != keys || files.exists((n, b) => !Files.readAllBytes(root.resolve(n)).sameElements(b)) ||
        hash(Files.readAllBytes(root.resolve("changes.patch"))) != t.inputsHash then
      reject("DIRECTED_EVIDENCE_CHANGED", "protected invocation files changed. Preserve the checkout")
