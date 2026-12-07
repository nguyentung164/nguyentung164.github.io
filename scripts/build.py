import html
import json
import math
import os
import re
import shutil
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "posts"
STATIC_DIR = ROOT / "static"
DIST_DIR = ROOT / "dist"

SITE_URL = "https://nguyentung164.github.io"
USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "nguyentung164")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
TZ_VN = timezone(timedelta(hours=7))

MONTH_INITIALS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
MONTH_ABBR = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
REPO_ALIASES = {"multi-game-localization-tool": "localization"}

# Curated showcase metadata for public projects (live release tags auto-synced via GitHub GraphQL when token is present)
PROJECTS = [
    {
        "repo": "gamevault",
        "name": "GameVault",
        "categories": ["desktop"],
        "stack": ["Rust", "GPUI", "SQLite", "Native GPU"],
        "en": "Fast multi-drive PC Game Library & Multi-Site Update Tracker built natively with Rust and GPUI.",
        "vi": "Quản lý thư viện game đa ổ đĩa & theo dõi bản cập nhật siêu nhẹ, dựng native bằng Rust & GPUI.",
        "default_tag": "v1.3.0",
        "default_releases": 4,
    },
    {
        "repo": "honey-badger",
        "name": "Honey Badger",
        "categories": ["desktop", "tooling"],
        "stack": ["TypeScript", "Electron", "React", "SVN / Git", "AI Review", "SpotBugs"],
        "en": "Desktop client for SVN & Git combining AI commit/code review, SpotBugs static analysis, and task workflow.",
        "vi": "Client desktop hợp nhất SVN & Git tích hợp AI review diff, phân tích tĩnh SpotBugs và quản lý tác vụ.",
        "default_tag": "v1.2.6",
        "default_releases": 7,
    },
    {
        "repo": "Multi-Game-Localization-Tool",
        "name": "Multi-Game Localization Tool",
        "categories": ["desktop", "ai"],
        "stack": ["Tauri v2", "React", "Python", "Gemini AI"],
        "en": "Multi-game Vietnamese localization workbench with placeholder protection, shared glossary, and safe backup.",
        "vi": "Công cụ Việt hóa đa tựa game với bảo vệ thẻ định dạng, đồng bộ glossary và tự động sao lưu an toàn.",
        "default_tag": "v1.3.0",
        "default_releases": 4,
    },
]

