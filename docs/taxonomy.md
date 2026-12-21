# FinOps Classification Taxonomy

This catalog classifies Google Cloud (GCP) FinOps repositories strictly according to the **three official phases** of the [FinOps Foundation Framework](https://www.finops.org/framework/phases/):

| Phase | Purpose | Typical GCP Repository Focus |
| :--- | :--- | :--- |
| **Inform** | Visibility, allocation, benchmarking, budgeting, and forecasting. | Cloud Billing BigQuery exports, Looker Studio / BI dashboards, budget alerting, showback/chargeback views, anomaly detection. |
| **Optimize** | Reducing waste, right-sizing workloads, and optimizing rates/architecture. | Log ingestion reduction, idle resource cleanup, Compute/GKE right-sizing, Committed Use Discount (CUD) analysis, storage lifecycle optimization. |
| **Operate** | Continuous governance, policy-as-code, automation, and operationalizing FinOps. | Custom Organization Policies (CuOP) for labeling, billing account lifecycle automation, CI/CD cost gates, Terraform guardrails, automated remediation. |

## Primary vs. Secondary Phases

Many real-world FinOps repositories span more than one phase:

- **`primary_phase`** — The main problem the repository solves. Every repository appears under its `primary_phase` section in the catalog `README.md`.
- **`secondary_phases`** — Optional additional phases the repository supports (e.g., a budget toolkit is primarily **Inform**, with **Operate** capabilities via Terraform automation and alert playbooks).

## Status Values

| Status | Meaning |
| :--- | :--- |
| `active` | Contains usable code, Terraform modules, scripts, or documentation. |
| `wip` | Placeholder or early work-in-progress repository. |
| `archived` | No longer actively maintained or archived on GitHub. |
