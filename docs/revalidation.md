# Repository Re-Validation Process

When a tracked repository is updated (e.g., `LICENSE` added, `README.md` improved, CI added, new release published), it should be **re-scored** so `reports/audit_queue.md` and `reports/score_history.csv` reflect the improvements.

## 1. Repo-Owner Self-Service *(Recommended)*

The **repository owner** initiates re-validation:

1. Open the [**Request Repo Re-Validation** issue form](https://github.com/uriarriaga/awesome-gcp-finops/issues/new?template=request-rescore.yml).
2. Enter the exact GitHub repository URL (must already be in `data/candidates.yaml`).
3. Summarize what changed and confirm the updates are pushed to the default branch.
4. Submit the issue.

### What Happens Automatically
The [`Re-score on Request`](../.github/workflows/rescore-on-issue.yml) workflow will:
1. Verify that the issue author is either the **repository owner** or the **catalog maintainer** (`@uriarriaga`).
2. Re-score **only that repository** using `python scripts/score_repos.py --only <url>`.
3. Update `reports/audit_queue.md` and `reports/audit_queue.json`, and append a new row to `reports/score_history.csv`.
4. Comment on the issue with the **before → after score & tier**, then close the issue.

## 2. Manual Run (Maintainer / Testing)

From GitHub Actions UI or CLI:

```bash
gh workflow run rescore-on-issue.yml \
  --repo uriarriaga/awesome-gcp-finops \
  -f repo_url="https://github.com/uriarriaga/FinOps-GCP-budgets"
```

Or locally (with Python + `PyYAML` installed):

```bash
python scripts/score_repos.py --only https://github.com/uriarriaga/FinOps-GCP-budgets
```

## 3. Automatic Weekly Refresh

Even without a request, [`Score Candidates`](../.github/workflows/score-candidates.yml) runs automatically every **Monday at 06:00 UTC** to keep all tracked candidates fresh.
