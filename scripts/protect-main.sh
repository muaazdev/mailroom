#!/usr/bin/env bash
# Step 21: protect main. A pull request and the passing "checks" job are required before a merge.
# Run once, yourself, after the checks workflow has run at least once:  bash scripts/protect-main.sh
set -euo pipefail
repo="${1:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
gh api -X PUT "repos/$repo/branches/main/protection" --input - <<'JSON'
{
  "required_status_checks": { "strict": true, "contexts": ["checks"] },
  "enforce_admins": false,
  "required_pull_request_reviews": { "required_approving_review_count": 0 },
  "restrictions": null
}
JSON
echo "main is protected in $repo: a pull request and a green 'checks' run are required."
