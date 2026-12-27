// Loaded only by the leased server, outside the editable sources. OpenCode
// prepares the whole operation before asking permission, including the path
// and kind of each file. No patch syntax or display diff is interpreted here.
import fs from "node:fs"
import path from "node:path"
import { createHash } from "node:crypto"

const sha = bytes => createHash("sha256").update(bytes).digest("hex")
const log = path.resolve("edit-intents")
const key = (session, message, call) => JSON.stringify([session, message, call])

function append(data, flag) {
  const line = JSON.stringify(data)
  const fd = fs.openSync(log, flag, 0o600)
  try {
    fs.writeFileSync(fd, line + "\n")
    fs.fsyncSync(fd)
  } finally {
    fs.closeSync(fd)
  }
  return sha(line)
}

// This is the exact ls-files --stage -z snapshot already frozen by ForkSync.
// Check the Git object on first touch and the previous receipt thereafter.
function startingFiles(data) {
  const files = new Map()
  for (const entry of data.toString("utf8").split("\0")) {
    if (!entry) continue
    const tab = entry.indexOf("\t")
    const [mode, oid, stage] = entry.slice(0, tab).split(" ")
    if (tab < 0 || stage !== "0") throw Error("Unmerged index")
    files.set(entry.slice(tab + 1), { mode, oid })
  }
  return files
}

function observe(root, name, expected) {
  const parts = name.split("/")
  if (!parts.every(p => p && p !== "." && p !== ".." && ![".git","node_modules"].includes(p.toLowerCase())))
    throw Error("Use a regular checkout-relative path outside protected directories.")
  let file = root
  for (const part of parts) {
    file = path.join(file, part)
    const stat = fs.lstatSync(file, { throwIfNoEntry: false })
    if (!stat) {
      if (expected && expected.mode !== "deleted") return
      return { path: name, mode: "deleted", sha256: "" }
    }
    if (stat.isSymbolicLink()) throw Error("Links cannot be edited.")
  }
  const stat = fs.lstatSync(file)
  if (!stat.isFile() || stat.nlink !== 1 || fs.realpathSync.native(file) !== file)
    throw Error("Use the exact name of a regular unlinked file.")
  const mode = stat.mode & 0o100 ? "100755" : "100644"
  const bytes = fs.readFileSync(file)
  const sha256 = sha(bytes)
  if (expected) {
    if (expected.mode !== mode) return
    if (expected.oid) {
      const hash = createHash(expected.oid.length === 40 ? "sha1" : "sha256")
      if (hash.update("blob " + bytes.length + "\0").update(bytes).digest("hex") !== expected.oid) return
    } else if (expected.sha256 !== sha256) return
  }
  return { path: name, mode, sha256 }
}

export default {
  id: "forksync.edit",
  async setup(ctx) {
    const root = process.env.FORKSYNC_EDIT_ROOT
    if (!root || ctx.location.project.directory !== root) return
    const index = fs.readFileSync(path.resolve("edit-index"))
    const expected = startingFiles(index)
    const active = new Map()
    let blocked = false
    await ctx.permission.hook("evaluate", event => {
      if (event.action !== "edit" || event.effect !== "allow") return
      const deny = reason => {
        event.effect = "deny"
        event.message = reason + " No files in this call were changed." + (blocked ? "" : " Correct the call and retry.")
      }
      if (blocked) return deny("Unverified edit. Preserve all files and report a blocker.")
      const { source, resources, sessionID } = event
      const files = event.metadata?.files
      if (source?.type !== "tool" || !files?.length)
        return deny("No unambiguous change was prepared. Read the file and use unique context.")
      const id = key(sessionID, source.messageID, source.id)
      if (active.has(id) || files.length !== resources.length ||
          files.some((f,i) => f.file !== resources[i]) || new Set(resources).size !== resources.length)
        return deny("Use one operation per path. Split moves into explicit creation and deletion.")
      if ([...active.values()].some(entry => entry.resources.some(name => resources.includes(name))))
        return deny("Wait for the other edit to complete.")
      let before
      try {
        before = resources.map(name => observe(root, name, expected.get(name) ?? { mode: "deleted" }))
      } catch (error) {
        return deny(error.message)
      }
      if (before.some(file => !file)) {
        blocked = true
        deny("Unexpected work. Preserve all files and report a blocker.")
        append({ unexpected: resources }, "a")
        return
      }
      for (const [i, { path, mode }] of before.entries()) {
        const kind = files[i].status
        if (kind === "added" && mode !== "deleted")
          return deny("Use Update File for existing path " + path + ".")
        if (kind !== "added" && (mode === "deleted" || !["modified","deleted"].includes(kind)))
          return deny("Check the existing path and operation for " + path + ".")
      }
      try {
        const hash = append({ session: sessionID, message: source.messageID, call: source.id,
          before, kinds: files.map(f => f.status) }, "a")
        active.set(id, { resources, hash })
      } catch {
        blocked = true
        deny("Could not retain edit evidence. Report a blocker.")
      }
    })
    await ctx.tool.hook("execute.after", event => {
      const id = key(event.sessionID, event.messageID, event.id)
      const pending = active.get(id)
      if (!pending) return
      if (event.status !== "completed") {
        blocked = true
        return
      }
      const after = pending.resources.map(name => observe(root, name))
      // Native export binds this result to its actual input, assistant and call.
      event.result.metadata = { ...event.result.metadata, forksync: { intent: pending.hash, after } }
      for (const file of after) expected.set(file.path, file)
      active.delete(id)
    })
    append({ pid: process.pid, root, index: sha(index) }, "wx")
  },
}
