#!/usr/bin/env python3
"""Render the profile's data charts as SVGs from data/github_snapshot.json.

Outputs (all 900px-wide dark cards matching assets/banner.svg):
    assets/contributions.svg  — calendar heatmap of the last 12 months
    assets/languages.svg      — language composition per public repository
    assets/weekday.svg        — contributions grouped by weekday

Run from anywhere:  python3 scripts/make_charts.py
Refresh the data first with scripts/fetch_github_data.py.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAP = ROOT / "data" / "github_snapshot.json"
ASSETS = ROOT / "assets"

# palette — mirrors scripts/make_banner.py
BG_TOP = "#0d1117"
BG_BOT = "#111a2b"
BORDER = "#30363d"
TEXT = "#e6edf3"
BODY = "#c9d1d9"
MUTED = "#8b949e"
FAINT = "#6e7681"
LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]

SANS = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
MONO = "'SFMono-Regular', ui-monospace, 'Cascadia Code', Menlo, Consolas, 'Liberation Mono', monospace"

W = 900


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fmt_int(n: int) -> str:
    return f"{n:,}"


def fmt_bytes(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} MB"
    if n >= 1_000:
        return f"{n / 1_000:.0f} KB"
    return f"{n} B"


def card(width: int, height: int, body: str, aria: str, defs_extra: str = "", style_extra: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(aria)}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{BG_TOP}"/>
      <stop offset="1" stop-color="{BG_BOT}"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#1f6feb" stop-opacity="0.28"/>
      <stop offset="1" stop-color="#1f6feb" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="round">
      <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14"/>
    </clipPath>
    {defs_extra}
    <style>
      .sans {{ font-family: {SANS}; }}
      .mono {{ font-family: {MONO}; }}
      {style_extra}
    </style>
  </defs>
  <g clip-path="url(#round)">
    <rect width="{width}" height="{height}" fill="url(#bg)"/>
    <circle cx="{width - 30}" cy="0" r="230" fill="url(#glow)"/>
{body}
  </g>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="none" stroke="{BORDER}" stroke-width="1"/>
</svg>
"""


def contribution_stats(days: list[dict]) -> dict:
    total = sum(d["count"] for d in days)
    active = sum(1 for d in days if d["count"] > 0)
    longest = run = 0
    for d in days:
        run = run + 1 if d["count"] > 0 else 0
        longest = max(longest, run)
    best = max(days, key=lambda d: d["count"])
    return {"total": total, "active": active, "longest": longest, "best": best}


# --------------------------------------------------------------------------- #
# 1. Contribution calendar
# --------------------------------------------------------------------------- #
def chart_contributions(snapshot: dict) -> str:
    days = snapshot["contributions"]["days"]
    stats = contribution_stats(days)
    H = 222

    first = date.fromisoformat(days[0]["date"])
    first_sunday = first - timedelta(days=(first.weekday() + 1) % 7)

    grid_x, grid_y = 64.0, 78.0
    pitch, cell = 15.3, 12.0
    cells: list[str] = []
    cols_used = 0
    for d in days:
        dt = date.fromisoformat(d["date"])
        delta = (dt - first_sunday).days
        col, row = delta // 7, delta % 7
        cols_used = max(cols_used, col + 1)
        x = round(grid_x + col * pitch, 1)
        y = round(grid_y + row * pitch, 1)
        delay = min(col * 11, 700)
        cells.append(
            f'    <rect class="cell" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" '
            f'fill="{LEVELS[d["level"]]}" style="animation-delay: {delay}ms"/>'
        )

    # month labels sit at the column containing the 1st of each month
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_labels: list[str] = []
    seen_months: set[str] = set()
    for d in days:
        dt = date.fromisoformat(d["date"])
        ym = d["date"][:7]
        if dt.day != 1 or ym in seen_months:
            continue
        seen_months.add(ym)
        col = ((dt - first_sunday).days) // 7
        x = round(grid_x + col * pitch, 1)
        month_labels.append(
            f'    <text x="{x}" y="64" class="mono" font-size="12" fill="{MUTED}">{month_names[dt.month - 1]}</text>'
        )

    weekday_labels = [
        f'    <text x="24" y="{round(grid_y + row * pitch + 10, 1)}" class="mono" font-size="11.5" fill="{MUTED}">{name}</text>'
        for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    ]

    # legend, right aligned
    legend_y = 194
    lx = 876 - 140
    legend = [
        f'    <text x="{lx}" y="{legend_y + 10}" class="sans" font-size="11.5" fill="{MUTED}" text-anchor="end">Less</text>',
    ]
    sw_x = lx + 8
    for i, color in enumerate(LEVELS):
        legend.append(
            f'    <rect x="{sw_x + i * 16}" y="{legend_y}" width="12" height="12" rx="3" fill="{color}"/>'
        )
    legend.append(
        f'    <text x="{sw_x + 5 * 16 - 4 + 8}" y="{legend_y + 10}" class="sans" font-size="11.5" fill="{MUTED}">More</text>'
    )

    summary = (
        f"{fmt_int(stats['total'])} contributions · {stats['active']} active days · "
        f"{stats['longest']}-day longest streak"
    )
    body = "\n".join(
        [
            f'    <text x="24" y="34" class="sans" font-size="16" font-weight="700" fill="{TEXT}">Contributions — last 12 months</text>',
            f'    <text x="876" y="34" class="mono" font-size="11.5" fill="{MUTED}" text-anchor="end">{esc(summary)}</text>',
            *month_labels,
            *weekday_labels,
            *cells,
            *legend,
            f'    <text x="24" y="{legend_y + 10}" class="mono" font-size="11" fill="{FAINT}">as of {snapshot["generated_at"]}</text>',
        ]
    )
    aria = (
        f"Contribution calendar for the last 12 months: {stats['total']} contributions across "
        f"{stats['active']} active days, longest streak {stats['longest']} days, "
        f"best day {stats['best']['date']} with {stats['best']['count']} contributions."
    )
    style = "@keyframes rise { from { opacity: 0; } to { opacity: 1; } } .cell { animation: rise .5s ease-out both; }"
    return card(W, H, body, aria, style_extra=style)


