#!/usr/bin/env python3
"""Build docs/data.js for the interactive dashboard (docs/index.html).

Run from anywhere:  python3 scripts/build_dashboard.py   (needs `gh` authenticated)
Output: docs/data.js — window.PROFILE_DATA = {...} covering the last 12 months.

Privacy: public repositories are named in full. Of the private repositories, only
PSP-latro, Virtual Garage and opencode-platform are named (already mentioned on the
public profile); every other private repository is rolled into an aggregate bucket.
"""
from __future__ import annotations

import json
import subprocess
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

QUERY = """query ProfileData($from: DateTime!, $to: DateTime!) {
  viewer {
    login name bio avatarUrl(size: 240)
    followers { totalCount } following { totalCount }
    organizations(first: 20) { nodes { login name } }
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions totalIssueContributions totalPullRequestContributions
      totalPullRequestReviewContributions restrictedContributionsCount
      totalRepositoriesWithContributedCommits totalRepositoriesWithContributedIssues
      totalRepositoriesWithContributedPullRequests totalRepositoryContributions
      contributionCalendar { totalContributions weeks { firstDay contributionDays { date contributionCount weekday } } }
      commitContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner isPrivate owner { login } primaryLanguage { name color } description stargazerCount forkCount url }
        contributions { totalCount }
      }
      pullRequestContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner isPrivate owner { login } primaryLanguage { name color } description stargazerCount forkCount url }
        contributions { totalCount }
      }
      issueContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner isPrivate owner { login } primaryLanguage { name color } description stargazerCount forkCount url }
        contributions { totalCount }
      }
    }
  }
}"""

NAMED_PRIVATE = {
    "scotthawes/PSP-latro": {
        "slug": "psp-latro",
        "label": "PSP-latro",
        "blurb": "Limited fan-port of Balatro for the PlayStation Portable, written in C against PSPSDK.",
    },
    "scotthawes/virtual-garage": {
        "slug": "virtual-garage",
        "label": "Virtual Garage",
        "blurb": "UK car database and ownership log, in Rust.",
    },
    "scotthawes/opencode-platform": {
        "slug": "opencode-platform",
        "label": "opencode-platform",
        "blurb": "Multi-agent workflow harness for OpenCode: message bus, healthcheck, gates and traces.",
    },
}
DISPLAY_PUBLIC = {
    "scotthawes/scotthawes": {"slug": "profile-readme", "label": "Profile README"},
    "scotthawes/multica": {"slug": "multica-fork", "label": "multica (fork)"},
}
AFFILIATION_LABELS = {
    "personal": "Personal",
    "ifoa": "IFoA ADSWP",
    "eboot": "EBOOT Labs",
    "external": "Open source / upstream",
}
LANG_FALLBACK_COLOR = "#8b949e"


def gh_graphql(from_iso: str, to_iso: str) -> dict:
    proc = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"from={from_iso}", "-f", f"to={to_iso}"],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip())
    payload = json.loads(proc.stdout)
    if payload.get("errors"):
        raise RuntimeError(json.dumps(payload["errors"])[:500])
    return payload["data"]["viewer"]


def affiliation_of(owner: str) -> str:
    if owner == "scotthawes":
        return "personal"
    if owner == "IFoA-ADSWP":
        return "ifoa"
    if owner == "EBOOT-Labs":
        return "eboot"
    return "external"


def streaks(dates: list[str], counts: dict[str, int]) -> tuple[int, int]:
    longest = run = 0
    for d in dates:
        run = run + 1 if counts[d] > 0 else 0
        longest = max(longest, run)
    current = 0
    for d in reversed(dates):
        if counts[d] > 0:
            current += 1
        else:
            break
    return longest, current