COMMUNITY_PACKS = [
    ("ANNO1800-Vietnamese", "Anno 1800 Vietnamese Pack"),
    ("FM-Vietnamese", "Football Manager Vietnamese Pack"),
]

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    repositories(first: 50, privacy: PUBLIC, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name
        releases(first: 1, orderBy: {field: CREATED_AT, direction: DESC}) {
          totalCount
          nodes { tagName url }
        }
        defaultBranchRef {
          target {
            ... on Commit {
              history(first: 100) {
                nodes {
                  committedDate
                  author { name }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


def rolling_months(now_dt: datetime, count: int = 9):
    y, m = now_dt.year, now_dt.month
    out = []
    for _ in range(count):
        out.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    out.reverse()
    return out


def format_month_range(months):
    (y0, m0), (y1, m1) = months[0], months[-1]
    if y0 == y1:
        return f"{MONTH_ABBR[m0 - 1]}–{MONTH_ABBR[m1 - 1]} {y1}"
    return f"{MONTH_ABBR[m0 - 1]} {str(y0)[2:]}–{MONTH_ABBR[m1 - 1]} {str(y1)[2:]}"


def fetch_github_telemetry():
    now_vn = datetime.now(TZ_VN)
    months_window = rolling_months(now_vn, 9)
    fallback = {
        "since_year": 2017,
        "years": max(1, now_vn.year - 2017),
        "total_releases": 15,
        "proj_months": [MONTH_INITIALS[m - 1] for _, m in months_window],
        "proj_range": format_month_range(months_window),
        "proj_matrix": [
            ("gamevault", [0, 0, 0, 0, 0, 0, 0, 3, 4]),
            ("honey-badger", [9, 24, 17, 14, 5, 0, 2, 0, 0]),
            ("localization", [0, 0, 0, 0, 28, 0, 0, 0, 0]),
        ],
        "releases_by_repo": {},
    }
    if not TOKEN:
        return fallback

    try:
        payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"bearer {TOKEN}",
                "Content-Type": "application/json",
                "User-Agent": "nguyentung164-site-builder",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            user = json.loads(resp.read().decode("utf-8"))["data"]["user"]

        since_year = int(user["createdAt"][:4])
        repos = user["repositories"]["nodes"]
        total_releases = sum(r["releases"]["totalCount"] for r in repos)
        releases_by_repo = {}
        month_to_col = {ym: idx for idx, ym in enumerate(months_window)}
        repo_rows = []

        for r in repos:
            rname = r["name"]
            rel_nodes = r["releases"]["nodes"] or []
            releases_by_repo[rname] = {
                "count": r["releases"]["totalCount"],
                "tag": rel_nodes[0]["tagName"] if rel_nodes else "",
                "url": rel_nodes[0]["url"] if rel_nodes else f"https://github.com/{USERNAME}/{rname}/releases",
            }
            if rname.lower() in (USERNAME.lower(), f"{USERNAME.lower()}.github.io"):
                continue
            hist = ((r.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}
            row = [0] * len(months_window)
            latest_dt = None
            for commit in hist.get("nodes") or []:
                if "bot" in ((commit.get("author") or {}).get("name") or "").lower():
                    continue
                dt = datetime.fromisoformat(commit["committedDate"].replace("Z", "+00:00")).astimezone(TZ_VN)
                if latest_dt is None or dt > latest_dt:
                    latest_dt = dt
                col = month_to_col.get((dt.year, dt.month))
                if col is not None:
                    row[col] += 1
            if sum(row) > 0 and latest_dt is not None:
                lbl = REPO_ALIASES.get(rname.lower(), rname if len(rname) <= 13 else rname[:12] + "…")
                repo_rows.append((latest_dt, lbl, row))

        repo_rows.sort(key=lambda item: item[0], reverse=True)
        proj_matrix = [(lbl, row) for _, lbl, row in repo_rows[:3]] or fallback["proj_matrix"]
        return {
            "since_year": since_year,
            "years": max(1, now_vn.year - since_year),
            "total_releases": total_releases or fallback["total_releases"],
            "proj_months": [MONTH_INITIALS[m - 1] for _, m in months_window],
            "proj_range": format_month_range(months_window),
            "proj_matrix": proj_matrix,
            "releases_by_repo": releases_by_repo,
        }
    except Exception as exc:
        print(f"[warn] GitHub API fallback used: {exc}")
        return fallback


def render_activity_svg(tel):
    """Theme-adaptive (currentColor) 3x9 Project Activity Dot Matrix with radar ping & scan line"""
    proj_months = tel["proj_months"]
    proj_matrix = tel["proj_matrix"]
    x0, w = 0, 276
    gx0, gx1 = 84, 270
    dx = (gx1 - gx0) / max(1, len(proj_months) - 1)
    gy0, dy = 46, 28
    max_v = max((v for _, row in proj_matrix for v in row), default=1) or 1

    top_latest_col = -1
    if proj_matrix:
        for ci in range(len(proj_months) - 1, -1, -1):
            if proj_matrix[0][1][ci] > 0:
                top_latest_col = ci
                break

    last_row_y = gy0 + (len(proj_matrix) - 1) * dy
    parts = [
        '<svg class="telemetry-svg" viewBox="0 0 276 130" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Project Activity Matrix">',
        '  <defs><clipPath id="site-grid-clip"><rect x="78" y="38" width="198" height="72"/></clipPath></defs>',
        f'  <text x="{x0}" y="14" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9" letter-spacing="0.16em" fill="currentColor" fill-opacity="0.52">PROJECT ACTIVITY</text>',
        f'  <text x="{w}" y="14" text-anchor="end" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="9" fill="currentColor">{html.escape(tel["proj_range"])}</text>',
    ]

    for r_i, (name, _) in enumerate(proj_matrix):
        y = gy0 + r_i * dy
        op = "0.96" if r_i == 0 else "0.60"
        parts.append(f'  <text x="0" y="{y + 3}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="8.4" fill="currentColor" fill-opacity="{op}">{html.escape(name)}</text>')
        parts.append(f'  <line x1="{gx0 - 5}" y1="{y}" x2="{gx1 + 5}" y2="{y}" stroke="currentColor" stroke-opacity="0.08" stroke-width="0.6"/>')

    for c_i, mlbl in enumerate(proj_months):
        x = gx0 + c_i * dx
        parts.append(f'  <line x1="{x:.1f}" y1="{gy0 - 6}" x2="{x:.1f}" y2="{last_row_y + 6}" stroke="currentColor" stroke-opacity="0.08" stroke-width="0.6"/>')
        parts.append(f'  <text x="{x:.1f}" y="{last_row_y + 22}" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="8" fill="currentColor" fill-opacity="{"0.95" if c_i == len(proj_months) - 1 else "0.48"}">{mlbl}</text>')

    parts.append(
        f'  <g clip-path="url(#site-grid-clip)">'
        f'<line x1="{gx0 - 8:.1f}" y1="{gy0 - 6}" x2="{gx0 - 8:.1f}" y2="{last_row_y + 6}" stroke="currentColor" stroke-opacity="0" stroke-width="0.75">'
        f'<animate attributeName="x1" values="{gx0 - 8:.1f};{gx1 + 8:.1f};{gx1 + 8:.1f}" keyTimes="0;0.48;1" dur="9.2s" calcMode="spline" keySplines="0.4 0 0.2 1;0 0 1 1" repeatCount="indefinite"/>'
        f'<animate attributeName="x2" values="{gx0 - 8:.1f};{gx1 + 8:.1f};{gx1 + 8:.1f}" keyTimes="0;0.48;1" dur="9.2s" calcMode="spline" keySplines="0.4 0 0.2 1;0 0 1 1" repeatCount="indefinite"/>'
        f'<animate attributeName="stroke-opacity" values="0;0.20;0.20;0;0" keyTimes="0;0.06;0.42;0.48;1" dur="9.2s" repeatCount="indefinite"/>'
        f'</line></g>'
    )

    for r_i, (_, row) in enumerate(proj_matrix):
        y = gy0 + r_i * dy
        for c_i, v in enumerate(row):
            x = gx0 + c_i * dx
            if v == 0:
                parts.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="1.0" fill="currentColor" fill-opacity="0.18"/>')
            else:
                rad = 2.1 + math.sqrt(v / max_v) * 4.7
                is_top_latest = (r_i == 0 and c_i == top_latest_col)
                is_hi = (v >= max_v * 0.6 or is_top_latest)
                parts.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}" fill="currentColor" fill-opacity="{"0.95" if is_hi else "0.48"}"/>')
                if is_top_latest:
                    parts.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="{rad + 2.4:.1f}" fill="none" stroke="currentColor" stroke-opacity="0.34" stroke-width="0.7"/>')
                    parts.append(
                        f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}" fill="none" stroke="currentColor" stroke-opacity="0.55" stroke-width="0.75">'
                        f'<animate attributeName="r" values="{rad:.1f};{rad + 7.2:.1f};{rad + 7.2:.1f}" keyTimes="0;0.68;1" dur="3.8s" calcMode="spline" keySplines="0.16 1 0.3 1;0 0 1 1" repeatCount="indefinite"/>'
                        f'<animate attributeName="stroke-opacity" values="0.58;0;0" keyTimes="0;0.68;1" dur="3.8s" repeatCount="indefinite"/>'
                        f'</circle>'
                    )
                elif v == max_v:
                    parts.append(
                        f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="{rad + 2.4:.1f}" fill="none" stroke="currentColor" stroke-opacity="0.32" stroke-width="0.7">'
                        f'<animate attributeName="stroke-opacity" values="0.18;0.48;0.18" dur="4.6s" calcMode="spline" keySplines="0.45 0 0.55 1;0.45 0 0.55 1" repeatCount="indefinite"/>'
                        f'</circle>'
                    )

    parts.append("</svg>")
    return "\n".join(parts)


# Lightweight zero-dependency Markdown renderer
def render_inline(text: str) -> str:
    tokens = []

    def stash_code(match):
        idx = len(tokens)
        tokens.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)
    text = html.escape(text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)

    for idx, tok in enumerate(tokens):
        text = text.replace(f"\x00CODE{idx}\x00", tok)
    return text


def markdown_to_html(md_text: str) -> str:
    lines = md_text.replace("\r\n", "\n").split("\n")
    out = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip() or "code"
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_html = html.escape("\n".join(code_lines))
            out.append(
                f'<div class="code-block"><div class="code-head"><span>{html.escape(lang)}</span>'
                f'<button type="button" class="copy-btn">COPY</button></div>'
                f"<pre><code>{code_html}</code></pre></div>"
            )
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            out.append(f"<h{lvl}>{render_inline(hm.group(2))}</h{lvl}>")
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^[-*_]{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            bq = []
            while i < n and lines[i].strip().startswith(">"):
                bq.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f"<blockquote><p>{render_inline(' '.join(bq))}</p></blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                item_txt = re.sub(r"^[-*]\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_txt)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_txt)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        # Paragraph
        para = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("```", "#", ">", "- ", "* ")) or re.match(r"^\d+\.\s+", nxt):
                break
            para.append(nxt)
            i += 1
        out.append(f"<p>{render_inline(' '.join(para))}</p>")

    return "\n".join(out)


def parse_post(path: Path):
    raw = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    meta = {}
    body = raw
    if raw.startswith("---\n"):
        parts = raw.split("\n---\n", 1)
        if len(parts) == 2:
            fm, body = parts[0][4:], parts[1]
            for row in fm.split("\n"):
                if ":" in row:
                    k, v = row.split(":", 1)
                    meta[k.strip().lower()] = v.strip()

    slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
    tags = [t.strip().lower() for t in meta.get("tags", "").split(",") if t.strip()]
    words = len(re.findall(r"\w+", body))
    read_mins = max(1, round(words / 180))
    return {
        "slug": slug,
        "title": meta.get("title", slug.replace("-", " ").title()),
        "date": meta.get("date", "2026-01-01"),
        "tags": tags,
        "summary": meta.get("summary", ""),
        "read_mins": read_mins,
        "body_html": markdown_to_html(body),
    }


def load_posts():
    posts = [parse_post(p) for p in sorted(POSTS_DIR.glob("*.md"))]
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


def base_shell(*, title: str, description: str, root_rel: str, active_nav: str, content: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="vi" data-theme="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}" />
  <link rel="icon" type="image/svg+xml" href="{root_rel}static/favicon.svg" />
  <link rel="alternate" type="application/rss+xml" title="Tùng (@nguyentung164) — Engineering Notes" href="{root_rel}feed.xml" />
  <link rel="stylesheet" href="{root_rel}static/style.css" />
  <script>
    (function(){{
      var s=localStorage.getItem("theme");
      var l=window.matchMedia&&window.matchMedia("(prefers-color-scheme: light)").matches;
      document.documentElement.setAttribute("data-theme",s||(l?"light":"dark"));
    }})();
  </script>
</head>
<body>
  {'''<canvas id="scene-webgl" class="scene-webgl" aria-hidden="true"></canvas>
  <div class="scroll-hud" aria-hidden="true">
    <div class="scroll-hud-track"><span id="scroll-hud-thumb" class="scroll-hud-thumb"></span></div>
    <span id="scroll-hud-label" class="scroll-hud-label">00 · TOPO</span>
  </div>''' if active_nav == 'home' else ''}
  <header class="site-nav">
    <div class="container nav-inner">
      <a class="brand" href="{root_rel}">
        <span class="brand-mark">164</span>
        <span>nguyentung164</span>
      </a>
      <nav class="nav-links" aria-label="Main navigation">
        <a href="{root_rel}#work" class="{'active' if active_nav == 'home' else ''}">Work</a>
        <a href="{root_rel}blog/" class="{'active' if active_nav == 'blog' else ''}">Notes</a>
        <a href="{root_rel}#stack">Stack</a>
        <a href="https://github.com/{USERNAME}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
        <button id="theme-toggle" class="theme-toggle" type="button" aria-label="Toggle Dark / Light theme" title="Dark / Light">
          <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
            <circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/>
          </svg>
          <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
          </svg>
        </button>
      </nav>
    </div>
  </header>

  <main class="page-frame">
{content}
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <span>© {datetime.now(TZ_VN).year} Tùng (@{USERNAME}) · Local-first speed &amp; clarity.</span>
      <div class="footer-links">
        <a href="{root_rel}blog/">Notes</a>
        <a href="{root_rel}feed.xml">RSS</a>
        <a href="https://github.com/{USERNAME}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
        <a href="#">Top ↑</a>
      </div>
    </div>
  </footer>
  <script src="{root_rel}static/app.js"></script>
  {f'<script type="module" src="{root_rel}static/scene-three.js"></script>' if active_nav == 'home' else ''}
</body>
</html>
"""


def render_note_rows(posts, prefix: str):
    rows = []
    for p in posts:
        tags_str = ",".join(p["tags"])
        search_str = f"{p['title']} {p['summary']} {' '.join(p['tags'])}"
        tags_html = " · ".join(f"#{html.escape(t)}" for t in p["tags"])
        rows.append(
            f"""      <a class="note-row" href="{prefix}blog/{p['slug']}/" data-tags="{html.escape(tags_str)}" data-search="{html.escape(search_str)}">
        <span class="note-date">{html.escape(p['date'])}</span>
        <div>
          <span class="note-title">{html.escape(p['title'])}</span>
          <p class="note-summary">{html.escape(p['summary'])}</p>
        </div>
        <div class="note-right">
          <span>{tags_html}</span>
          <span>· {p['read_mins']}m</span>
        </div>
      </a>"""
        )
    return "\n".join(rows)


def render_home(tel, posts):
    rel_map = tel["releases_by_repo"]
    project_rows = []
    for idx, p in enumerate(PROJECTS, start=1):
        live = rel_map.get(p["repo"], {})
        tag = live.get("tag") or p["default_tag"]
        rel_url = live.get("url") or f"https://github.com/{USERNAME}/{p['repo']}/releases"
        repo_url = f"https://github.com/{USERNAME}/{p['repo']}"
        cats = ",".join(p["categories"])
        stack_html = "".join(f"<span>{html.escape(s)}</span>" for s in p["stack"])
        project_rows.append(
            f"""      <article class="project-row reveal" data-categories="{html.escape(cats)}">
        <span class="row-idx">{idx:02d}</span>
        <div>
          <div class="project-top">
            <a class="project-name" href="{repo_url}" target="_blank" rel="noopener noreferrer">{html.escape(p['name'])}</a>
            <span class="tag-pill">{html.escape(tag)}</span>
          </div>
          <p class="project-desc">{html.escape(p['en'])}</p>
          <p class="project-desc-vi">{html.escape(p['vi'])}</p>
          <div class="meta-tags">{stack_html}</div>
        </div>
        <div class="project-actions">
          <a class="action-link" href="{rel_url}" target="_blank" rel="noopener noreferrer">Release {html.escape(tag)} ↓</a>
          <a class="action-link subtle" href="{repo_url}" target="_blank" rel="noopener noreferrer">Source ↗</a>
        </div>
      </article>"""
        )

    packs_html = "".join(
        f'<a href="https://github.com/{USERNAME}/{repo}" target="_blank" rel="noopener noreferrer">{html.escape(lbl)} ↗</a>'
        for repo, lbl in COMMUNITY_PACKS
    )

    all_tags = sorted({t for p in posts for t in p["tags"]})
    tag_chips = ['<button type="button" class="chip active" data-note-tag="all">All</button>'] + [
        f'<button type="button" class="chip" data-note-tag="{html.escape(t)}">#{html.escape(t)}</button>'
        for t in all_tags
    ]

    content = f"""    <section class="hero">
      <div class="hero-scrim" aria-hidden="true"></div>
      <div class="container hero-grid">
        <div class="hero-left">
          <span class="ghost-164" aria-hidden="true">164</span>
          <p class="eyebrow"><span class="live-dot" aria-hidden="true"></span>NGUYENTUNG164 · VIETNAM · UTC+7 · SINCE {tel['since_year']}</p>
          <div class="identity-row">
            <div class="viewfinder">
              <span class="vf-corner vf-tl" aria-hidden="true"></span>
              <span class="vf-corner vf-tr" aria-hidden="true"></span>
              <span class="vf-corner vf-bl" aria-hidden="true"></span>
              <span class="vf-corner vf-br" aria-hidden="true"></span>
              <h1 class="wordmark">Tùng</h1>
            </div>
            <div class="role-block">
              <p class="role-title">Native Desktop &amp; Dev Tooling</p>
              <p class="role-stack">Rust (GPUI / Tauri) · TypeScript · Python</p>
              <div class="role-rule" aria-hidden="true"></div>
            </div>
          </div>
          <p class="bio-en">Building <strong>native desktop apps</strong> (Win · macOS · Linux), <strong>SVN/Git tools</strong> &amp; <strong>AI localization</strong>.</p>
          <p class="bio-vi">Phần mềm đa nền tảng gọn nhẹ (Windows · macOS · Linux), tối ưu tốc độ cục bộ.</p>
          <div class="hero-actions">
            <a class="btn btn-primary" href="#work">Selected Work ↓</a>
            <a class="btn" href="blog/">Tech Notes ({len(posts)}) →</a>
            <a class="btn" href="https://github.com/{USERNAME}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
          </div>
        </div>

        <aside class="hero-right">
{render_activity_svg(tel)}
          <div class="kpi-strip">
            <div>
              <div class="kpi-val">{tel['total_releases']}</div>
              <div class="kpi-lbl">Releases</div>
            </div>
            <div>
              <div class="kpi-val">{tel['years']}+ yrs</div>
              <div class="kpi-lbl">On GitHub</div>
            </div>
            <div>
              <div class="kpi-val">3</div>
              <div class="kpi-lbl">Desktop Engines</div>
            </div>
          </div>
        </aside>
      </div>
      <div class="container webgl-caption" aria-hidden="true">
        <span>WEBGL · SCROLL-CHOREOGRAPHED 3D · MOVE / CLICK / SCROLL</span>
      </div>
    </section>

    <div class="container"><div class="hairline-divider"></div></div>

    <section id="work" class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <p class="section-kicker">01 / Portfolio · Selected Public Work</p>
            <h2 class="section-title">Sản phẩm &amp; Công cụ mã nguồn mở</h2>
          </div>
          <div class="filter-bar" role="group" aria-label="Filter projects">
            <button type="button" class="chip active" data-project-filter="all">All</button>
            <button type="button" class="chip" data-project-filter="desktop">Desktop</button>
            <button type="button" class="chip" data-project-filter="tooling">Dev Tooling</button>
            <button type="button" class="chip" data-project-filter="ai">AI &amp; Localization</button>
          </div>
        </div>
        <div class="project-list">
{chr(10).join(project_rows)}
        </div>
        <div class="packs-bar">
          <span>COMMUNITY PACKS:</span>
          {packs_html}
        </div>
      </div>
    </section>

    <div class="container"><div class="hairline-divider"></div></div>

    <section id="notes" class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <p class="section-kicker">02 / Engineering Notes · Markdown Blog</p>
            <h2 class="section-title">Ghi chú kỹ thuật</h2>
          </div>
          <div class="notes-controls">
            <input id="note-search" class="search-input" type="search" placeholder="Filter notes... (/)" aria-label="Filter notes" />
            <div class="filter-bar" role="group" aria-label="Filter note tags">
              {''.join(tag_chips)}
            </div>
          </div>
        </div>
        <div class="note-list">
{render_note_rows(posts, prefix="")}
        </div>
        <p id="notes-empty" class="empty-state">Không tìm thấy ghi chú phù hợp.</p>
      </div>
    </section>

    <div class="container"><div class="hairline-divider"></div></div>

    <section id="stack" class="section">
      <div class="container">
        <div class="section-head">
          <div>
            <p class="section-kicker">03 / Stack &amp; Craft</p>
            <h2 class="section-title">Nguyên tắc &amp; Công nghệ cốt lõi</h2>
          </div>
        </div>
        <div class="two-col reveal">
          <div class="principle-list">
            <div class="principle">
              <h3>01 · Local-First Speed</h3>
              <p>Ưu tiên phản hồi tức thì, khởi động nhanh và chiếm ít tài nguyên trên máy người dùng thay vì phụ thuộc đám mây nặng nề.</p>
            </div>
            <div class="principle">
              <h3>02 · Cross-Platform Native</h3>
              <p>Chọn đúng engine cho từng bài toán — Rust + GPUI cho hiệu năng tối đa, Tauri v2 &amp; TypeScript khi cần giao diện phong phú đa hệ điều hành.</p>
            </div>
            <div class="principle">
              <h3>03 · Practical AI Automation</h3>
              <p>Đặt AI vào đúng khâu lặp lại (diff review, dịch thuật có bảo vệ placeholder) kèm cơ chế xác thực và sao lưu an toàn.</p>
            </div>
          </div>
          <div class="spec-table">
            <div class="spec-row">
              <span class="spec-key">Native UI</span>
              <span class="spec-val">Rust · GPUI · Tauri v2 · Electron</span>
            </div>
            <div class="spec-row">
              <span class="spec-key">Frontend</span>
              <span class="spec-val">TypeScript · React 19 · Vite · shadcn/ui</span>
            </div>
            <div class="spec-row">
              <span class="spec-key">AI &amp; Data</span>
              <span class="spec-val">Python · Gemini API · OpenAI · SQLite</span>
            </div>
            <div class="spec-row">
              <span class="spec-key">Platforms</span>
              <span class="spec-val">Windows · macOS · Linux</span>
            </div>
            <div class="spec-row">
              <span class="spec-key">Workflow</span>
              <span class="spec-val">Git · Subversion · pnpm · PowerShell</span>
            </div>
          </div>
        </div>
      </div>
    </section>"""
    return base_shell(
        title="Tùng (@nguyentung164) — Native Desktop & Dev Tooling",
        description="Portfolio, open-source releases, and engineering notes by Tùng (@nguyentung164) — Rust (GPUI / Tauri), TypeScript & Python.",
        root_rel="",
        active_nav="home",
        content=content,
    )


def render_blog_index(posts):
    all_tags = sorted({t for p in posts for t in p["tags"]})
    tag_chips = ['<button type="button" class="chip active" data-note-tag="all">All</button>'] + [
        f'<button type="button" class="chip" data-note-tag="{html.escape(t)}">#{html.escape(t)}</button>'
        for t in all_tags
    ]
    content = f"""    <section class="section">
      <div class="container">
        <a class="back-link" href="../">← Trang chủ</a>
        <div class="section-head">
          <div>
            <p class="section-kicker">Engineering Notes · {len(posts)} bài viết</p>
            <h1 class="section-title">Ghi chú kỹ thuật &amp; Nhật ký phát triển</h1>
          </div>
          <div class="notes-controls">
            <input id="note-search" class="search-input" type="search" placeholder="Tìm bài viết... (/)" aria-label="Search notes" />
            <div class="filter-bar">{''.join(tag_chips)}</div>
          </div>
        </div>
        <div class="note-list">
{render_note_rows(posts, prefix="../")}
        </div>
        <p id="notes-empty" class="empty-state">Không tìm thấy ghi chú phù hợp.</p>
      </div>
    </section>"""
    return base_shell(
        title="Engineering Notes — Tùng (@nguyentung164)",
        description="Technical notes on Rust, GPUI, Tauri v2, desktop tooling, and AI localization workflows.",
        root_rel="../",
        active_nav="blog",
        content=content,
    )


def render_post_page(post, prev_post, next_post):
    tags_html = "".join(f'<span class="tag-pill">#{html.escape(t)}</span>' for t in post["tags"])
    prev_link = f'<a href="../{prev_post["slug"]}/">← {html.escape(prev_post["title"])}</a>' if prev_post else "<span></span>"
    next_link = f'<a href="../{next_post["slug"]}/">{html.escape(next_post["title"])} →</a>' if next_post else "<span></span>"

    content = f"""    <article class="container article-wrap">
      <a class="back-link" href="../">← Tất cả ghi chú</a>
      <div class="article-meta">
        <span>{html.escape(post['date'])}</span>
        <span>·</span>
        <span>{post['read_mins']} phút đọc</span>
        {tags_html}
      </div>
      <h1 class="article-title">{html.escape(post['title'])}</h1>
      <p class="article-lead">{html.escape(post['summary'])}</p>
      <div class="prose">
{post['body_html']}
      </div>
      <nav class="article-nav" aria-label="Article navigation">
        {prev_link}
        {next_link}
      </nav>
    </article>"""
    return base_shell(
        title=f"{post['title']} — Tùng (@nguyentung164)",
        description=post["summary"],
        root_rel="../../",
        active_nav="blog",
        content=content,
    )


def render_rss(posts):
    items = []
    for p in posts:
        link = f"{SITE_URL}/blog/{p['slug']}/"
        items.append(
            f"""    <item>
      <title>{html.escape(p['title'])}</title>
      <link>{link}</link>
      <guid>{link}</guid>
      <pubDate>{html.escape(p['date'])}</pubDate>
      <description>{html.escape(p['summary'])}</description>
    </item>"""
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Tùng (@nguyentung164) — Engineering Notes</title>
    <link>{SITE_URL}</link>
    <description>Native Desktop &amp; Dev Tooling — Rust (GPUI / Tauri), TypeScript &amp; Python.</description>
{chr(10).join(items)}
  </channel>
</rss>
"""


def render_404():
    content = """    <section class="section">
      <div class="container" style="padding: 40px 0;">
        <p class="section-kicker">404 / NOT FOUND</p>
        <h1 class="section-title" style="margin-bottom: 14px;">Không tìm thấy trang này</h1>
        <p style="color: var(--fg-muted); margin-bottom: 24px;">Đường dẫn có thể đã thay đổi hoặc bài viết chưa được xuất bản.</p>
        <a class="btn btn-primary" href="/">← Quay về trang chủ</a>
      </div>
    </section>"""
    return base_shell(
        title="404 — Tùng (@nguyentung164)",
        description="Page not found.",
        root_rel="/",
        active_nav="",
        content=content,
    )


def main():
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(STATIC_DIR, DIST_DIR / "static")
    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")

    tel = fetch_github_telemetry()
    posts = load_posts()

    (DIST_DIR / "index.html").write_text(render_home(tel, posts), encoding="utf-8")
    (DIST_DIR / "404.html").write_text(render_404(), encoding="utf-8")
    (DIST_DIR / "feed.xml").write_text(render_rss(posts), encoding="utf-8")

    blog_dir = DIST_DIR / "blog"
    blog_dir.mkdir(parents=True, exist_ok=True)
    (blog_dir / "index.html").write_text(render_blog_index(posts), encoding="utf-8")

    for i, post in enumerate(posts):
        pdir = blog_dir / post["slug"]
        pdir.mkdir(parents=True, exist_ok=True)
        prev_post = posts[i + 1] if i + 1 < len(posts) else None
        next_post = posts[i - 1] if i - 1 >= 0 else None
        (pdir / "index.html").write_text(render_post_page(post, prev_post, next_post), encoding="utf-8")

    print(f"Built site into {DIST_DIR} ({len(posts)} posts, {tel['total_releases']} releases)")


if __name__ == "__main__":
    main()
