# Contributing to Awesome GCP FinOps

Thank you for helping build a central, practical directory of Google Cloud FinOps repositories!

## Inclusion Criteria

A submitted repository should:

1. Be **public** and hosted on GitHub.
2. Directly help teams manage **Google Cloud Platform (GCP)** costs, billing, optimization, or governance in a FinOps context.
3. Map cleanly to at least one of the **3 official FinOps Framework phases**: `inform`, `optimize`, or `operate` (see [docs/taxonomy.md](docs/taxonomy.md)).

## How to Submit a Repository

### Option 1: Open a GitHub Issue
Use the **Submit a FinOps Repo** issue template in the Issues tab and provide the requested metadata.

### Option 2: Open a Pull Request
1. Fork this repository and create a branch.
2. Add your entry to [`data/catalog.yaml`](data/catalog.yaml).
3. Run validation and regenerate `README.md`:
   ```bash
   pip install -r requirements.txt
   python scripts/validate_catalog.py
   python scripts/generate_readme.py
   ```
4. Commit both `data/catalog.yaml` and the updated `README.md`, then open a Pull Request.
