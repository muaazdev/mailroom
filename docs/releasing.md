# Releasing Mailroom

A release is a tag on main plus notes. Run these yourself, on an up-to-date main
(`git switch main && git pull`), when the checks on main are green.

| When | Tag | Notes |
|---|---|---|
| After PRs #1–#6 are merged, **before** merging #7 | `v1.0` | `docs/releases/v1.0.md` |
| After #7 (bad issue-02), #8 (revert) and #9 (https rule) | `v1.0.1` | `docs/releases/v1.0.1.md` |
| After #10 (the guard) | `v1.1` | `docs/releases/v1.1.md` |

```bash
gh release create v1.0 --target main --title "Mailroom v1.0" --notes-file docs/releases/v1.0.md
```

Step 26 installs Mailroom from a tag: `uv tool install git+https://github.com/muaazdev/mailroom@v1.1`.
