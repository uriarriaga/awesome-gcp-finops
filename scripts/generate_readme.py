#!/usr/bin/env python3
"""Generate README.md from data/catalog.yaml."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data" / "catalog.yaml"
AUDIT_QUEUE_PATH = ROOT / "reports" / "audit_queue.json"
README_PATH = ROOT / "README.md"

PHASES = [
    (
        "inform",
        "Inform",
        "Visibility, cost allocation, budgets, forecasting, and reporting.",
    ),
    (
        "optimize",
        "Optimize",
        "Waste reduction, right-sizing, rate optimization, and usage efficiency.",
    ),
    (
        "operate",
        "Operate",
        "Governance, policy-as-code, billing lifecycle automation, and continuous operations.",
    ),
]

def load_tier_map() -> dict[str, str]:
    """Load latest pre-audit tiers keyed by normalized GitHub URL."""
    if not AUDIT_QUEUE_PATH.exists():
        return {}
    try:
        payload = json.loads(AUDIT_QUEUE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return {
        item["url"].rstrip("/").lower(): item["tier"]
        for item in payload.get("results", [])
        if item.get("url") and item.get("tier")
    }


def format_list(values: list[str] | None, fallback: str = "—") -> str:
    if not values:
        return fallback
    return ", ".join(values)


def render_phase_table(entries: list[dict], tier_map: dict[str, str]) -> str:
    if not entries:
        return "_No active repositories listed yet._\n"

    lines = [
        "| Repository | Description | Secondary Phase | GCP Services | Stack | Tier |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for repo in sorted(entries, key=lambda r: r["name"].lower()):
        name_link = f"[{repo['name']}]({repo['url']})"
        desc = " ".join(repo["description"].split())
        secondary = format_list([p.capitalize() for p in repo.get("secondary_phases") or []])
        services = format_list(repo.get("gcp_services") or [])
        stack = format_list(repo.get("languages") or [])
        norm_url = repo["url"].rstrip("/").lower()
        tier = tier_map.get(norm_url) or repo.get("tier") or "—"
        lines.append(f"| {name_link} | {desc} | {secondary} | {services} | {stack} | {tier} |")

    return "\n".join(lines) + "\n"


def render_readme(data: dict, tier_map: dict[str, str]) -> str:
    repos = [r for r in data["repositories"] if r.get("status") == "active"]
    grouped: dict[str, list[dict]] = {key: [] for key, _, _ in PHASES}
    for repo in repos:
        grouped[repo["primary_phase"]].append(repo)

    total = len(repos)
    inform_count = len(grouped["inform"])
    optimize_count = len(grouped["optimize"])
    operate_count = len(grouped["operate"])

    parts = [
        "# Awesome GCP FinOps",
        "",
        "<!-- AUTO-GENERATED from data/catalog.yaml by scripts/generate_readme.py. Do not edit manually. -->",
        "",
        "A curated, structured directory of public GitHub repositories for managing **Google Cloud Platform (GCP)** infrastructure the **FinOps** way.",
        "",
        "Repositories are organized strictly across the **three official phases** of the [FinOps Foundation Framework](https://www.finops.org/framework/phases/): **Inform**, **Optimize**, and **Operate**.",
        "",
        f"![Total Repos](https://img.shields.io/badge/Repos-{total}-4285F4?style=flat-square) "
        f"![Inform](https://img.shields.io/badge/Inform-{inform_count}-0F9D58?style=flat-square) "
        f"![Optimize](https://img.shields.io/badge/Optimize-{optimize_count}-F4B400?style=flat-square) "
        f"![Operate](https://img.shields.io/badge/Operate-{operate_count}-DB4437?style=flat-square)",
        "",
        "> **Proof of Concept (PoC):** This initial release indexes public GCP FinOps repositories maintained by [@uriarriaga](https://github.com/uriarriaga). External and community GCP FinOps repositories will be added next.",
        "",
        "## Table of Contents",
        "",
        "- [Inform](#inform)",
        "- [Optimize](#optimize)",
        "- [Operate](#operate)",
        "- [Taxonomy & Classification](#taxonomy--classification)",
        "- [Contributing](#contributing)",
        "",
    ]

    for key, title, subtitle in PHASES:
        parts.extend(
            [
                f"## {title}",
                "",
                subtitle,
                "",
                render_phase_table(grouped[key], tier_map).rstrip("\n"),
                "",
            ]
        )

    parts.extend(
        [
            "## Taxonomy & Classification",
            "",
            "See [docs/taxonomy.md](docs/taxonomy.md) for how repositories are assigned a `primary_phase`, optional `secondary_phases`, and status labels.",
            "",
            "## Contributing",
            "",
            "All entries live in [`data/catalog.yaml`](data/catalog.yaml). To propose a repository or update an entry, read [CONTRIBUTING.md](CONTRIBUTING.md) or open a submission using the GitHub Issue template.",
            "",
            "### Local Validation",
            "",
            "```bash",
            "pip install -r requirements.txt",
            "python scripts/validate_catalog.py",
            "python scripts/generate_readme.py",
            "```",
            "",
            "## License",
            "",
            "This project is licensed under the [MIT License](LICENSE).",
            "",
        ]
    )

    return "\n".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate README.md from data/catalog.yaml")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify README.md is up to date without overwriting it.",
    )
    args = parser.parse_args()

    data = yaml.safe_load(CATALOG_PATH.read_text(encoding="utf-8"))
    tier_map = load_tier_map()
    rendered = render_readme(data, tier_map)

    if args.check:
        if not README_PATH.exists():
            print("README.md does not exist. Run python scripts/generate_readme.py.", file=sys.stderr)
            return 1
        current = README_PATH.read_text(encoding="utf-8")
        if current != rendered:
            print(
                "README.md is out of date with data/catalog.yaml. Run python scripts/generate_readme.py.",
                file=sys.stderr,
            )
            return 1
        print("README.md is up to date with data/catalog.yaml.")
        return 0

    README_PATH.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Generated {README_PATH.name} from {CATALOG_PATH.relative_to(ROOT)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