# --------------------------------------------------------------------------- #
# 2. Language composition by repository
# --------------------------------------------------------------------------- #
LANG_CATS = [
    ("Dart", "#00b4ab"),
    ("Python", "#3572a5"),
    ("JavaScript", "#f1e05a"),
    ("Shell", "#89e051"),
    ("HTML", "#e34c26"),
]
OTHER = ("Other", "#6e7681")


def chart_languages(snapshot: dict) -> str:
    repos = snapshot["repositories"]
    rows = sorted(repos, key=lambda r: sum(r["languages"].values()), reverse=True)
    cats = [name for name, _ in LANG_CATS]
    palette = dict(LANG_CATS + [OTHER])

    H = 382
    bar_x, bar_w, bar_h = 216.0, 540.0, 15.0
    row_top0, row_pitch = 62.0, 31.0
    body: list[str] = [
        f'    <text x="24" y="34" class="sans" font-size="16" font-weight="700" fill="{TEXT}">Language mix by repository</text>',
        f'    <text x="876" y="34" class="mono" font-size="11.5" fill="{MUTED}" text-anchor="end">public non-fork repos · share of bytes (GitHub Linguist)</text>',
    ]
    defs: list[str] = []

    for i, repo in enumerate(rows):
        top = row_top0 + i * row_pitch
        total = sum(repo["languages"].values())
        body.append(
            f'    <text x="24" y="{round(top + 11.5, 1)}" class="mono" font-size="12" fill="{BODY}">{esc(repo["name"])}</text>'
        )
        body.append(
            f'    <text x="876" y="{round(top + 11.5, 1)}" class="mono" font-size="11" fill="{MUTED}" text-anchor="end">{fmt_bytes(total)}</text>'
        )
        body.append(
            f'    <rect x="{bar_x}" y="{top}" width="{bar_w}" height="{bar_h}" rx="7.5" fill="#161b22"/>'
        )
        by_cat: dict[str, int] = {}
        for lang, nbytes in repo["languages"].items():
            by_cat[lang if lang in cats else "Other"] = by_cat.get(lang if lang in cats else "Other", 0) + nbytes
        defs.append(
            f'    <clipPath id="bar{i}"><rect x="{bar_x}" y="{top}" width="{bar_w}" height="{bar_h}" rx="7.5"/></clipPath>'
        )
        segs: list[str] = []
        cursor = 0.0
        scale = bar_w / total
        for name in cats + ["Other"]:
            nbytes = by_cat.get(name, 0)
            if not nbytes:
                continue
            seg_w = nbytes * scale
            if seg_w < 0.7:
                cursor += seg_w
                continue
            x = round(bar_x + cursor, 2)
            w = round(seg_w + 0.35, 2) if cursor + seg_w < bar_w else round(bar_x + bar_w - x, 2)
            segs.append(f'      <rect x="{x}" y="{top}" width="{w}" height="{bar_h}" fill="{palette[name]}"/>')
            cursor += seg_w
        body.append(f'    <g clip-path="url(#bar{i})">')
        body.extend(segs)
        body.append("    </g>")

    # legend, centred
    sw, sw_gap, item_gap, char_w = 9.0, 5.0, 22.0, 6.6
    items = LANG_CATS + [OTHER]
    widths = [sw + sw_gap + len(name) * char_w for name, _ in items]
    total_w = sum(widths) + item_gap * (len(items) - 1)
    lx = (W - total_w) / 2
    ly = 350.0
    for (name, color), w in zip(items, widths):
        body.append(f'    <rect x="{round(lx, 1)}" y="{ly}" width="{sw}" height="{sw}" rx="2" fill="{color}"/>')
        body.append(
            f'    <text x="{round(lx + sw + sw_gap, 1)}" y="{round(ly + 9.5, 1)}" class="sans" font-size="12" fill="{MUTED}">{name}</text>'
        )
        lx += w + item_gap

    overall: Counter[str] = Counter()
    for repo in repos:
        for lang, nbytes in repo["languages"].items():
            overall[lang if lang in cats else "Other"] += nbytes
    aria_bits = ", ".join(f"{name} {fmt_bytes(overall[name])}" for name, _ in items if overall[name])
    aria = f"Language composition of {len(rows)} public repositories by share of code bytes. Overall: {aria_bits}."
    return card(W, H, "\n".join(body), aria, defs_extra="\n".join(defs))


