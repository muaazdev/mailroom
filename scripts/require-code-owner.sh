#!/usr/bin/env bash
# Step 23: risky files need a code owner's approval. Run after CODEOWNERS is merged
# and your classmate is a collaborator:  bash scripts/require-code-owner.sh
set -euo pipefail
repo="${1:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
gh api -X PUT "repos/$repo/branches/main/protection" --input - <<'JSON'
{
  "required_status_checks": { "strict": true, "contexts": ["checks"] },
  "enforce_admins": false,
  "required_pull_request_reviews": {
    "required_approving_review_count": 1,
    "require_code_owner_reviews": true
  },
  "restrictions": null
}
JSON
echo "main now needs one approval, from a code owner, for files listed in .github/CODEOWNERS."
