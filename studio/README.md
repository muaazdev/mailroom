# Step 26: Mailroom guards the Email Studio

Do this after `v1.1` is released (docs/releasing.md), in your `my-email-studio` folder.

1. Install Mailroom from the release:
   ```bash
   uv tool install git+https://github.com/muaazdev/mailroom@v1.1
   mailroom --help
   ```
2. Copy the two hooks into the studio:
   - `studio/hooks/send-guard.mjs` → `my-email-studio/.claude/hooks/send-guard.mjs` (replaces the old one: the recipient rule now lives in Mailroom)
   - `studio/hooks/check-email.mjs` → `my-email-studio/.claude/hooks/check-email.mjs`
3. Merge `studio/settings.hooks.json` into `my-email-studio/.claude/settings.json`: keep the existing PreToolUse entry, add the PostToolUse one. Leave the other keys (plugins, marketplaces) as they are.
4. In the studio's CLAUDE.md, rule 2 becomes:
   > **Never send email to real people.** Practice sends go only to `@example.com` and `@resend.dev` addresses, and Mailroom's guard decides. Fixed rules are checked by Mailroom. Claude handles the judgment.

   This drops the `MY_EMAIL` exception the old guard had: Mailroom's rule has no personal-address exception.
5. Commit in the studio, start a new session so the hooks load, and ask for an email with the subject
   "Your first Steep Club box ships Monday, and it is lovely" (56 characters). Insist on it. Mailroom's hook reports
   `Subject: too long, 56 characters (limit 50).` the moment the file is saved, and Claude has to stop and ask you.

The studio's emails are checked with the same rules as Mailroom's issues (docs/email-rules.md), so drafts
with a missing footer or `[CHECK: ...]` notes and two links will be flagged too: that is the point.
