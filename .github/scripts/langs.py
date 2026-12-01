"""Generate a 'Most Used Languages' SVG card from all public, non-fork repos of a user."""
import json
import os
import urllib.request
from html import escape

USER = os.environ.get("GH_USER", "daffaharikhsan")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
EXCLUDE = {s.strip().lower() for s in os.environ.get("EXCLUDE", "").split(",") if s.strip()}
TOP_N = int(os.environ.get("TOP_N", "6"))
OUT = os.environ.get("OUT", "dist/langs.svg")

COLORS_URL = "https://raw.githubusercontent.com/ozh/github-colors/master/colors.json"
FALLBACK = "#858585"


def get(url: str):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "langs-card"})
    if TOKEN and "api.github.com" in url:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect() -> dict[str, int]:
    totals: dict[str, int] = {}
    page = 1
    while True:
        repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner")
        if not repos:
            break
        for repo in repos:
            if repo["fork"] or repo.get("archived"):
                continue
            for lang, size in get(repo["languages_url"]).items():
                if lang.lower() in EXCLUDE:
                    continue
                totals[lang] = totals.get(lang, 0) + size
        page += 1
    return totals


def render(totals: dict[str, int]) -> str:
    try:
        colors = get(COLORS_URL)
    except Exception:
        colors = {}

    top = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:TOP_N]
    total = sum(v for _, v in top) or 1
    items = [(name, size / total * 100, (colors.get(name) or {}).get("color") or FALLBACK) for name, size in top]

    width, pad, bar_w = 350, 25, 300
    rows = (len(items) + 1) // 2
    height = 90 + rows * 25

    # stacked bar
    bar, x = [], 0.0
    for _, pct, color in items:
        w = bar_w * pct / 100
        bar.append(f'<rect x="{x:.2f}" y="0" width="{w:.2f}" height="8" fill="{color}"/>')
        x += w

    # two-column legend
    legend = []
    for i, (name, pct, color) in enumerate(items):
        col, row = i % 2, i // 2
        lx, ly = col * 165, row * 25
        legend.append(
            f'<g transform="translate({lx},{ly})">'
            f'<circle cx="5" cy="6" r="5" fill="{color}"/>'
            f'<text x="15" y="10" class="lang">{escape(name)} {pct:.2f}%</text></g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
  <title id="title">Most Used Languages</title>
  <style>
    .header {{ font: 600 18px 'Segoe UI', Ubuntu, Sans-Serif; fill: #70a5fd; }}
    .lang {{ font: 400 11px 'Segoe UI', Ubuntu, Sans-Serif; fill: #38bdae; }}
  </style>
  <rect x="0.5" y="0.5" rx="4.5" width="{width - 1}" height="{height - 1}" fill="#1a1b27"/>
  <text x="{pad}" y="35" class="header">Most Used Languages</text>
  <g transform="translate({pad},55)">
    <mask id="round"><rect width="{bar_w}" height="8" rx="5" fill="white"/></mask>
    <g mask="url(#round)">{''.join(bar)}</g>
  </g>
  <g transform="translate({pad},80)">{''.join(legend)}</g>
</svg>
"""


if __name__ == "__main__":
    data = collect()
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(data))
    print(f"Wrote {OUT}: {sorted(data.items(), key=lambda kv: kv[1], reverse=True)}")
