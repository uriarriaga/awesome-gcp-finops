# Awesome GCP FinOps

<!-- AUTO-GENERATED from data/catalog.yaml by scripts/generate_readme.py. Do not edit manually. -->

A curated, structured directory of public GitHub repositories for managing **Google Cloud Platform (GCP)** infrastructure the **FinOps** way.

Repositories are organized strictly across the **three official phases** of the [FinOps Foundation Framework](https://www.finops.org/framework/phases/): **Inform**, **Optimize**, and **Operate**.

![Total Repos](https://img.shields.io/badge/Repos-5-4285F4?style=flat-square) ![Inform](https://img.shields.io/badge/Inform-3-0F9D58?style=flat-square) ![Optimize](https://img.shields.io/badge/Optimize-0-F4B400?style=flat-square) ![Operate](https://img.shields.io/badge/Operate-2-DB4437?style=flat-square)

> **Proof of Concept (PoC):** This initial release indexes public GCP FinOps repositories maintained by [@uriarriaga](https://github.com/uriarriaga). External and community GCP FinOps repositories will be added next.

## Table of Contents

- [Inform](#inform)
- [Optimize](#optimize)
- [Operate](#operate)
- [Taxonomy & Classification](#taxonomy--classification)
- [Contributing](#contributing)

## Inform

Visibility, cost allocation, budgets, forecasting, and reporting.

| Repository | Description | Secondary Phase | GCP Services | Stack | Tier |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [FinOps-GCP-budgets](https://github.com/uriarriaga/FinOps-GCP-budgets) | Generate trackable Terraform GCP billing budgets from BigQuery detailed billing exports using Python or Go. | Operate | Cloud Billing, BigQuery | Python, Go, HCL, SQL | P1 Fast-Track |
| [gcp-billing-budgets-toolkit](https://github.com/uriarriaga/gcp-billing-budgets-toolkit) | Production-ready toolkit for deploying and right-sizing Google Cloud Billing Budgets across top-spending projects and 50 First-Party (1P) GCP services while isolating Third-Party (3P) Cloud Marketplace charges. | Operate | Cloud Billing, BigQuery, Pub/Sub | HCL, Shell, SQL | P2 Standard |
| [gcp-consumption-dashbord](https://github.com/uriarriaga/gcp-consumption-dashbord) | Turnkey toolkit that transforms Google Cloud Billing Export (BigQuery) into a curated AI / GenAI consumption and cost dashboard in Looker Studio via the vw_ai_consumption_master view. | — | Cloud Billing, BigQuery, Vertex AI, Looker Studio | Shell, Python, SQL | P2 Standard |

## Optimize

Waste reduction, right-sizing, rate optimization, and usage efficiency.

_No active repositories listed yet._

## Operate

Governance, policy-as-code, billing lifecycle automation, and continuous operations.

| Repository | Description | Secondary Phase | GCP Services | Stack | Tier |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [change_billing_account](https://github.com/uriarriaga/change_billing_account) | Utility scripts to list GCP organization projects and migrate or update their linked Cloud Billing account. | — | Cloud Billing, Cloud Resource Manager | Shell, Python | Defer |
| [gcp-org-label-enforcer](https://github.com/uriarriaga/gcp-org-label-enforcer) | Inspects Google Cloud Asset Inventory to discover resources and generates and enforces Custom Organization Policies (CuOP) requiring labels across compatible GCP services. | Inform | Cloud Asset Inventory, Organization Policy, Pub/Sub, Cloud Storage, Compute Engine, Dataproc, GKE | Python | P2 Standard |

## Taxonomy & Classification

See [docs/taxonomy.md](docs/taxonomy.md) for how repositories are assigned a `primary_phase`, optional `secondary_phases`, and status labels.

## Contributing

All entries live in [`data/catalog.yaml`](data/catalog.yaml). To propose a repository or update an entry, read [CONTRIBUTING.md](CONTRIBUTING.md) or open a submission using the GitHub Issue template.

### Local Validation

```bash
pip install -r requirements.txt
python scripts/validate_catalog.py
python scripts/generate_readme.py
```

## License

This project is licensed under the [MIT License](LICENSE).
