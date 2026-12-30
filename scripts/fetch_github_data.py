#!/usr/bin/env python3
"""Fetch a public-only GitHub snapshot for the profile visuals.

Sources
  * https://github.com/users/<user>/contributions — the public contribution calendar
    (as rendered to any logged-out visitor)
  * GitHub REST API via the `gh` CLI — public repositories owned by <user> and their
    language bytes as reported by GitHub Linguist

Writes data/github_snapshot.json. Run from anywhere:
    python3 scripts/fetch_github_data.py

Requires `gh` on PATH (authenticated) for the REST calls and `curl` for the calendar
(this avoids depending on the Python interpreter's CA bundle on macOS).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

USER = "scotthawes"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "github_snapshot.json"

RE_CELL = re.compile(
    r'data-date="(\d{4}-\d{2}-\d{2})"\s+id="contribution-day-component-(\d+)-(\d+)"\s+data-level="(\d)"'
)
RE_TIP = re.compile(r'for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>')


def gh_api(*args: str):
    proc = subprocess.run(
        ["gh", "api", *args], capture_output=True, text=True, check=False
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gh api {' '.join(args)} failed: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def parse_count(tooltip: str) -> int:
    m = re.match(r"(No|[\d,]+) contribution", tooltip.strip())
    if not m:
        raise ValueError(f"unexpected contribution tooltip: {tooltip!r}")
    return 0 if m.group(1) == "No" else int(m.group(1).replace(",", ""))


def fetch_contributions() -> list[dict]:
    url = f"https://github.com/users/{USER}/contributions"
    proc = subprocess.run(
        ["curl", "-fsSL", "--max-time", "30", "-A", "Mozilla/5.0 (profile-readme snapshot)", url],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"curl {url} failed: {proc.stderr.strip()}")
    html = proc.stdout
    tips = {k: parse_count(v) for k, v in RE_TIP.findall(html)}
    cells = RE_CELL.findall(html)
    if len(cells) < 300:
        raise RuntimeError(f"contribution calendar parse returned only {len(cells)} cells")
    days = []
    for date, col, row, level in cells:
        key = f"contribution-day-component-{col}-{row}"
        if key not in tips:
            raise RuntimeError(f"no tooltip for {key}")
        days.append({"date": date, "count": tips[key], "level": int(level)})
    days.sort(key=lambda d: d["date"])
    return days


def fetch_repositories() -> list[dict]:
    repos = gh_api(f"users/{USER}/repos?per_page=100&type=owner")
    out = []
    for repo in sorted(repos, key=lambda r: r["name"].lower()):
        # public, non-fork, original projects only — never the profile repo itself
        if repo["fork"] or repo["name"] == USER:
            continue
        languages = gh_api(f"repos/{USER}/{repo['name']}/languages")
        if not languages:
            continue
        out.append(
            {
                "name": repo["name"],
                "description": repo.get("description") or "",
                "languages": dict(sorted(languages.items(), key=lambda kv: (-kv[1], kv[0]))),
                "stars": repo["stargazers_count"],
                "forks": repo["forks_count"],
                "pushed_at": repo["pushed_at"],
            }
        )
    return out


def main() -> None:
    days = fetch_contributions()
    repos = fetch_repositories()
    snapshot = {
        "username": USER,
        "generated_at": datetime.now(timezone.utc).date().isoformat(),
        "contributions": {
            "from": days[0]["date"],
            "to": days[-1]["date"],
            "days": days,
        },
        "repositories": repos,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snapshot, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    total = sum(d["count"] for d in days)
    print(
        f"wrote {OUT.relative_to(ROOT)}: {len(days)} days, {total:,} contributions, "
        f"{len(repos)} public repositories"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 — surface a one-line error for a cron/user
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
