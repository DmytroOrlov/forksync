// Installed outside the checkout. The caller selects a blob, never a Git
// expression, filter, working file or command. Symlinks return their link text.
import { execFileSync } from "node:child_process"
import { createHash } from "node:crypto"

export default {
  id: "forksync.source",
  async setup(ctx) {
    const root = process.env.FORKSYNC_EDIT_ROOT
    if (!root || ctx.location.project.directory !== root) return
    const pins = new Set(process.env.FORKSYNC_SOURCE_REVISIONS.split(","))
    await ctx.tool.transform(editor => editor.add({
      name: "git_source",
      description: "Read original Git blob bytes at an approved full revision and repository-relative path. For large files continue at next byte offset.",
      options: { permission: "git_source", codemode: false },
      input: {
        type: "object", required: ["revision", "path"], additionalProperties: false,
        properties: { revision: { type: "string" }, path: { type: "string" }, offset: { type: "integer", minimum: 0 } }
      },
      async execute({ revision, path, offset = 0 }) {
        if (!pins.has(revision)) throw Error("Revision outside approved history")
        if (typeof path !== "string" || path.includes("\0") || path.split("/").some(part => !part || part === "." || part === ".."))
          throw Error("Use a repository-relative Git path")
        let blob
        try {
          blob = execFileSync("/usr/bin/git", ["--no-replace-objects", "-C", root, "cat-file", "blob", revision + ":" + path],
            { timeout: 5000, killSignal: "SIGKILL", maxBuffer: 16 * 1024 * 1024, stdio: ["ignore", "pipe", "ignore"] })
        } catch {
          throw Error("Blob unavailable or exceeds the historical read limit")
        }
        if (!Number.isSafeInteger(offset) || offset < 0 || offset > blob.length) throw Error("Invalid byte offset")
        let end = Math.min(blob.length, offset + 12000)
        // Keep a UTF-8 character intact at a page boundary. Encode binary
        // pages losslessly, including reads starting inside a character.
        while (end > offset && (blob[end] & 0xc0) === 0x80) end--
        if (end === offset) end = Math.min(blob.length, offset + 12000)
        const page = blob.subarray(offset, end)
        const encoding = Buffer.from(page.toString()).equals(page) ? "utf8" : "base64"
        return { content: JSON.stringify({ revision, path, offset, bytes: blob.length,
          sha256: createHash("sha256").update(blob).digest("hex"), next: end < blob.length ? end : undefined,
          encoding, data: page.toString(encoding) }) }
      }
    }))
  }
}
