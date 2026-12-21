#!/usr/bin/env python3
"""Score candidate GitHub repositories before human audit.

Reads data/candidates.yaml and config/scoring_weights.yaml, fetches live
signals from the GitHub REST API, computes a 0-100 score with red-flag
penalties, and writes reports/audit_queue.md and reports/audit_queue.json.
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import math
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "scoring_weights.yaml"
CANDIDATES_PATH = ROOT / "data" / "candidates.yaml"
REPORT_MD_PATH = ROOT / "reports" / "audit_queue.md"
REPORT_JSON_PATH = ROOT / "reports" / "audit_queue.json"
SCORE_HISTORY_PATH = ROOT / "reports" / "score_history.csv"

HISTORY_COLUMNS = [
    "timestamp",
    "repo",
    "url",
    "score",
    "tier",
    "suggested_phase",
    "detected_phase",
    "maintenance",
    "relevance",
    "documentation",
    "adoption",
    "hygiene",
    "phase_clarity",
    "penalties",
    "stars",
    "days_since_push",
    "license",
    "flags",
]


def parse_owner_repo(url: str) -> tuple[str, str]:
    parsed = urlparse(url.strip().rstrip("/"))
    parts = [p for p in parsed.path.split("/") if p]
    if parsed.netloc not in {"github.com", "www.github.com"} or len(parts) < 2:
        raise ValueError(f"Invalid GitHub repository URL: {url}")
    owner, repo = parts[0], parts[1].removesuffix(".git")
    return owner, repo


def github_get(endpoint: str, token: str | None = None) -> dict | list | None:
    url = f"https://api.github.com/{endpoint.lstrip('/')}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "awesome-gcp-finops-scorer",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise RuntimeError(f"GitHub API error {exc.code} for {endpoint}: {exc.reason}") from exc


def fetch_repo_signals(owner: str, repo: str, token: str | None) -> dict:
    meta = github_get(f"repos/{owner}/{repo}", token)
    if not isinstance(meta, dict):
        raise RuntimeError(f"Repository not found or inaccessible: {owner}/{repo}")

    contents_raw = github_get(f"repos/{owner}/{repo}/contents", token)
    root_items = [item.get("name", "") for item in contents_raw] if isinstance(contents_raw, list) else []

    readme_raw = github_get(f"repos/{owner}/{repo}/readme", token)
    readme_text = ""
    if isinstance(readme_raw, dict) and readme_raw.get("content"):
        try:
            readme_text = base64.b64decode(readme_raw["content"]).decode("utf-8", errors="replace")
        except Exception:
            readme_text = ""

    workflows_raw = github_get(f"repos/{owner}/{repo}/contents/.github/workflows", token)
    has_ci = isinstance(workflows_raw, list) and len(workflows_raw) > 0

    releases_raw = github_get(f"repos/{owner}/{repo}/releases?per_page=1", token)
    has_release = isinstance(releases_raw, list) and len(releases_raw) > 0

    return {
        "full_name": meta.get("full_name", f"{owner}/{repo}"),
        "html_url": meta.get("html_url", f"https://github.com/{owner}/{repo}"),
        "description": meta.get("description") or "",
        "topics": meta.get("topics") or [],
        "language": meta.get("language") or "",
        "stars": int(meta.get("stargazers_count") or 0),
        "forks": int(meta.get("forks_count") or 0),
        "open_issues": int(meta.get("open_issues_count") or 0),
        "archived": bool(meta.get("archived")),
        "disabled": bool(meta.get("disabled")),
        "fork": bool(meta.get("fork")),
        "license_spdx": (meta.get("license") or {}).get("spdx_id") or "",
        "pushed_at": meta.get("pushed_at") or "",
        "root_items": root_items,
        "readme_text": readme_text,
        "has_ci": has_ci,
        "has_release": has_release,
    }


def score_maintenance(signals: dict, max_pts: int) -> tuple[int, int]:
    """Return (score, days_since_push)."""
    pushed_str = signals["pushed_at"]
    if not pushed_str:
        return 0, 9999
    pushed_dt = datetime.fromisoformat(pushed_str.replace("Z", "+00:00"))
    days = max(0, (datetime.now(timezone.utc) - pushed_dt).days)
    if signals["archived"] or signals["disabled"]:
        return 0, days
    if days <= 90:
        return max_pts, days
    if days <= 180:
        return round(max_pts * 0.72), days
    if days <= 365:
        return round(max_pts * 0.40), days
    return round(max_pts * 0.12), days


def score_relevance(signals: dict, config: dict, max_pts: int) -> tuple[int, list[str]]:
    corpus = " ".join(
        [
            signals["full_name"],
            signals["description"],
            " ".join(signals["topics"]),
            signals["readme_text"][:4000],
        ]
    ).lower()

    gcp_hits = [kw for kw in config["keywords"]["gcp"] if kw in corpus]
    finops_hits = [kw for kw in config["keywords"]["finops"] if kw in corpus]

    # Split evenly between GCP specificity and FinOps relevance
    gcp_half = max_pts * 0.5
    finops_half = max_pts * 0.5
    gcp_score = min(gcp_half, gcp_half * (len(gcp_hits) / 2.0))
    finops_score = min(finops_half, finops_half * (len(finops_hits) / 3.0))

    total = round(gcp_score + finops_score)
    matched = sorted(set(gcp_hits[:4] + finops_hits[:4]))
    return total, matched


def score_documentation(signals: dict, max_pts: int) -> int:
    score = 0
    readme = signals["readme_text"]
    readme_len = len(readme.strip())

    # README depth (up to 10 pts)
    if readme_len >= 1500:
        score += 10
    elif readme_len >= 500:
        score += 7
    elif readme_len >= 120:
        score += 4

    # Structural sections (usage/install/architecture/getting started) (up to 4 pts)
    lower_readme = readme.lower()
    section_hits = sum(
        1
        for kw in ("install", "usage", "quick start", "getting started", "architecture", "example")
        if kw in lower_readme
    )
    score += min(4, section_hits)

    # License present (up to 4 pts)
    if signals["license_spdx"] and signals["license_spdx"] != "NOASSERTION":
        score += 4
    elif signals["license_spdx"] == "NOASSERTION":
        score += 2

    # Repository description set (up to 2 pts)
    if signals["description"].strip():
        score += 2

    return min(max_pts, score)


def score_adoption(signals: dict, max_pts: int) -> int:
    # Log-scaled so smaller high-quality GCP tools still earn meaningful points
    stars = signals["stars"]
    forks = signals["forks"]
    star_pts = min(10.0, math.log10(stars + 1) * 4.5)
    fork_pts = min(5.0, math.log10(forks + 1) * 3.0)
    return min(max_pts, round(star_pts + fork_pts))


def score_hygiene(signals: dict, config: dict, max_pts: int) -> int:
    score = 0
    root_lower = {item.lower() for item in signals["root_items"]}

    # Has CI workflow (up to 3 pts)
    if signals["has_ci"]:
        score += 3

    # Has dependency manifest / IaC structure (up to 3 pts)
    manifest_names = {m.lower() for m in config["hygiene_files"]["manifests"]}
    if root_lower & manifest_names:
        score += 3

    # Has tests directory or test files (up to 2 pts)
    if any("test" in name for name in root_lower):
        score += 2

    # Has release or docs/community file (up to 2 pts)
    doc_names = {d.lower() for d in config["hygiene_files"]["docs_indicators"]}
    if signals["has_release"] or (root_lower & doc_names):
        score += 2

    return min(max_pts, score)


def score_phase_clarity(signals: dict, config: dict, max_pts: int) -> tuple[int, str]:
    corpus = " ".join(
        [
            signals["full_name"],
            signals["description"],
            " ".join(signals["topics"]),
            signals["readme_text"][:4000],
        ]
    ).lower()

    phase_hits: dict[str, int] = {}
    for phase, kws in config["keywords"]["phases"].items():
        phase_hits[phase] = sum(1 for kw in kws if kw in corpus)

    best_phase = max(phase_hits, key=lambda p: phase_hits[p])
    best_count = phase_hits[best_phase]
    if best_count >= 2:
        return max_pts, best_phase
    if best_count == 1:
        return round(max_pts * 0.6), best_phase
    return 0, "unknown"


def compute_penalties(signals: dict, config: dict) -> tuple[int, list[str]]:
    penalty_cfg = config["penalties"]
    total = 0
    flags: list[str] = []

    if signals["archived"] or signals["disabled"]:
        total += penalty_cfg["archived"]
        flags.append(f"Archived ({penalty_cfg['archived']})")

    # Placeholder check: fewer than 3 root files (e.g. only LICENSE / README)
    non_meta = [i for i in signals["root_items"] if i.lower() not in {".gitignore", "license", "license.md", "readme.md"}]
    if len(signals["root_items"]) < 3 and len(non_meta) == 0:
        total += penalty_cfg["placeholder"]
        flags.append(f"Placeholder ({penalty_cfg['placeholder']})")

    if not signals["license_spdx"]:
        total += penalty_cfg["no_license"]
        flags.append(f"No license ({penalty_cfg['no_license']})")

    if signals["fork"] and signals["stars"] == 0:
        total += penalty_cfg["unmodified_fork"]
        flags.append(f"Unverified fork ({penalty_cfg['unmodified_fork']})")

    return total, flags


def pick_tier(score: int, tiers: list[dict]) -> str:
    for tier in sorted(tiers, key=lambda t: t["min_score"], reverse=True):
        if score >= tier["min_score"]:
            return tier["name"]
    return "Defer"


def score_candidate(entry: dict, config: dict, token: str | None) -> dict:
    url = entry["url"]
    owner, repo = parse_owner_repo(url)
    signals = fetch_repo_signals(owner, repo, token)
    w = config["weights"]

    maint, days_ago = score_maintenance(signals, w["maintenance"])
    rel, matched_kws = score_relevance(signals, config, w["relevance"])
    docs = score_documentation(signals, w["documentation"])
    adopt = score_adoption(signals, w["adoption"])
    hyg = score_hygiene(signals, config, w["hygiene"])
    phase_pts, detected_phase = score_phase_clarity(signals, config, w["phase_clarity"])
    pen, flags = compute_penalties(signals, config)

    raw_total = maint + rel + docs + adopt + hyg + phase_pts + pen
    final_score = max(0, min(100, raw_total))
    tier = pick_tier(final_score, config["tiers"])

    return {
        "full_name": signals["full_name"],
        "url": signals["html_url"],
        "suggested_phase": entry.get("suggested_phase", ""),
        "detected_phase": detected_phase,
        "source": entry.get("source", ""),
        "notes": entry.get("notes", ""),
        "stars": signals["stars"],
        "days_since_push": days_ago,
        "license": signals["license_spdx"] or "None",
        "score": final_score,
        "tier": tier,
        "breakdown": {
            "maintenance": maint,
            "relevance": rel,
            "documentation": docs,
            "adoption": adopt,
            "hygiene": hyg,
            "phase_clarity": phase_pts,
            "penalties": pen,
        },
        "flags": flags,
        "matched_keywords": matched_kws,
    }


def render_markdown(results: list[dict], generated_at: str) -> str:
    sorted_results = sorted(results, key=lambda r: (-r["score"], r["full_name"].lower()))

    lines = [
        "# Pre-Audit Repository Queue",
        "",
        "<!-- AUTO-GENERATED by scripts/score_repos.py from data/candidates.yaml and config/scoring_weights.yaml. -->",
        "",
        f"Last scored: `{generated_at}` | Candidates evaluated: **{len(sorted_results)}**",
        "",
        "| Rank | Repository | Score | Tier | Suggested / Detected Phase | Maint (25) | Rel (25) | Docs (20) | Adopt (15) | Hyg (10) | Phase (5) | Penalties | Flags |",
        "| :---: | :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]

    for idx, r in enumerate(sorted_results, start=1):
        b = r["breakdown"]
        flags_str = ", ".join(r["flags"]) if r["flags"] else "None"
        phase_str = f"{r['suggested_phase'] or '—'} / {r['detected_phase']}"
        lines.append(
            f"| {idx} | [{r['full_name']}]({r['url']}) | **{r['score']}** | {r['tier']} | {phase_str} | "
            f"{b['maintenance']} | {b['relevance']} | {b['documentation']} | {b['adoption']} | {b['hygiene']} | "
            f"{b['phase_clarity']} | {b['penalties']} | {flags_str} |"
        )

    lines.extend(
        [
            "",
            "## Scoring Tiers",
            "",
            "| Tier | Score Range | Recommended Action |",
            "| :--- | :---: | :--- |",
            "| **P1 Fast-Track** | 80–100 | Audit first; strong candidate for `data/catalog.yaml` |",
            "| **P2 Standard** | 60–79 | Review README/code briefly to confirm FinOps value |",
            "| **P3 Watchlist** | 40–59 | Hold unless filling a major phase gap |",
            "| **Defer** | 0–39 | Likely stale, empty, or off-topic; skip for now |",
            "",
            "> Weights and keywords are tunable in [`config/scoring_weights.yaml`](../config/scoring_weights.yaml).",
            "",
        ]
    )
    return "\n".join(lines)


def append_score_history(results: list[dict], generated_at: str) -> None:
    """Append the current scoring run to reports/score_history.csv."""
    SCORE_HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    write_header = not SCORE_HISTORY_PATH.exists() or SCORE_HISTORY_PATH.stat().st_size == 0
    with SCORE_HISTORY_PATH.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=HISTORY_COLUMNS)
        if write_header:
            writer.writeheader()
        for r in results:
            b = r["breakdown"]
            writer.writerow(
                {
                    "timestamp": generated_at,
                    "repo": r["full_name"],
                    "url": r["url"],
                    "score": r["score"],
                    "tier": r["tier"],
                    "suggested_phase": r["suggested_phase"],
                    "detected_phase": r["detected_phase"],
                    "maintenance": b["maintenance"],
                    "relevance": b["relevance"],
                    "documentation": b["documentation"],
                    "adoption": b["adoption"],
                    "hygiene": b["hygiene"],
                    "phase_clarity": b["phase_clarity"],
                    "penalties": b["penalties"],
                    "stars": r["stars"],
                    "days_since_push": r["days_since_push"],
                    "license": r["license"],
                    "flags": "; ".join(r["flags"]),
                }
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Score candidate GitHub repositories.")
    parser.add_argument(
        "--only",
        help="Optional GitHub repository URL to re-score a single candidate while preserving other rows.",
    )
    args = parser.parse_args()

    config = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    candidates_data = yaml.safe_load(CANDIDATES_PATH.read_text(encoding="utf-8"))
    candidates = candidates_data.get("candidates") or []

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    existing_by_url: dict[str, dict] = {}
    if args.only:
        target_norm = args.only.strip().rstrip("/").lower()
        candidates_to_score = [c for c in candidates if c["url"].rstrip("/").lower() == target_norm]
        if not candidates_to_score:
            print(f"Candidate not found in {CANDIDATES_PATH.relative_to(ROOT)}: {args.only}", file=sys.stderr)
            return 1
        if REPORT_JSON_PATH.exists():
            prior = json.loads(REPORT_JSON_PATH.read_text(encoding="utf-8"))
            existing_by_url = {
                item["url"].rstrip("/").lower(): item for item in prior.get("results", [])
            }
    else:
        candidates_to_score = candidates

    scored_now: list[dict] = []
    for entry in candidates_to_score:
        res = score_candidate(entry, config, token)
        scored_now.append(res)
        existing_by_url[res["url"].rstrip("/").lower()] = res
        print(f"Scored {res['full_name']}: {res['score']}/100 ({res['tier']})")

    all_results = list(existing_by_url.values()) if args.only else scored_now

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    REPORT_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_MD_PATH.write_text(render_markdown(all_results, generated_at), encoding="utf-8", newline="\n")
    REPORT_JSON_PATH.write_text(
        json.dumps({"generated_at": generated_at, "results": all_results}, indent=2),
        encoding="utf-8",
        newline="\n",
    )
    append_score_history(scored_now, generated_at)
    print(
        f"Wrote {REPORT_MD_PATH.relative_to(ROOT)}, {REPORT_JSON_PATH.relative_to(ROOT)}, "
        f"and appended to {SCORE_HISTORY_PATH.relative_to(ROOT)}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