# --------------------------------------------------------------------------- #
# 3. Contributions by weekday
# --------------------------------------------------------------------------- #
def chart_weekday(snapshot: dict) -> str:
    days = snapshot["contributions"]["days"]
    totals: Counter[int] = Counter()
    for d in days:
        totals[date.fromisoformat(d["date"]).weekday()] += d["count"]
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    counts = [totals[i] for i in range(7)]
    total = sum(counts)
    peak = max(range(7), key=lambda i: counts[i])

    H = 232
    base_y, max_h = 186.0, 92.0
    slot_w, bar_w = 108.0, 54.0
    left = 72.0
    defs_extra = """    <linearGradient id="barCool" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#58a6ff"/>
      <stop offset="1" stop-color="#1f6feb"/>
    </linearGradient>
    <linearGradient id="barPeak" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#7ee787"/>
      <stop offset="1" stop-color="#2ea043"/>
    </linearGradient>"""

    body: list[str] = [
        f'    <text x="24" y="34" class="sans" font-size="16" font-weight="700" fill="{TEXT}">Contributions by weekday</text>',
        f'    <text x="876" y="34" class="mono" font-size="11.5" fill="{MUTED}" text-anchor="end">{fmt_int(total)} contributions · peak day: {names[peak]}</text>',
        f'    <line x1="56" y1="{base_y}" x2="844" y2="{base_y}" stroke="{BORDER}" stroke-width="1"/>',
    ]
    max_count = max(counts)
    for i, count in enumerate(counts):
        cx = left + i * slot_w + (slot_w - bar_w) / 2
        h = count / max_count * max_h if max_count else 0
        top = base_y - h
        r = 6.0
        path = (
            f"M {round(cx, 1)},{base_y} L {round(cx, 1)},{round(top + r, 1)} "
            f"Q {round(cx, 1)},{round(top, 1)} {round(cx + r, 1)},{round(top, 1)} "
            f"L {round(cx + bar_w - r, 1)},{round(top, 1)} "
            f"Q {round(cx + bar_w, 1)},{round(top, 1)} {round(cx + bar_w, 1)},{round(top + r, 1)} "
            f"L {round(cx + bar_w, 1)},{base_y} Z"
        )
        fill = "url(#barPeak)" if i == peak else "url(#barCool)"
        body.append(f'    <path d="{path}" fill="{fill}"/>')
        body.append(
            f'    <text x="{round(cx + bar_w / 2, 1)}" y="{round(top - 9, 1)}" class="mono" font-size="11.5" '
            f'fill="{TEXT if i == peak else BODY}" text-anchor="middle">{fmt_int(count)}</text>'
        )
        body.append(
            f'    <text x="{round(cx + bar_w / 2, 1)}" y="208" class="sans" font-size="12.5" '
            f'font-weight="{700 if i == peak else 400}" fill="{TEXT if i == peak else MUTED}" text-anchor="middle">{names[i]}</text>'
        )

    aria = "Contributions by weekday, last 12 months: " + ", ".join(
        f"{names[i]} {fmt_int(counts[i])}" for i in range(7)
    ) + "."
    return card(W, H, "\n".join(body), aria, defs_extra=defs_extra)


def main() -> None:
    snapshot = json.loads(SNAP.read_text(encoding="utf-8"))
    ASSETS.mkdir(parents=True, exist_ok=True)
    outputs = {
        "contributions.svg": chart_contributions(snapshot),
        "languages.svg": chart_languages(snapshot),
        "weekday.svg": chart_weekday(snapshot),
    }
    for name, svg in outputs.items():
        path = ASSETS / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
