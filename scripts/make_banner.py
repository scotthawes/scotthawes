#!/usr/bin/env python3
"""Generate assets/banner.svg — the hero banner at the top of the profile README.

Run from anywhere:  python3 scripts/make_banner.py
The heatmap motif on the right is the last 13 weeks of the real contribution calendar
from data/github_snapshot.json (refresh it with scripts/fetch_github_data.py). Without
a snapshot it falls back to a deterministic decorative pattern.

The output is deterministic (fixed RNG seed), so regenerate and diff after editing.
"""
from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "data" / "github_snapshot.json"

W, H = 1200, 300
COLS, ROWS = 13, 7
PITCH, CELL = 22, 16

# GitHub dark palette
BG_TOP = "#0d1117"
BG_BOT = "#111a2b"
BORDER = "#30363d"
GRID = "#21262d"
FG_DIM = "#8b949e"
FG = "#c9d1d9"
GREEN = "#3fb950"
BLUE = "#58a6ff"

GREEN_LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
BLUE_LEVELS = ["#161b22", "#0d2d5e", "#144a9c", "#1f6feb", "#58a6ff"]


def _recent_levels(snapshot: dict) -> dict[tuple[int, int], int]:
    """Last COLS weeks of the real contribution calendar, keyed (col, row)."""
    days = snapshot["contributions"]["days"]
    first = date.fromisoformat(days[0]["date"])
    first_sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    indexed = []
    for d in days:
        delta = (date.fromisoformat(d["date"]) - first_sunday).days
        indexed.append((delta // 7, delta % 7, d["level"]))
    last_col = max(col for col, _, _ in indexed)
    start = last_col - (COLS - 1)
    return {(col - start, row): level for col, row, level in indexed if col >= start}


def heatmap_cells(rng: random.Random) -> list[str]:
    out: list[str] = []
    x0 = W - 64 - (COLS * PITCH - (PITCH - CELL))
    y0 = (H - (ROWS * PITCH - (PITCH - CELL))) // 2

    real: dict[tuple[int, int], int] | None = None
    if SNAPSHOT.exists():
        real = _recent_levels(json.loads(SNAPSHOT.read_text(encoding="utf-8")))

    blue_cells = {(3, 2), (7, 5), (9, 1), (11, 4), (5, 6)}
    for col in range(COLS):
        for row in range(ROWS):
            if real is not None:
                if (col, row) not in real:
                    continue
                level = real[(col, row)]
                fill = GREEN_LEVELS[level]
            else:
                level = rng.choices([0, 1, 2, 3, 4], weights=[18, 20, 24, 22, 16])[0]
                palette = BLUE_LEVELS if (col, row) in blue_cells else GREEN_LEVELS
                fill = palette[level]
            x = x0 + col * PITCH
            y = y0 + row * PITCH
            cls = ""
            delay = ""
            if level >= 3 and rng.random() < (0.75 if real is not None else 0.45):
                cls = ' class="pulse"'
                delay = f' style="animation-delay: {rng.uniform(0, 3.5):.2f}s"'
            out.append(
                f'    <rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="4" '
                f'fill="{fill}"{cls}{delay}/>'
            )
    return out


def build() -> str:
    rng = random.Random(20261230)
    cells = "\n".join(heatmap_cells(rng))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Shawes — actuarial data science, developer tooling, handheld ports">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{BG_TOP}"/>
      <stop offset="1" stop-color="{BG_BOT}"/>
    </linearGradient>
    <linearGradient id="nameGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#58a6ff"/>
      <stop offset="0.55" stop-color="#56d4dd"/>
      <stop offset="1" stop-color="#7ee787"/>
    </linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#58a6ff"/>
      <stop offset="0.5" stop-color="#bc8cff"/>
      <stop offset="1" stop-color="#3fb950"/>
    </linearGradient>
    <radialGradient id="glowBlue" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#1f6feb" stop-opacity="0.55"/>
      <stop offset="1" stop-color="#1f6feb" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowPurple" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#8957e5" stop-opacity="0.45"/>
      <stop offset="1" stop-color="#8957e5" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowGreen" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#2ea043" stop-opacity="0.32"/>
      <stop offset="1" stop-color="#2ea043" stop-opacity="0"/>
    </radialGradient>
    <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{GRID}" stroke-width="1"/>
    </pattern>
    <linearGradient id="gridFadeGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff" stop-opacity="0.55"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="0.08"/>
    </linearGradient>
    <mask id="gridMask">
      <rect width="{W}" height="{H}" fill="url(#gridFadeGrad)"/>
    </mask>
    <clipPath id="round">
      <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="18"/>
    </clipPath>
    <style>
      .mono {{ font-family: 'SFMono-Regular', ui-monospace, 'Cascadia Code', Menlo, Consolas, 'Liberation Mono', monospace; }}
      .sans {{ font-family: 'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif; }}
      .pulse {{ animation: pulse 4.5s ease-in-out infinite; }}
      @keyframes pulse {{
        0%, 100% {{ opacity: 0.45; }}
        50% {{ opacity: 1; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#round)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#gridMask)" opacity="0.6"/>
    <circle cx="1020" cy="20" r="280" fill="url(#glowBlue)"/>
    <circle cx="1190" cy="310" r="250" fill="url(#glowPurple)"/>
    <circle cx="30" cy="320" r="230" fill="url(#glowGreen)"/>

    <!-- terminal prompt -->
    <text x="64" y="88" class="mono" font-size="18">
      <tspan fill="{GREEN}">$</tspan><tspan fill="{FG_DIM}"> whoami</tspan>
    </text>

    <!-- name -->
    <text x="58" y="170" class="sans" font-size="84" font-weight="800" letter-spacing="-1" fill="url(#nameGrad)">Shawes</text>

    <!-- tagline -->
    <text x="64" y="218" class="mono" font-size="20" fill="{FG}">Actuarial data science · developer tooling · handheld ports</text>

    <!-- accent bar -->
    <rect x="64" y="240" width="104" height="4" rx="2" fill="url(#bar)"/>

    <!-- contribution heatmap motif -->
    <g>
{cells}
    </g>
  </g>

  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{BORDER}" stroke-width="1"/>
</svg>
"""


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "assets" / "banner.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out.relative_to(Path.cwd()) if out.is_relative_to(Path.cwd()) else out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
