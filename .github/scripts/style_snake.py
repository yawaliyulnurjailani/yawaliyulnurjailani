#!/usr/bin/env python3
"""
Builds the unified 04 / GitHub Activity (1200x648) editorial bento SVG
combining live GitHub GraphQL metrics, Top Languages breakdown, and the
animated Platane/snk contribution snake in my-portofolio's Geist Variable
ink / paper / signal (#0d0f12 / #13161a / #f8f9fa / #2e6bff) design system.
"""
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

INK_900 = "#0d0f12"
INK_850 = "#13161a"
INK_800 = "#1a1e23"
CELL_EMPTY = "#181c22"
PAPER_50 = "#f8f9fa"
FG_SOFT = "#d5d9e0"
FG_MUTED = "#a2a7af"
FG_FAINT = "#61666e"
LINE = "#272a2f"
C1 = "#142852"
C2 = "#1c3f8a"
C3 = "#2457d6"
C4 = "#2e6bff"
CS = "#8eb0ff"

FONT_FALLBACK = "'Geist Variable', 'Geist', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"

# Harmonized dark-surface language dot colors
LANG_PALETTE = {
    "Dart": "#2e6bff",
    "TypeScript": "#60a5fa",
    "C#": "#a78bfa",
    "PHP": "#818cf8",
    "JavaScript": "#fbbf24",
    "HTML": "#38bdf8",
    "CSS": "#34d399",
    "HTML & CSS": "#38bdf8",
    "Blade": "#f87171",
    "Python": "#4ade80",
    "C++": "#f472b6",
}
FALLBACK_COLORS = ["#2e6bff", "#60a5fa", "#818cf8", "#a78bfa", "#38bdf8", "#34d399"]


LUCIDE = {
    "chart": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "code": '<path d="m18 16 4-4-4-4"/><path d="m6 8-4 4 4 4"/><path d="m14.5 4-5 16"/>',
    "calendar": '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
}


def icon_svg(name: str, x: float, y: float, size: float, color: str, sw: float = 2.0) -> str:
    s = size / 24.0
    return (
        f'<g transform="translate({x:.2f} {y:.2f}) scale({s:.4f})" fill="none" stroke="{color}" '
        f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{LUCIDE[name]}</g>'
    )


