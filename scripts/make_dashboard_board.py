#!/usr/bin/env python3
"""Render assets/mission-control.svg — the Mission control board embedded in the profile README.

Reads docs/data.js (built by scripts/build_dashboard.py) and writes assets/mission-control.svg.
Run:  python3 scripts/build_dashboard.py && python3 scripts/make_dashboard_board.py
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "mission-control.svg"
W, H = 900, 1114

BG = "#0b0f16"
PANEL = "#111827"
BORDER = "#1f2937"
TEXT = "#e6edf3"
BODY = "#c9d1d9"
MUTED = "#8b949e"
FAINT = "#6e7681"
BLUE = "#58a6ff"
GREEN = "#3fb950"
ORANGE = "#f0883e"
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"

AFF = {
    "personal": ("Personal", "#2ea043"),
    "ifoa": ("IFoA ADSWP", "#1f6feb"),
    "eboot": ("EBOOT Labs", "#8957e5"),
    "external": ("Open source", "#db6d28"),
}
CAL_COLORS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
LANG_COLORS = {
    "C": "#9aa4b2", "Python": "#4b8bbe", "Jupyter Notebook": "#DA5B0B", "Rust": "#dea584",
    "Shell": "#89e051", "JavaScript": "#f1e05a", "Other": "#6e7681",
}
SHORT_LANG = {"Jupyter Notebook": "Jupyter"}


def load_data() -> dict:
    text = (ROOT / "docs" / "data.js").read_text(encoding="utf-8")
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


def esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def fmt(n) -> str:
    return f"{int(n):,}"


def pct(n, d) -> str:
    return f"{n / d * 100:.1f}%" if d else "0.0%"


def txt(x, y, s, size=12, fill=TEXT, weight=400, font="sans", anchor="start", ls=None, opacity=None):
    extra = f' letter-spacing="{ls}"' if ls is not None else ""
    extra += f' opacity="{opacity}"' if opacity is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{SANS if font == "sans" else MONO}" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>{esc(s)}</text>')


def rect(x, y, w, h, fill, rx=0, stroke=None, sw=1, extra=""):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"{st}{extra}/>'


def panel(x, y, w, h):
    return rect(x + 0.5, y + 0.5, w - 1, h - 1, PANEL, rx=12, stroke=BORDER)


def donut(cx, cy, r, sw, items, total):
    circ = 2 * 3.141592653589793 * r
    out = []
    off = 0.0
    for name, value, color in items:
        length = value / total * circ
        out.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-dasharray="{length:.2f} {circ - length:.2f}" stroke-dashoffset="{-off:.2f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        off += length
    return "".join(out)


def build() -> str:
    d = load_data()
    t = d["totals"]
    act = t["activity"]
    out: list[str] = []
    add = out.append

    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="Shawes — Mission control. GitHub activity for {esc(d["range"]["label"])}: {fmt(t["calendar"])} contributions across {t["reposTouched"]} repositories.">')
    add("""<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0f16"/><stop offset="1" stop-color="#0d1421"/></linearGradient>
  <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#1f6feb" stop-opacity="0.22"/><stop offset="1" stop-color="#1f6feb" stop-opacity="0"/></radialGradient>
  <linearGradient id="barCool" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#58a6ff"/><stop offset="1" stop-color="#1f6feb"/></linearGradient>
  <linearGradient id="barPeak" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7ee787"/><stop offset="1" stop-color="#2ea043"/></linearGradient>
  <clipPath id="round"><rect x="0.5" y="0.5" width="899" height="1113" rx="16"/></clipPath>
