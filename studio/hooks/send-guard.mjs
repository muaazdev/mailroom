// PreToolUse hook for the Resend MCP server (step 26 of the Mailroom Lab).
// The list-wide tools are always blocked here. Every recipient check is
// Mailroom's: this script hands the tool call to `mailroom guard` and uses its answer.
// Exit 0 = allow. Exit 2 = block (the reason on stderr is shown to Claude).
import { spawnSync } from "node:child_process";

const ALWAYS_BLOCK = new Set([
  "send-broadcast",
  "create-automation",
  "send-inbox-draft",
  "send-new-inbox-email",
]);

function block(reason) {
  process.stderr.write(`Blocked by send-guard: ${reason}\n`);
  process.exit(2);
}

function readStdin() {
  return new Promise((resolve, reject) => {
    let data = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", (chunk) => (data += chunk));
    process.stdin.on("end", () => resolve(data));
    process.stdin.on("error", reject);
  });
}

const raw = await readStdin();
let call;
try {
  call = JSON.parse(raw);
} catch {
  block("could not read the tool call, so it was stopped to be safe.");
}

const shortName = String(call?.tool_name ?? "").replace(/^mcp__resend__/, "");
if (ALWAYS_BLOCK.has(shortName)) {
  block(`${shortName} can reach whole lists of people, so it is never allowed.`);
}

const result = spawnSync("mailroom", ["guard"], { input: raw, encoding: "utf8", shell: process.platform === "win32" });
if (result.error) {
  block(`could not run Mailroom's guard (${result.error.message}). Install it: uv tool install git+https://github.com/muaazdev/mailroom@v1.1`);
}
if (result.stderr) process.stderr.write(result.stderr);
process.exit(result.status === 0 ? 0 : 2);
