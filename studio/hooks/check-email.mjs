// PostToolUse hook for Write and Edit (step 26 of the Mailroom Lab).
// When the file just written is an email under campaigns/, Mailroom checks it.
// Problems go to stderr with exit 2, so Claude sees them the moment the file is saved.
import { spawnSync } from "node:child_process";
import path from "node:path";

let raw = "";
process.stdin.setEncoding("utf8");
for await (const chunk of process.stdin) raw += chunk;

let call;
try {
  call = JSON.parse(raw);
} catch {
  process.exit(0); // not ours to judge
}

const filePath = String(call?.tool_input?.file_path ?? "");
const projectDir = process.env.CLAUDE_PROJECT_DIR ?? process.cwd();
const relative = path.relative(projectDir, path.resolve(projectDir, filePath)).split(path.sep).join("/");

// An email is a Markdown file in an emails/ folder anywhere under campaigns/
// (campaigns/<name>/emails/ and campaigns/<name>/groups/<group>/emails/).
const isEmail = /^campaigns\/.+\/emails\/[^/]+\.md$/.test(relative);
if (!isEmail) process.exit(0);

const result = spawnSync("mailroom", ["check", filePath], { encoding: "utf8", shell: process.platform === "win32" });
if (result.error) {
  process.stderr.write(`Mailroom is not installed, so ${relative} was not checked: uv tool install git+https://github.com/muaazdev/mailroom@v1.1\n`);
  process.exit(2);
}
if (result.status !== 0) {
  process.stderr.write(`Mailroom found problems in ${relative}:\n${result.stdout}${result.stderr}`);
  process.stderr.write("Fix them, or stop and ask the user before keeping the email as it is.\n");
  process.exit(2);
}
process.exit(0);