</defs>""")
    add('<g clip-path="url(#round)">')
    add(rect(0, 0, W, H, "url(#bg)"))
    add('<circle cx="820" cy="0" r="300" fill="url(#glow)"/>')
    add('</g>')
    add(rect(0.5, 0.5, W - 1, H - 1, "none", rx=16, stroke=BORDER))

    # ---------------- header ----------------
    add(f'<circle cx="48" cy="64" r="23" fill="#111827" stroke="{BORDER}"/>')
    add(txt(48, 71, "S", 22, "#7ee787", 400, "serif", "middle"))
    add(txt(84, 52, d["profile"]["name"], 28, TEXT, 700))
    add(txt(84, 72, f'@{d["profile"]["login"]} · GitHub activity · {d["range"]["label"]}', 11, MUTED, 400, "mono"))
    bio1 = "Actuarial data science & developer tooling — tabular foundation models, reserving pipelines,"
    bio2 = "OpenCode plugins, and the occasional PSP port."
    add(txt(84, 92, bio1, 12.5, "#9aa4b2", 400))
    add(txt(84, 108, bio2, 12.5, "#9aa4b2", 400))
    # org chips, top right
    chips = [o["name"] for o in d["profile"]["orgs"]]
    cx = 880.0
    for name in reversed(chips):
        w = 20 + len(name) * 6.2
        cx -= w
        add(rect(cx, 36, w, 22, "#0d1117", rx=11, stroke="#30363d"))
        add(txt(cx + w / 2, 51, name, 10, BODY, 500, "sans", "middle"))
        cx -= 8

    # ---------------- KPI tiles ----------------
    kpi_y, kpi_h = 124, 80
    tiles = [
        (fmt(t["calendar"]), "Contributions", f'{fmt(t["reviews"])} reviews · {fmt(t["other"])} other'),
        (fmt(t["commits"]), "Commits", f'{t["reposWithCommits"]} repos'),
        (fmt(t["prs"]), "Pull requests", f'{t["reposWithPrs"]} repos'),
        (fmt(t["issues"]), "Issues", f'{t["reposWithIssues"]} repos'),
        (str(t["reposTouched"]), "Repositories", f'{len(d["profile"]["orgs"])} orgs'),
        (str(t["activeDays"]), "Active days", f'{t["longestStreak"]}-day streak'),
    ]
    tw = (860 - 5 * 10) / 6
    for i, (val, label, sub) in enumerate(tiles):
        x = 20 + i * (tw + 10)
        add(rect(x + 0.5, kpi_y + 0.5, tw - 1, kpi_h - 1, PANEL, rx=10, stroke=BORDER))
        add(txt(x + 12, kpi_y + 34, val, 23, TEXT, 600, "mono"))
        add(txt(x + 12, kpi_y + 51, label.upper(), 9, MUTED, 600, "sans", "start", ls=0.7))
        add(txt(x + 12, kpi_y + 68, sub, 8.8, FAINT, 400, "mono"))

    # ---------------- contribution calendar ----------------
    cal_y, cal_h = 218, 206
    add(panel(20, cal_y, 860, cal_h))
    add(txt(36, cal_y + 24, "Contribution calendar", 13.5, TEXT, 700))
    add(txt(864, cal_y + 24, f'{fmt(t["calendar"])} contributions · hover a day on the live dashboard', 10.5, MUTED, 400, "mono", "end"))
    weeks = d["calendar"]["weeks"]
    positive = sorted(day[1] for wk in weeks for day in wk if day[1] > 0)
    q = lambda p: positive[min(len(positive) - 1, int((len(positive) - 1) * p))] or 1
    q1, q2, q3 = q(0.25), q(0.5), q(0.75)
    level = lambda n: 0 if n == 0 else 1 if n <= q1 else 2 if n <= q2 else 3 if n <= q3 else 4
    gx, gy, pitch, cell = 68, cal_y + 54, 15, 12
    months_short = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    last_x = -100
    for ci, wk in enumerate(weeks):
        for day in wk:
            if day[0].endswith("-01"):
                x = gx + ci * pitch
                if x - last_x > 30:
                    add(txt(x, gy - 10, months_short[int(day[0][5:7]) - 1], 10, MUTED, 400, "mono"))
                    last_x = x
    for name, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        add(txt(36, gy + row * pitch + 10, name, 10, MUTED, 400, "mono"))
    for ci, wk in enumerate(weeks):
        for day in wk:
            add(rect(gx + ci * pitch, gy + day[2] * pitch, cell, cell, CAL_COLORS[level(day[1])], rx=3))
    # legend
    lx = 864 - 140
    add(txt(lx, cal_y + 180, "Less", 10, MUTED, 400, "mono", "end"))
    for i, color in enumerate(CAL_COLORS):
        add(rect(lx + 8 + i * 16, cal_y + 170, 11, 11, color, rx=3))
    add(txt(lx + 8 + 5 * 16 + 4 + 8, cal_y + 180, "More", 10, MUTED, 400, "mono"))

    # ---------------- month + weekday charts ----------------
    ch_y, ch_h = 438, 204
    add(panel(20, ch_y, 534, ch_h))
    add(txt(36, ch_y + 24, "By month", 13.5, TEXT, 700))
    months = d["rhythm"]["months"][-12:]
    max_m = max(m["count"] for m in months)
    peak_m = max(months, key=lambda m: m["count"])
    add(txt(538, ch_y + 24, f'{peak_m["label"]} peak · {fmt(peak_m["count"])}', 10.5, MUTED, 400, "mono", "end"))
    base_y, max_bar, slot = ch_y + 180, 88, 502 / 12
    for i, m in enumerate(months):
        cx = 36 + (i + 0.5) * slot
        h = max(2, m["count"] / max_m * max_bar)
        fill = "url(#barPeak)" if m is peak_m else "url(#barCool)"
        add(rect(cx - 12, base_y - h, 24, h, fill, rx=4))
        if m["count"]:
            add(txt(cx, base_y - h - 6, fmt(m["count"]), 8.8, TEXT if m is peak_m else BODY, 400, "mono", "middle"))
        add(txt(cx, base_y + 18, m["label"].split(" ")[0], 9.5, MUTED, 400, "mono", "middle"))

    add(panel(568, ch_y, 312, ch_h))
    add(txt(584, ch_y + 24, "By weekday", 13.5, TEXT, 700))
    order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    wds = [next(w for w in d["rhythm"]["weekdays"] if w["label"] == o) for o in order]
    max_w = max(w["count"] for w in wds)
    peak_w = max(wds, key=lambda w: w["count"])
    add(txt(864, ch_y + 24, f'{peak_w["label"]} peak · {fmt(peak_w["count"])}', 10.5, MUTED, 400, "mono", "end"))
    slot_w = 280 / 7
    for i, w in enumerate(wds):
        cx = 584 + (i + 0.5) * slot_w
        h = max(2, w["count"] / max_w * 82)
        fill = "url(#barPeak)" if w is peak_w else "url(#barCool)"
        add(rect(cx - 10.5, base_y - h, 21, h, fill, rx=4))
        add(txt(cx, base_y - h - 6, fmt(w["count"]), 8.5, TEXT if w is peak_w else BODY, 400, "mono", "middle"))
        add(txt(cx, base_y + 18, w["label"], 9.5, MUTED, 400, "mono", "middle"))

    # ---------------- repo ledger ----------------
    by = 656
    add(panel(20, by, 534, 406))
    add(txt(36, by + 24, "Where the contributions landed", 13.5, TEXT, 700))
    add(txt(538, by + 24, f'top 8 of {len(d["repos"])} · commits + PRs + issues', 10.5, MUTED, 400, "mono", "end"))
    max_repo = d["repos"][0]["total"]
    labels = {"personal": "Personal", "ifoa": "IFoA ADSWP", "eboot": "EBOOT Labs", "external": "Open source"}
    for i, r in enumerate(d["repos"][:8]):
        y0 = by + 40 + i * 45
        add(txt(36, y0 + 13, r["label"], 12.5, TEXT, 600))
        add(txt(538, y0 + 13, fmt(r["total"]), 12.5, TEXT, 600, "mono", "end"))
        # track + stacked bar
        add(rect(36, y0 + 19, 502, 7, "#0d1117", rx=3.5))
        x = 36.0
        scale = 502 / max_repo
        for key, val, col in (("commits", r["commits"], GREEN), ("prs", r["prs"], BLUE), ("issues", r["issues"], ORANGE)):
            if val:
                w = val * scale
                add(rect(x, y0 + 19, max(w, 0.8), 7, col, rx=1.5))
                x += w
        # meta line
        if r["visibility"] == "aggregate":
            meta = f'aggregate of {r["projects"]} private repos · {fmt(r["commits"])} commits · {fmt(r["prs"])} PRs · {fmt(r["issues"])} issues'
        else:
            owner = r["full"].split("/")[0] if r.get("full") else ""
            meta = f'{labels[r["affiliation"]]} · {r["visibility"]} · {fmt(r["commits"])} commits · {fmt(r["prs"])} PRs · {fmt(r["issues"])} issues'
        add(txt(36, y0 + 39, meta, 8.8, FAINT, 400, "mono"))

    # ---------------- languages + affiliations ----------------
    rx, rw = 568, 312
    add(panel(rx, by, rw, 406))
    add(txt(584, by + 24, "Language of the work", 13.5, TEXT, 700))
    add(txt(864, by + 24, f'{fmt(act)} activities', 10.5, MUTED, 400, "mono", "end"))
    langs = d["languages"]
    top = [(l["name"], l["total"]) for l in langs[:6]]
    other_total = sum(l["total"] for l in langs[6:])
    items = [(SHORT_LANG.get(n, n), v, LANG_COLORS.get(n, "#6e7681")) for n, v in top]
    items.append(("Other", other_total, LANG_COLORS["Other"]))
    dcx, dcy, dr = 642, 800, 36
    add(donut(dcx, dcy, dr, 12, items, act))
    add(txt(dcx, dcy - 3, "ACTIVITY", 6.8, MUTED, 400, "mono", "middle"))
    add(txt(dcx, dcy + 10, fmt(act), 10.5, TEXT, 600, "mono", "middle"))
    for i, (name, val, color) in enumerate(items):
        ly = 742 + i * 20
        add(f'<circle cx="708" cy="{ly - 3.5}" r="3.5" fill="{color}"/>')
        add(txt(717, ly, name, 9.5, BODY, 400))
        add(txt(864, ly, f"{fmt(val)} · {pct(val, act)}", 8.8, MUTED, 400, "mono", "end"))
    add(f'<line x1="584" y1="892" x2="864" y2="892" stroke="{BORDER}" stroke-width="1"/>')
    add(txt(584, 920, "Where it lands", 13.5, TEXT, 700))
    add(txt(864, 920, "by affiliation", 10.5, MUTED, 400, "mono", "end"))
    sx = 584.0
    for a in d["affiliations"]:
        w = a["total"] / act * 280
        add(rect(sx, 930, max(w - 1.5, 2), 14, AFF[a["key"]][1], rx=4))
        sx += w
    for i, a in enumerate(d["affiliations"]):
        col = i % 2
        row = i // 2
        lx = 584 + col * 144
        ly = 970 + row * 24
        add(f'<circle cx="{lx + 4}" cy="{ly - 3.5}" r="3.5" fill="{AFF[a["key"]][1]}"/>')
        add(txt(lx + 12, ly, AFF[a["key"]][0], 9.5, BODY, 400))
        add(txt(lx + 136, ly, f'{fmt(a["total"])} · {pct(a["total"], act)}', 8.8, MUTED, 400, "mono", "end"))
    add(txt(584, 1036, f'Longest streak {t["longestStreak"]}d · current {t["currentStreak"]}d · best day {fmt(t["bestDay"]["count"])} ({date.fromisoformat(t["bestDay"]["date"]).strftime("%d %b")})', 8.6, FAINT, 400, "mono"))

    # ---------------- footer ----------------
    add(txt(20, 1086, f'Data: GitHub GraphQL · {d["range"]["label"]} · snapshot {d["generated_at"]}', 9.5, FAINT, 400, "mono"))
    add(txt(880, 1086, "Interactive version: scotthawes.github.io/scotthawes", 9.5, FAINT, 400, "mono", "end"))
    add(txt(20, 1102, "Private repositories aggregated except PSP-latro, Virtual Garage and opencode-platform.", 9.5, FAINT, 400, "mono"))
    add("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    svg = build()
    OUT.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT} ({len(svg):,} chars)")