def main() -> None:
    today = date.today()
    since = today - timedelta(days=365)
    viewer = gh_graphql(f"{since.isoformat()}T00:00:00Z", f"{today.isoformat()}T23:59:59Z")
    cc = viewer["contributionsCollection"]

    # ---- calendar / rhythm -------------------------------------------------
    weeks_in = cc["contributionCalendar"]["weeks"]
    weeks = []
    day_counts: dict[str, int] = {}
    day_weekday: dict[str, int] = {}
    for wk in weeks_in:
        days = []
        for d in wk["contributionDays"]:
            days.append([d["date"], d["contributionCount"], d["weekday"]])
            day_counts[d["date"]] = d["contributionCount"]
            day_weekday[d["date"]] = d["weekday"]
        weeks.append(days)
    all_dates = sorted(day_counts)
    active_days = sum(1 for d in all_dates if day_counts[d] > 0)
    longest, current = streaks(all_dates, day_counts)
    best_date = max(all_dates, key=lambda d: day_counts[d])
    month_counts = Counter()
    month_order: list[str] = []
    for d in all_dates:
        key = d[:7]
        if key not in month_counts:
            month_order.append(key)
        month_counts[key] += day_counts[d]
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    months = []
    for key in month_order:
        y, m = key.split("-")
        months.append({"key": key, "label": f"{month_names[int(m) - 1]} {y[2:]}", "count": month_counts[key]})
    weekday_counts = [0] * 7
    for d, n in day_counts.items():
        weekday_counts[day_weekday[d]] += n
    weekdays = [
        {"label": label, "count": weekday_counts[i]}
        for i, label in enumerate(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"])
    ]

    # ---- repositories ------------------------------------------------------
    raw: dict[str, dict] = {}
    for kind, key in (("commit", "commits"), ("pullRequest", "prs"), ("issue", "issues")):
        for r in cc[f"{kind}ContributionsByRepository"]:
            repo = r["repository"]
            entry = raw.setdefault(
                repo["nameWithOwner"],
                {"repo": repo, "commits": 0, "prs": 0, "issues": 0},
            )
            entry[key] = r["contributions"]["totalCount"]

    language_colors: dict[str, str] = {}
    for entry in raw.values():
        lang = entry["repo"].get("primaryLanguage") or {}
        if lang.get("name") and lang.get("color"):
            language_colors.setdefault(lang["name"], lang["color"])

    repos: list[dict] = []
    private_personal = []
    private_ifoa = []
    for full_name, entry in raw.items():
        repo = entry["repo"]
        owner = repo["owner"]["login"]
        if repo["isPrivate"]:
            if full_name in NAMED_PRIVATE:
                meta = NAMED_PRIVATE[full_name]
                repos.append({
                    "id": meta["slug"],
                    "full": full_name,
                    "label": meta["label"],
                    "affiliation": "personal",
                    "owner": owner,
                    "visibility": "private",
                    "url": None,
                    "stars": None,
                    "language": (repo.get("primaryLanguage") or {}).get("name") or "Other",
                    "languageColor": (repo.get("primaryLanguage") or {}).get("color") or LANG_FALLBACK_COLOR,
                    "commits": entry["commits"],
                    "prs": entry["prs"],
                    "issues": entry["issues"],
                    "total": entry["commits"] + entry["prs"] + entry["issues"],
                    "description": meta["blurb"],
                })
            elif owner == "IFoA-ADSWP":
                private_ifoa.append(entry)
            else:
                private_personal.append(entry)
            continue
        override = DISPLAY_PUBLIC.get(full_name, {})
        label = override.get("label", repo["nameWithOwner"].split("/")[1])
        slug = override.get("slug", full_name.lower().replace("/", "-").replace("_", "-"))
        repos.append({
            "id": slug,
            "full": full_name,
            "label": label,
            "affiliation": affiliation_of(owner),
            "owner": owner,
            "visibility": "public",
            "url": repo.get("url"),
            "stars": repo.get("stargazerCount"),
            "language": (repo.get("primaryLanguage") or {}).get("name") or "Other",
            "languageColor": (repo.get("primaryLanguage") or {}).get("color") or LANG_FALLBACK_COLOR,
            "commits": entry["commits"],
            "prs": entry["prs"],
            "issues": entry["issues"],
            "total": entry["commits"] + entry["prs"] + entry["issues"],
            "description": repo.get("description") or "",
        })

    def aggregate_repos(entries: list[dict], slug: str, label: str, affiliation: str) -> dict:
        commits = sum(e["commits"] for e in entries)
        prs = sum(e["prs"] for e in entries)
        issues = sum(e["issues"] for e in entries)
        lang_totals: Counter[str] = Counter()
        for e in entries:
            name = (e["repo"].get("primaryLanguage") or {}).get("name") or "Other"
            lang_totals[name] += e["commits"] + e["prs"] + e["issues"]
        return {
            "id": slug,
            "full": None,
            "label": label,
            "affiliation": affiliation,
            "owner": None,
            "visibility": "aggregate",
            "projects": len(entries),
            "url": None,
            "stars": None,
            "language": None,
            "languageColor": None,
            "commits": commits,
            "prs": prs,
            "issues": issues,
            "total": commits + prs + issues,
            "description": "",
            "languageBreakdown": [
                {"name": name, "total": n} for name, n in lang_totals.most_common()
            ],
        }

    other_private_personal = aggregate_repos(
        private_personal,
        "other-private-personal",
        f"Other private projects ({len(private_personal)} repos)",
        "personal",
    )
    other_private_ifoa = aggregate_repos(
        private_ifoa,
        "ifoa-private",
        f"IFoA-ADSWP private projects ({len(private_ifoa)} repos)",
        "ifoa",
    )
    repositories = repos + [other_private_personal, other_private_ifoa]
    repositories.sort(key=lambda r: (-r["total"], r["label"].lower()))

    # ---- aggregates --------------------------------------------------------
    def activity(e: dict) -> int:
        return e["commits"] + e["prs"] + e["issues"]

    totals_by_aff: dict[str, dict] = defaultdict(lambda: {"commits": 0, "prs": 0, "issues": 0, "repos": 0, "projects": 0})
    lang_totals: dict[str, dict] = defaultdict(lambda: {"commits": 0, "prs": 0, "issues": 0})
    for e in raw.values():
        aff = affiliation_of(e["repo"]["owner"]["login"])
        bucket = totals_by_aff[aff]
        bucket["commits"] += e["commits"]
        bucket["prs"] += e["prs"]
        bucket["issues"] += e["issues"]
        bucket["repos"] += 1
        lang = (e["repo"].get("primaryLanguage") or {}).get("name") or "Other"
        for key in ("commits", "prs", "issues"):
            lang_totals[lang][key] += e[key]

    affiliations = []
    for key in ("personal", "ifoa", "eboot", "external"):
        b = totals_by_aff[key]
        affiliations.append({
            "key": key,
            "label": AFFILIATION_LABELS[key],
            "commits": b["commits"],
            "prs": b["prs"],
            "issues": b["issues"],
            "total": b["commits"] + b["prs"] + b["issues"],
            "repos": b["repos"],
        })
    affiliations.sort(key=lambda a: -a["total"])

    languages = []
    for name, counts in sorted(lang_totals.items(), key=lambda kv: -sum(kv[1].values())):
        total = sum(counts.values())
        languages.append({
            "name": name,
            "color": language_colors.get(name, LANG_FALLBACK_COLOR),
            "commits": counts["commits"],
            "prs": counts["prs"],
            "issues": counts["issues"],
            "total": total,
        })

    commits = cc["totalCommitContributions"]
    prs = cc["totalPullRequestContributions"]
    issues = cc["totalIssueContributions"]
    reviews = cc["totalPullRequestReviewContributions"]
    calendar_total = cc["contributionCalendar"]["totalContributions"]
    other = calendar_total - (commits + prs + issues + reviews)

    profile = {
        "login": viewer["login"],
        "name": viewer["name"] or viewer["login"],
        "bio": viewer["bio"],
        "avatar": "https://github.com/scotthawes.png",
        "followers": viewer["followers"]["totalCount"],
        "following": viewer["following"]["totalCount"],
        "orgs": [{"login": o["login"], "name": o["name"]} for o in viewer["organizations"]["nodes"]],
    }

    output = {
        "generated_at": today.isoformat(),
        "range": {
            "from": since.isoformat(),
            "to": today.isoformat(),
            "label": (
                f"{since.day} {MONTH_NAMES[since.month - 1]} {since.year} – "
                f"{today.day} {MONTH_NAMES[today.month - 1]} {today.year}"
            ),
        },
        "profile": profile,
        "totals": {
            "calendar": calendar_total,
            "commits": commits,
            "prs": prs,
            "issues": issues,
            "reviews": reviews,
            "other": other,
            "activity": commits + prs + issues,
            "reposTouched": len(raw),
            "reposWithCommits": cc["totalRepositoriesWithContributedCommits"],
            "reposWithPrs": cc["totalRepositoriesWithContributedPullRequests"],
            "reposWithIssues": cc["totalRepositoriesWithContributedIssues"],
            "activeDays": active_days,
            "longestStreak": longest,
            "currentStreak": current,
            "bestDay": {"date": best_date, "count": day_counts[best_date]},
        },
        "calendar": {"weeks": weeks},
        "rhythm": {"months": months, "weekdays": weekdays},
        "affiliations": affiliations,
        "languages": languages,
        "repos": repositories,
    }

    out = ROOT / "docs" / "data.js"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        f"// Generated by scripts/build_dashboard.py on {today.isoformat()} — do not edit by hand.\n"
        "window.PROFILE_DATA = "
        + json.dumps(output, indent=1, ensure_ascii=False)
        + ";\n",
        encoding="utf-8",
    )
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size:,} bytes)")
    print(f"range: {output['range']['label']}")
    print(f"totals: {calendar_total:,} contributions · {commits:,} commits · {prs:,} PRs · {issues:,} issues")
    print(f"repos: {len(repositories)} rows covering {len(raw)} repositories · {len(languages)} languages")
    print("top:", ", ".join(f"{r['label']} {r['total']:,}" for r in repositories[:5]))


if __name__ == "__main__":
    main()
