#!/usr/bin/env python3
"""Validate data/catalog.yaml schema, phase enums, URLs, and uniqueness."""

from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

VALID_PHASES = {"inform", "optimize", "operate"}
VALID_STATUSES = {"active"}
VALID_TIERS = {"P1 Fast-Track", "P2 Standard", "P3 Watchlist", "Defer"}
REQUIRED_FIELDS = {
    "name",
    "url",
    "owner",
    "description",
    "primary_phase",
    "status",
}
LIST_FIELDS = {
    "secondary_phases",
    "capabilities",
    "gcp_services",
    "languages",
    "tags",
}

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data" / "catalog.yaml"


def is_valid_github_url(value: str) -> bool:
    parsed = urlparse(value)
    return (
        parsed.scheme == "https"
        and parsed.netloc in {"github.com", "www.github.com"}
        and len([part for part in parsed.path.split("/") if part]) >= 2
    )


def validate_catalog(path: Path = CATALOG_PATH) -> list[str]:
    errors: list[str] = []

    if not path.exists():
        return [f"Catalog file not found: {path}"]

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"Invalid YAML in {path}: {exc}"]

    if not isinstance(data, dict) or not isinstance(data.get("repositories"), list):
        return ["Top-level key 'repositories' must be a list."]

    repos = data["repositories"]
    seen_urls: set[str] = set()
    seen_slugs: set[str] = set()

    for idx, entry in enumerate(repos, start=1):
        prefix = f"Entry #{idx}"
        if not isinstance(entry, dict):
            errors.append(f"{prefix}: must be a mapping.")
            continue

        name = entry.get("name", "<unknown>")
        prefix = f"Entry #{idx} ({name})"

        missing = REQUIRED_FIELDS - entry.keys()
        if missing:
            errors.append(f"{prefix}: missing required fields: {sorted(missing)}")

        for field in ("name", "url", "owner", "description", "primary_phase", "status"):
            val = entry.get(field)
            if val is not None and (not isinstance(val, str) or not val.strip()):
                errors.append(f"{prefix}: '{field}' must be a non-empty string.")

        url = entry.get("url")
        if isinstance(url, str) and url.strip():
            normalized_url = url.rstrip("/").lower()
            if not is_valid_github_url(url):
                errors.append(f"{prefix}: 'url' must be a valid https://github.com/owner/repo URL.")
            if normalized_url in seen_urls:
                errors.append(f"{prefix}: duplicate URL '{url}'.")
            seen_urls.add(normalized_url)

        owner = entry.get("owner")
        if isinstance(owner, str) and isinstance(name, str):
            slug = f"{owner}/{name}".lower()
            if slug in seen_slugs:
                errors.append(f"{prefix}: duplicate owner/name '{owner}/{name}'.")
            seen_slugs.add(slug)

        primary = entry.get("primary_phase")
        if isinstance(primary, str) and primary not in VALID_PHASES:
            errors.append(
                f"{prefix}: invalid primary_phase '{primary}'. Must be one of {sorted(VALID_PHASES)}."
            )

        status = entry.get("status")
        if isinstance(status, str) and status not in VALID_STATUSES:
            errors.append(
                f"{prefix}: invalid status '{status}'. Only active repositories are allowed in catalog.yaml."
            )

        tier = entry.get("tier")
        if tier is not None and tier not in VALID_TIERS:
            errors.append(
                f"{prefix}: invalid tier '{tier}'. Must be one of {sorted(VALID_TIERS)}."
            )

        for field in LIST_FIELDS:
            val = entry.get(field)
            if val is None:
                continue
            if not isinstance(val, list) or not all(isinstance(i, str) and i.strip() for i in val):
                errors.append(f"{prefix}: '{field}' must be a list of non-empty strings.")

        secondary = entry.get("secondary_phases") or []
        if isinstance(secondary, list):
            for phase in secondary:
                if phase not in VALID_PHASES:
                    errors.append(
                        f"{prefix}: invalid secondary_phase '{phase}'. Must be one of {sorted(VALID_PHASES)}."
                    )
                if phase == primary:
                    errors.append(
                        f"{prefix}: secondary_phases must not repeat primary_phase '{primary}'."
                    )

    return errors


def main() -> int:
    errors = validate_catalog()
    if errors:
        print("Catalog validation FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    data = yaml.safe_load(CATALOG_PATH.read_text(encoding="utf-8"))
    count = len(data["repositories"])
    print(f"Catalog validation PASSED ({count} repositories verified).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