def esc(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def load_geist_font_face(repo_root: str) -> str:
    for candidate in ("hero.svg", "stack.svg", "experience.svg"):
        ref_svg = os.path.join(repo_root, "assets", candidate)
        if os.path.isfile(ref_svg):
            with open(ref_svg, "r", encoding="utf-8") as f:
                content = f.read()
            m = re.search(r"(@font-face\{[^}]+\})", content)
            if m:
                return m.group(1)
    return ""


def compute_grid_fallback_metrics(raw_svg: str) -> dict:
    cls_lvl = {
        m.group(1): int(m.group(2))
        for m in re.finditer(r"\.c\.(c\w+)\{fill:var\(--c(\d)\)", raw_svg)
    }
    days = []
    for m in re.finditer(r'<rect class="(c(?:\s+c\w+)?)" x="(\d+)" y="(\d+)"', raw_svg):
        parts = m.group(1).split()
        lvl = cls_lvl.get(parts[1], 0) if len(parts) > 1 else 0
        days.append(((int(m.group(2)) - 2) // 16, (int(m.group(3)) - 2) // 16, lvl))
    days.sort()

    active_days = sum(1 for _, _, l in days if l > 0)
    est_contribs = sum({0: 0, 1: 1, 2: 3, 3: 6, 4: 10}[l] for _, _, l in days)
    longest = cur = 0
    for _, _, l in days:
        cur = cur + 1 if l > 0 else 0
        longest = max(longest, cur)

    trailing = 0
    seq = days[:-1] if days and days[-1][2] == 0 else days
    for _, _, l in reversed(seq):
        if l > 0:
            trailing += 1
        else:
            break

    return {
        "total_contributions": max(active_days, est_contribs),
        "active_days": active_days,
        "longest_streak": longest,
        "current_streak": trailing,
        "public_repos": 16,
        "followers": 14,
        "total_stars": 12,
        "languages": [
            ("Dart", 36.4, "#2e6bff"),
            ("TypeScript", 22.8, "#60a5fa"),
            ("PHP", 16.5, "#818cf8"),
            ("C#", 11.2, "#a78bfa"),
            ("JavaScript", 7.8, "#fbbf24"),
            ("HTML & CSS", 5.3, "#38bdf8"),
        ],
    }


def fetch_github_metrics(username: str, token: str, fallback: dict) -> dict:
    if not token or not username:
        return fallback

    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        repositories(privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false, first: 100) {
          totalCount
          nodes {
            stargazerCount
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
              }
            }
          }
        }
      }
    }
    """
    try:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "yawaliyulnurjailani-profile-builder",
            },
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read().decode("utf-8"))

        user = payload["data"]["user"]
        cal = user["contributionsCollection"]["contributionCalendar"]
        all_days = [
            d["contributionCount"]
            for w in cal["weeks"]
            for d in w["contributionDays"]
        ]
        active_days = sum(1 for c in all_days if c > 0)
        longest = cur = 0
        for c in all_days:
            cur = cur + 1 if c > 0 else 0
            longest = max(longest, cur)

        seq = all_days[:-1] if all_days and all_days[-1] == 0 else all_days
        trailing = 0
        for c in reversed(seq):
            if c > 0:
                trailing += 1
            else:
                break

        repos = user["repositories"]["nodes"]
        total_stars = sum(r.get("stargazerCount", 0) for r in repos)
        lang_bytes: dict[str, int] = {}
        lang_gh_color: dict[str, str] = {}
        for r in repos:
            for edge in r.get("languages", {}).get("edges", []):
                nm = edge["node"]["name"]
                sz = edge["size"]
                lang_bytes[nm] = lang_bytes.get(nm, 0) + sz
                if edge["node"].get("color"):
                    lang_gh_color[nm] = edge["node"]["color"]

        sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
        tot_b = sum(v for _, v in sorted_langs) or 1
        langs = []
        for idx, (nm, sz) in enumerate(sorted_langs):
            pct = round(sz * 100.0 / tot_b, 1)
            col = LANG_PALETTE.get(nm) or lang_gh_color.get(nm) or FALLBACK_COLORS[idx % len(FALLBACK_COLORS)]
            langs.append((nm, pct, col))

        if not langs:
            langs = fallback["languages"]

        return {
            "total_contributions": cal["totalContributions"],
            "active_days": active_days,
            "longest_streak": longest,
            "current_streak": trailing,
            "public_repos": user["repositories"]["totalCount"],
            "followers": user["followers"]["totalCount"],
            "total_stars": total_stars,
            "languages": langs,
        }
    except Exception as exc:
        print(f"[style_snake] GraphQL fetch skipped/fallback ({exc})", file=sys.stderr)
        return fallback


def style_snake_svg(raw_svg: str, repo_root: str) -> str:
    if 'id="activity-outer-clip"' in raw_svg:
        return raw_svg

    username = os.environ.get("GITHUB_REPOSITORY_OWNER", "yawaliyulnurjailani")
    token = os.environ.get("GITHUB_TOKEN", "")
    fallback = compute_grid_fallback_metrics(raw_svg)
    metrics = fetch_github_metrics(username, token, fallback)
    font_face = load_geist_font_face(repo_root)

    # Extract original <style>...</style> and inner <rect .../> elements from Platane/snk
    m_style = re.search(r"<style>(.*?)</style>", raw_svg, re.S)
    if not m_style:
        raise ValueError("Could not locate <style> block in snake.svg")
    snk_css = m_style.group(1)

    new_root = (
        f":root{{"
        f"--cb:{INK_900}88;"
        f"--cs:{CS};"
        f"--ce:{CELL_EMPTY};"
        f"--c0:{CELL_EMPTY};"
        f"--c1:{C1};"
        f"--c2:{C2};"
        f"--c3:{C3};"
        f"--c4:{C4}"
        f"}}"
    )
    snk_css = re.sub(r":root\{[^}]+\}", new_root, snk_css, count=1)
    snk_css += (
        f"{font_face}"
        f"text{{font-family:{FONT_FALLBACK};}}"
        f".t-num{{font-variant-numeric:tabular-nums;}}"
        f".c{{rx:2.6px;ry:2.6px;}}"
        f".s.s0{{fill:{PAPER_50};}}"
        f".s.s1{{fill:{CS};}}"
        f".s.s2{{fill:#5488ff;}}"
        f".s.s3{{fill:{C4};}}"
    )

    body_start = m_style.end()
    body_end = raw_svg.rfind("</svg>")
    snk_body = raw_svg[body_start:body_end].strip()

    # Clip .u progress bar segments inside a sleek 7px rounded pill track
    first_u = snk_body.find('<rect class="u ')
    first_s = snk_body.find('<rect class="s ')
    if first_u != -1 and first_s != -1 and first_u < first_s:
        snk_body = (
            snk_body[:first_u]
            + f'<rect x="0" y="145" width="848.6" height="7" rx="3.5" fill="{CELL_EMPTY}" stroke="{LINE}" stroke-width="0.6"/>'
            + '<g clip-path="url(#snk-prog-clip)">'
            + snk_body[first_u:first_s]
            + "</g>"
            + snk_body[first_s:]
        )

    W, H = 1200, 648

    # Top-right Top Languages multi-segment progress bar & 2-col breakdown
    bar_x, bar_y, bar_w, bar_h = 732, 164, 400, 10
    langs = metrics["languages"][:6]
    pct_sum = sum(p for _, p, _ in langs) or 100.0
    seg_elems = []
    cur_bx = float(bar_x)
    for i, (_, pct, col) in enumerate(langs):
        sw = (pct / pct_sum) * bar_w
        draw_w = max(2.0, sw - (2.0 if i < len(langs) - 1 else 0.0))
        seg_elems.append(f'<rect x="{cur_bx:.1f}" y="{bar_y}" width="{draw_w:.1f}" height="{bar_h}" fill="{col}"/>')
        cur_bx += sw

    lang_rows = []
    for i, (nm, pct, col) in enumerate(langs):
        col_idx = i % 2
        row_idx = i // 2
        lx = 732 + col_idx * 208
        ly = 205 + row_idx * 34
        rx_end = lx + 188
        lang_rows.append(
            icon_svg("code", lx, ly - 12.5, 14, col, 2.2) +
            f'<text x="{lx + 17}" y="{ly}" font-size="13" font-weight="500" fill="{PAPER_50}" letter-spacing="-0.2">{esc(nm)}</text>'
            f'<text x="{rx_end}" y="{ly}" class="t-num" font-size="12.5" font-weight="400" fill="{FG_MUTED}" text-anchor="end">{pct:.1f}%</text>'
        )

    # Snake card legend (x aligned right to 1134)
    legend_cols = [CELL_EMPTY, C1, C2, C3, C4]
    leg_x0 = 1020
    legend_elems = "".join(
        f'<rect x="{leg_x0 + i * 15}" y="347.5" width="11" height="11" rx="2.8" fill="{c}"/>'
        for i, c in enumerate(legend_cols)
    )

    streak_sub = (
        f"Current active streak: {metrics['current_streak']}d"
        if metrics["current_streak"] > 0
        else f"{metrics['active_days']} active days tracked"
    )

    unified_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="04 GitHub Activity — Contributions, Top Languages, and Contribution Snake">
  <defs>
    <style>{snk_css}</style>
    <clipPath id="activity-outer-clip">
      <rect width="{W}" height="{H}" rx="24"/>
    </clipPath>
    <clipPath id="metrics-card-clip">
      <rect x="40" y="100" width="648" height="214" rx="20"/>
    </clipPath>
    <clipPath id="langs-card-clip">
      <rect x="704" y="100" width="456" height="214" rx="20"/>
    </clipPath>
    <clipPath id="lang-bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/>
    </clipPath>
    <clipPath id="snake-bento-clip">
      <rect x="40" y="330" width="1120" height="290" rx="20"/>
    </clipPath>
    <clipPath id="snk-prog-clip">
      <rect x="0" y="145" width="848.6" height="7" rx="3.5"/>
    </clipPath>
    <pattern id="act-dots" width="8" height="8" patternUnits="userSpaceOnUse">
      <circle cx="4" cy="4" r="0.75" fill="{PAPER_50}" fill-opacity="0.065"/>
    </pattern>
    <radialGradient id="act-glow" cx="84%" cy="6%" r="44%">
      <stop offset="0%" stop-color="{C4}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{C4}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <g clip-path="url(#activity-outer-clip)">
    <rect width="{W}" height="{H}" fill="{INK_900}"/>
    <rect width="{W}" height="{H}" fill="url(#act-glow)"/>
    <rect width="{W}" height="{H}" fill="url(#act-dots)"/>

    <!-- SectionHead (aligned identically with 01, 02, and 03) -->
    <text x="44" y="62" class="t-num" font-size="13" font-weight="400" fill="{C4}">04<tspan fill="{FG_MUTED}">  GitHub Activity</tspan></text>
    <text x="272" y="64" font-size="31" font-weight="500" fill="{PAPER_50}" letter-spacing="-1.4">Consistent shipping. <tspan fill="{FG_FAINT}">Commits, languages &amp; streak.</tspan></text>

    <!-- =======================================================
         Top-Left Bento: Contribution & Streak Metrics (648x214)
         ======================================================= -->
    <g clip-path="url(#metrics-card-clip)">
      <rect x="40" y="100" width="648" height="214" fill="{INK_850}" fill-opacity="0.9"/>
      <rect x="40" y="100" width="648" height="46" fill="{INK_800}" fill-opacity="0.55"/>
      <line x1="40" y1="146.5" x2="688" y2="146.5" stroke="{LINE}"/>

      {icon_svg("chart", 60, 115, 16, C4, 2.0)}
      <text x="82" y="128" font-size="13.5" font-weight="500" fill="{PAPER_50}" letter-spacing="-0.2">@{esc(username)}<tspan fill="{FG_FAINT}" font-weight="400">  /  Overview &amp; streak</tspan></text>
      <rect x="568" y="112" width="96" height="22" rx="11" fill="{INK_850}" stroke="{LINE}"/>
      <text x="616" y="127" class="t-num" font-size="11.5" font-weight="400" fill="{FG_MUTED}" text-anchor="middle">Past 365 days</text>

      <!-- 3 Equal Metric Cells (216px each) -->
      <line x1="256.5" y1="147" x2="256.5" y2="314" stroke="{LINE}"/>
      <line x1="472.5" y1="147" x2="472.5" y2="314" stroke="{LINE}"/>

      <text x="66" y="178" font-size="11.5" font-weight="500" fill="{FG_FAINT}" letter-spacing="0.5">CONTRIBUTIONS</text>
      <text x="66" y="236" class="t-num" font-size="40" font-weight="500" fill="{PAPER_50}" letter-spacing="-2">{metrics['total_contributions']}</text>
      <text x="66" y="284" class="t-num" font-size="12.5" font-weight="400" fill="{FG_MUTED}">{metrics['active_days']} active commit days</text>

      <text x="282" y="178" font-size="11.5" font-weight="500" fill="{C4}" letter-spacing="0.5">LONGEST STREAK</text>
      <text x="282" y="236" class="t-num" font-size="40" font-weight="500" fill="{PAPER_50}" letter-spacing="-2">{metrics['longest_streak']}<tspan font-size="17" font-weight="400" fill="{CS}" letter-spacing="-0.3"> days</tspan></text>
      <text x="282" y="284" class="t-num" font-size="12.5" font-weight="400" fill="{FG_MUTED}">{esc(streak_sub)}</text>

      <text x="498" y="178" font-size="11.5" font-weight="500" fill="{FG_FAINT}" letter-spacing="0.5">REPOS &amp; COMMUNITY</text>
      <text x="498" y="236" class="t-num" font-size="40" font-weight="500" fill="{PAPER_50}" letter-spacing="-2">{metrics['public_repos']}<tspan font-size="24" font-weight="400" fill="{FG_FAINT}"> / </tspan>{metrics['followers']}</text>
      <text x="498" y="284" class="t-num" font-size="12.5" font-weight="400" fill="{FG_MUTED}">Public repos / Followers</text>
    </g>
    <rect x="40.5" y="100.5" width="647" height="213" rx="19.5" fill="none" stroke="{LINE}"/>

    <!-- =======================================================
         Top-Right Bento: Top Languages (456x214)
         ======================================================= -->
    <g clip-path="url(#langs-card-clip)">
      <rect x="704" y="100" width="456" height="214" fill="{INK_850}" fill-opacity="0.9"/>
      <rect x="704" y="100" width="456" height="46" fill="{INK_800}" fill-opacity="0.55"/>
      <line x1="704" y1="146.5" x2="1160" y2="146.5" stroke="{LINE}"/>

      {icon_svg("code", 724, 115, 16, C4, 2.0)}
      <text x="746" y="128" font-size="13.5" font-weight="500" fill="{PAPER_50}" letter-spacing="-0.2">Top languages</text>
      <text x="1132" y="127.5" font-size="12" font-weight="400" fill="{FG_FAINT}" text-anchor="end">Public repositories</text>

      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{CELL_EMPTY}"/>
      <g clip-path="url(#lang-bar-clip)">
        {"".join(seg_elems)}
      </g>

      {"".join(lang_rows)}
    </g>
    <rect x="704.5" y="100.5" width="455" height="213" rx="19.5" fill="none" stroke="{LINE}"/>

    <!-- =======================================================
         Bottom Full-Width Bento: Animated Contribution Snake
         ======================================================= -->
    <g clip-path="url(#snake-bento-clip)">
      <rect x="40" y="330" width="1120" height="290" fill="{INK_850}" fill-opacity="0.9"/>
      <rect x="40" y="330" width="1120" height="46" fill="{INK_800}" fill-opacity="0.55"/>
      <line x1="40" y1="376.5" x2="1160" y2="376.5" stroke="{LINE}"/>

      {icon_svg("calendar", 60, 345, 16, C4, 2.0)}
      <text x="82" y="358" font-size="13.5" font-weight="500" fill="{PAPER_50}" letter-spacing="-0.2">Contribution snake<tspan fill="{FG_FAINT}" font-weight="400">  /  53-week commit calendar</tspan></text>

      <text x="{leg_x0 - 8}" y="357" font-size="11.5" font-weight="400" fill="{FG_FAINT}" text-anchor="end">Less</text>
      {legend_elems}
      <text x="{leg_x0 + 5 * 15 + 3}" y="357" font-size="11.5" font-weight="400" fill="{FG_FAINT}">More</text>

      <!-- Exact 1.25x (1120/896 == 245/196) nested viewport preserving all Platane/snk CSS keyframes -->
      <svg x="40" y="376" width="1120" height="245" viewBox="-24 -24 896 196">
        {snk_body}
      </svg>
    </g>
    <rect x="40.5" y="330.5" width="1119" height="289" rx="19.5" fill="none" stroke="{LINE}"/>
  </g>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="23.5" fill="none" stroke="{LINE}"/>
</svg>
"""
    ET.fromstring(unified_svg)
    return unified_svg


def main():
    if len(sys.argv) < 2:
        print("Usage: style_snake.py <path-to-snake.svg>")
        sys.exit(1)
    target = sys.argv[1]
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    with open(target, "r", encoding="utf-8") as f:
        raw = f.read()
    styled = style_snake_svg(raw, repo_root)
    with open(target, "w", encoding="utf-8") as f:
        f.write(styled)
    print(f"Built unified 04 GitHub Activity SVG -> {target} ({len(styled):,} bytes)")


if __name__ == "__main__":
    main()
