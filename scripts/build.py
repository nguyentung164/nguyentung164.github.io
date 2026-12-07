import html
import json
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

WALLPAPERS = {
    "yosemite": "https://images.unsplash.com/photo-1757386117955-c491ad384a26?w=1800&q=82&auto=format&fit=crop",
    "sequoia": "https://images.unsplash.com/photo-1768684160371-566aadb7785e?w=1800&q=82&auto=format&fit=crop",
    "mono": "https://images.unsplash.com/photo-1762291834384-09118dda091d?w=1800&q=82&auto=format&fit=crop",
    "studio": "https://images.unsplash.com/photo-1510519138101-570d1dca3d66?w=1800&q=82&auto=format&fit=crop",
}

WALLPAPER_THUMBS = {
    "yosemite": "https://images.unsplash.com/photo-1757386117955-c491ad384a26?w=240&q=70&auto=format&fit=crop",
    "sequoia": "https://images.unsplash.com/photo-1768684160371-566aadb7785e?w=240&q=70&auto=format&fit=crop",
    "mono": "https://images.unsplash.com/photo-1762291834384-09118dda091d?w=240&q=70&auto=format&fit=crop",
    "studio": "https://images.unsplash.com/photo-1510519138101-570d1dca3d66?w=240&q=70&auto=format&fit=crop",
}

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

DEFAULT_HOURS_24 = [14, 20, 12, 5, 2, 0, 0, 1, 4, 7, 9, 8, 5, 6, 8, 10, 7, 5, 4, 6, 9, 11, 13, 16]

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
        "total_commits": 106,
        "proj_months": [MONTH_INITIALS[m - 1] for _, m in months_window],
        "proj_range": format_month_range(months_window),
        "proj_matrix": [
            ["gamevault", [0, 0, 0, 0, 0, 0, 0, 3, 4]],
            ["honey-badger", [9, 24, 17, 14, 5, 0, 2, 0, 0]],
            ["localization", [0, 0, 0, 0, 28, 0, 0, 0, 0]],
        ],
        "hours_24": DEFAULT_HOURS_24,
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
        hours_24 = [0] * 24
        cutoff_1y = now_vn - timedelta(days=365)
        total_commits_1y = 0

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
                if dt >= cutoff_1y:
                    total_commits_1y += 1
                    hours_24[dt.hour] += 1
                if latest_dt is None or dt > latest_dt:
                    latest_dt = dt
                col = month_to_col.get((dt.year, dt.month))
                if col is not None:
                    row[col] += 1
            if sum(row) > 0 and latest_dt is not None:
                lbl = REPO_ALIASES.get(rname.lower(), rname if len(rname) <= 13 else rname[:12] + "…")
                repo_rows.append((latest_dt, lbl, row))

        repo_rows.sort(key=lambda item: item[0], reverse=True)
        proj_matrix = [[lbl, row] for _, lbl, row in repo_rows[:3]] or fallback["proj_matrix"]
        return {
            "since_year": since_year,
            "years": max(1, now_vn.year - since_year),
            "total_releases": total_releases or fallback["total_releases"],
            "total_commits": total_commits_1y or fallback["total_commits"],
            "proj_months": [MONTH_INITIALS[m - 1] for _, m in months_window],
            "proj_range": format_month_range(months_window),
            "proj_matrix": proj_matrix,
            "hours_24": hours_24 if sum(hours_24) > 0 else DEFAULT_HOURS_24,
            "releases_by_repo": releases_by_repo,
        }
    except Exception as exc:
        print(f"[warn] GitHub API fallback used: {exc}")
        return fallback


# Lightweight zero-dependency Markdown renderer
def render_inline(text: str) -> str:
    tokens = []

    def stash_code(match):
        idx = len(tokens)
        tokens.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)
    text = html.escape(text)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        text,
    )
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
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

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

        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            out.append(f"<h{lvl}>{render_inline(hm.group(2))}</h{lvl}>")
            i += 1
            continue

        if re.match(r"^[-*_]{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        if stripped.startswith(">"):
            bq = []
            while i < n and lines[i].strip().startswith(">"):
                bq.append(lines[i].strip().lstrip(">").strip())
                i += 1
            joined_bq = " ".join(bq)
            out.append(f"<blockquote><p>{render_inline(joined_bq)}</p></blockquote>")
            continue

        if re.match(r"^[-*]\s+", stripped):
            items = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                item_txt = re.sub(r"^[-*]\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_txt)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{render_inline(item_txt)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        para = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("```", "#", ">", "- ", "* ")) or re.match(r"^\d+\.\s+", nxt):
                break
            para.append(nxt)
            i += 1
        joined_para = " ".join(para)
        out.append(f"<p>{render_inline(joined_para)}</p>")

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


def build_os_payload(tel, posts, is_preview=False):
    rel_map = tel["releases_by_repo"]
    enriched = []
    for p in PROJECTS:
        live = rel_map.get(p["repo"], {})
        enriched.append({
            "repo": p["repo"],
            "name": p["name"],
            "categories": p["categories"],
            "stack": p["stack"],
            "en": p["en"],
            "vi": p["vi"],
            "tag": live.get("tag") or p["default_tag"],
            "releases": live.get("count") or p["default_releases"],
            "repo_url": f"https://github.com/{USERNAME}/{p['repo']}",
            "release_url": live.get("url") or f"https://github.com/{USERNAME}/{p['repo']}/releases",
        })
    packs = [
        {"repo": repo, "label": lbl, "url": f"https://github.com/{USERNAME}/{repo}"}
        for repo, lbl in COMMUNITY_PACKS
    ]
    return {
        "is_preview": is_preview,
        "username": USERNAME,
        "projects": enriched,
        "community_packs": packs,
        "posts": posts,
        "telemetry": {
            "since_year": tel["since_year"],
            "years": tel["years"],
            "total_releases": tel["total_releases"],
            "total_commits": tel["total_commits"],
            "proj_range": tel["proj_range"],
            "proj_matrix": tel["proj_matrix"],
            "hours_24": tel["hours_24"],
        },
    }


def render_desktop_markup(tel, posts, is_preview=False):
    payload = build_os_payload(tel, posts, is_preview=is_preview)
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    rss_href = f"{SITE_URL}/feed.xml" if is_preview else "feed.xml"
    blog_href = f"{SITE_URL}/blog/" if is_preview else "blog/"
    github_url = f"https://github.com/{USERNAME}"

    return f"""<div class="mac-screen" id="macScreen">
  <!-- Dynamic Wallpaper Stack -->
  <div class="mac-wallpapers" aria-hidden="true">
    <img class="mac-wp active" data-wp="yosemite" src="{WALLPAPERS['yosemite']}" alt="" />
    <img class="mac-wp" data-wp="sequoia" src="{WALLPAPERS['sequoia']}" alt="" />
    <img class="mac-wp" data-wp="mono" src="{WALLPAPERS['mono']}" alt="" />
    <img class="mac-wp" data-wp="studio" src="{WALLPAPERS['studio']}" alt="" />
    <div class="mac-wp-scrim"></div>
  </div>

  <!-- Authentic macOS Sequoia Top Menu Bar -->
  <header class="mac-menubar" role="menubar">
    <div class="mb-left">
      <button type="button" class="mb-btn mb-brand" data-menu="apple" aria-label="tungOS Menu">
        <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M2 5V2h3M11 2h3v3M2 11v3h3M11 14h3v-3"/><circle cx="8" cy="8" r="2.2" fill="currentColor" stroke="none"/></svg>
        <span>164</span>
      </button>
      <button type="button" class="mb-btn mb-app-name" id="mbActiveApp" data-menu="file">Portfolio</button>
      <button type="button" class="mb-btn mb-hide-sm" data-menu="file">File</button>
      <button type="button" class="mb-btn mb-hide-sm" data-menu="view">View</button>
      <button type="button" class="mb-btn mb-hide-sm" data-menu="window">Window</button>
    </div>

    <div class="mb-right">
      <button type="button" class="mb-btn mb-icon-btn" id="mbThemeBtn" title="Switch Dark / Light Mode" aria-label="Toggle Dark / Light">
        <svg id="mbThemeIcon" width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><circle cx="8" cy="8" r="2.8"/><path d="M8 1.6v1.5M8 12.9v1.5M1.6 8h1.5M12.9 8h1.5M3.5 3.5l1.1 1.1M11.4 11.4l1.1 1.1M12.5 3.5l-1.1 1.1M4.6 11.4l-1.1 1.1"/></svg>
      </button>
      <button type="button" class="mb-btn mb-icon-btn" id="mbSpotBtn" title="Spotlight Search (⌘K)" aria-label="Spotlight">
        <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round"><circle cx="7" cy="7" r="4.6"/><path d="m10.5 10.5 3.3 3.3"/></svg>
      </button>
      <button type="button" class="mb-btn mb-icon-btn" id="mbCCBtn" title="Control Center" aria-label="Control Center">
        <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><rect x="1.5" y="2.5" width="13" height="4.5" rx="2.25"/><circle cx="11.2" cy="4.75" r="1.4" fill="currentColor" stroke="none"/><rect x="1.5" y="9" width="13" height="4.5" rx="2.25"/><circle cx="4.8" cy="11.25" r="1.4" fill="currentColor" stroke="none"/></svg>
      </button>
      <span class="mb-btn mb-hide-sm" style="cursor:default;opacity:.88;padding:0 5px;" aria-hidden="true">
        <svg width="14" height="12" viewBox="0 0 16 12" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><path d="M1.5 4.2a9.5 9.5 0 0 1 13 0M4.2 7a6 6 0 0 1 7.6 0M6.8 9.8a2.4 2.4 0 0 1 2.4 0"/></svg>
      </span>
      <span class="mb-clock" id="mbClock">Mon Dec 7  01:00</span>
    </div>
  </header>

  <!-- Menu Bar Dropdowns -->
  <div class="mac-menu-pop" id="menu-apple">
    <button type="button" class="mp-item" data-action="open:about"><span>About This Mac</span></button>
    <div class="mp-sep"></div>
    <button type="button" class="mp-item" data-action="toggle-theme"><span>Switch Dark / Light</span><span class="mp-kbd">⌥T</span></button>
    <button type="button" class="mp-item" data-action="next-wp"><span>Next Wallpaper</span></button>
    <div class="mp-sep"></div>
    <button type="button" class="mp-item" data-action="reset"><span>Reset Desktop Layout</span></button>
    <a class="mp-item" href="{github_url}" target="_blank" rel="noopener noreferrer"><span>GitHub Profile ↗</span></a>
  </div>

  <div class="mac-menu-pop" id="menu-file">
    <button type="button" class="mp-item" data-action="open:portfolio"><span>Open Portfolio</span><span class="mp-kbd">⌘1</span></button>
    <button type="button" class="mp-item" data-action="open:notes"><span>Open Notes.md</span><span class="mp-kbd">⌘2</span></button>
    <button type="button" class="mp-item" data-action="open:terminal"><span>New Terminal Window</span><span class="mp-kbd">⌘3</span></button>
    <button type="button" class="mp-item" data-action="open:activity"><span>Activity Monitor</span><span class="mp-kbd">⌘4</span></button>
    <div class="mp-sep"></div>
    <a class="mp-item" href="{blog_href}" {'target="_blank" rel="noopener noreferrer"' if is_preview else ''}><span>Standalone Blog Index ↗</span></a>
    <a class="mp-item" href="{rss_href}" {'target="_blank" rel="noopener noreferrer"' if is_preview else ''}><span>RSS Feed ↗</span></a>
  </div>

  <div class="mac-menu-pop" id="menu-view">
    <button type="button" class="mp-item" data-action="spotlight"><span>Spotlight Search</span><span class="mp-kbd">⌘K</span></button>
    <button type="button" class="mp-item" data-action="toggle-theme"><span>Toggle Appearance</span></button>
    <button type="button" class="mp-item" data-action="next-wp"><span>Cycle Wallpaper</span></button>
  </div>

  <div class="mac-menu-pop" id="menu-window">
    <button type="button" class="mp-item" data-action="tile"><span>Tile Side-by-Side</span></button>
    <button type="button" class="mp-item" data-action="reset"><span>Arrange Default</span></button>
    <div class="mp-sep"></div>
    <button type="button" class="mp-item" data-action="close-all"><span>Hide All Windows</span></button>
  </div>

  <!-- Control Center Popover -->
  <div class="mac-cc" id="macCC">
    <div class="cc-tile">
      <div class="cc-label"><span>Appearance</span><span class="mono" style="opacity:.6">tungOS 1.64</span></div>
      <div class="cc-row-2">
        <button type="button" class="cc-pill-btn active" id="ccDarkBtn">
          <span class="cc-circle"><svg width="11" height="11" viewBox="0 0 16 16" fill="currentColor"><path d="M13.5 10.2A5.8 5.8 0 0 1 5.8 2.5a6.2 6.2 0 1 0 7.7 7.7Z"/></svg></span>
          <span>Dark</span>
        </button>
        <button type="button" class="cc-pill-btn" id="ccLightBtn">
          <span class="cc-circle"><svg width="11" height="11" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="8" cy="8" r="2.7"/><path d="M8 1.8v1.5M8 12.7v1.5M1.8 8h1.5M12.7 8h1.5M3.6 3.6l1.1 1.1M11.3 11.3l1.1 1.1M12.4 3.6l-1.1 1.1M4.7 11.3l-1.1 1.1"/></svg></span>
          <span>Light</span>
        </button>
      </div>
    </div>

    <div class="cc-tile">
      <div class="cc-label"><span>Dynamic Wallpaper</span></div>
      <div class="cc-wp-grid">
        <button type="button" class="cc-wp-btn active" data-wp="yosemite">
          <img class="cc-wp-thumb" src="{WALLPAPER_THUMBS['yosemite']}" alt="Yosemite" />
          <span>Yosemite</span>
        </button>
        <button type="button" class="cc-wp-btn" data-wp="sequoia">
          <img class="cc-wp-thumb" src="{WALLPAPER_THUMBS['sequoia']}" alt="Sequoia" />
          <span>Sequoia</span>
        </button>
        <button type="button" class="cc-wp-btn" data-wp="mono">
          <img class="cc-wp-thumb" src="{WALLPAPER_THUMBS['mono']}" alt="Mono" />
          <span>Mono</span>
        </button>
        <button type="button" class="cc-wp-btn" data-wp="studio">
          <img class="cc-wp-thumb" src="{WALLPAPER_THUMBS['studio']}" alt="Studio" />
          <span>Studio</span>
        </button>
      </div>
    </div>

    <div class="cc-row-2">
      <button type="button" class="cc-pill-btn" id="ccRainBtn">
        <span class="cc-circle"><svg width="11" height="11" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M4.5 9.5A3.2 3.2 0 1 1 6 3.4a4 4 0 0 1 7.4 2.4 2.6 2.6 0 0 1-.4 5.2H4.5Z"/><path d="M5.5 12.2 4.8 14M8.5 12.2 7.8 14M11.5 12.2 10.8 14"/></svg></span>
        <span>Rain Audio</span>
      </button>
      <button type="button" class="cc-pill-btn active" id="ccWidgetsBtn">
        <span class="cc-circle"><svg width="11" height="11" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2" y="2" width="5" height="5" rx="1.4"/><rect x="9" y="2" width="5" height="5" rx="1.4"/><rect x="2" y="9" width="12" height="5" rx="1.4"/></svg></span>
        <span>Widgets</span>
      </button>
    </div>
  </div>

  <!-- Desktop Right-Click Context Menu -->
  <div class="mac-menu-pop" id="macCtxMenu">
    <button type="button" class="mp-item" data-action="open:portfolio"><span>Open Portfolio</span></button>
    <button type="button" class="mp-item" data-action="open:notes"><span>Open Notes.md</span></button>
    <button type="button" class="mp-item" data-action="open:terminal"><span>New Terminal</span></button>
    <button type="button" class="mp-item" data-action="open:activity"><span>Activity Monitor</span></button>
    <div class="mp-sep"></div>
    <button type="button" class="mp-item" data-action="next-wp"><span>Change Wallpaper</span></button>
    <button type="button" class="mp-item" data-action="toggle-theme"><span>Switch Dark / Light</span></button>
    <button type="button" class="mp-item" data-action="tile"><span>Tile Windows</span></button>
    <div class="mp-sep"></div>
    <button type="button" class="mp-item" data-action="open:about"><span>About This Mac</span></button>
  </div>

  <!-- Desktop Workspace -->
  <main class="mac-desktop" id="macDesktop">
    <div class="mac-snap-ghost" id="macSnapGhost" aria-hidden="true"></div>

    <!-- Translucent macOS Desktop Widgets (Top-Right) -->
    <aside class="mac-widgets" id="macWidgets" aria-label="Desktop Widgets">
      <div class="mac-widget" data-launch="about" title="About Tùng · 164">
        <div class="w-kicker"><span>TÙNG // 164</span><span>VIETNAM</span></div>
        <div class="w-clock-big" id="widgetClock">01:00</div>
        <div class="w-sub" id="widgetDate">Mon, Dec 7 · UTC+7</div>
        <div class="w-pill"><span class="w-live-dot"></span>{tel['total_releases']} Releases · Peak 01:00</div>
      </div>

      <div class="mac-widget" data-launch="activity" title="Open Activity Monitor">
        <div class="w-kicker"><span>PROJECT ACTIVITY</span><span>{html.escape(tel['proj_range'])}</span></div>
        <div id="widgetMatrix"></div>
      </div>
    </aside>

    <!-- Classic macOS Desktop Icons (Bottom-Right) -->
    <div class="mac-desk-icons">
      <button type="button" class="desk-icon" data-launch="notes" title="Open Engineering Notes">
        <svg width="42" height="42" viewBox="0 0 48 48" fill="none">
          <rect x="6" y="12" width="36" height="28" rx="6" fill="url(#macFolderBody)"/>
          <path d="M6 16a5 5 0 0 1 5-5h9.5l3.5 4H37a5 5 0 0 1 5 5v1H6v-5Z" fill="url(#macFolderTop)"/>
          <rect x="6.5" y="19.5" width="35" height="20" rx="5.5" stroke="rgba(255,255,255,0.38)"/>
          <defs>
            <linearGradient id="macFolderTop" x1="24" y1="11" x2="24" y2="21" gradientUnits="userSpaceOnUse"><stop stop-color="#79d2ff"/><stop offset="1" stop-color="#35a6f5"/></linearGradient>
            <linearGradient id="macFolderBody" x1="24" y1="18" x2="24" y2="40" gradientUnits="userSpaceOnUse"><stop stop-color="#5ec2ff"/><stop offset="1" stop-color="#1982e8"/></linearGradient>
          </defs>
        </svg>
        <span>Notes ({len(posts)})</span>
      </button>
    </div>

    <!-- WINDOW 1: PORTFOLIO.APP (macOS Finder / App Store Window) -->
    <section class="mac-win focused" id="win-portfolio" data-win="portfolio" aria-label="Portfolio">
      <div class="mac-titlebar" data-drag="portfolio">
        <div class="mac-lights">
          <button type="button" class="tl tl-close" data-target="portfolio" aria-label="Close">×</button>
          <button type="button" class="tl tl-min" data-target="portfolio" aria-label="Minimize">−</button>
          <button type="button" class="tl tl-zoom" data-target="portfolio" aria-label="Zoom">⤢</button>
        </div>
        <span class="mac-win-title">Portfolio — Shipped Software</span>
        <div class="mac-tb-right">
          <span class="mono" style="font-size:10px;color:var(--mac-fg-3);">Win · macOS · Linux</span>
        </div>
      </div>
      <div class="mac-win-body">
        <div class="pf-split">
          <aside class="pf-sidebar">
            <div class="sb-sec">Library</div>
            <button type="button" class="sb-item active" data-cat="all"><span>All Shipped</span><span class="sb-count">4</span></button>
            <button type="button" class="sb-item" data-cat="desktop"><span>Rust &amp; Native</span><span class="sb-count">3</span></button>
            <button type="button" class="sb-item" data-cat="tooling"><span>Dev Tooling</span><span class="sb-count">1</span></button>
            <button type="button" class="sb-item" data-cat="ai"><span>AI &amp; Local</span><span class="sb-count">1</span></button>
            <button type="button" class="sb-item" data-cat="community"><span>VN Packs</span><span class="sb-count">2</span></button>
            <div class="sb-sec">Links</div>
            <a class="sb-item" href="{github_url}" target="_blank" rel="noopener noreferrer"><span>GitHub</span><span class="sb-count">↗</span></a>
            <a class="sb-item" href="{blog_href}" {'target="_blank" rel="noopener noreferrer"' if is_preview else ''}><span>Blog Index</span><span class="sb-count">↗</span></a>
            <a class="sb-item" href="{rss_href}" {'target="_blank" rel="noopener noreferrer"' if is_preview else ''}><span>RSS Feed</span><span class="sb-count">↗</span></a>
          </aside>
          <div class="pf-main" id="pfMain"></div>
        </div>
      </div>
      <div class="mac-resize" data-resize="portfolio"></div>
    </section>

    <!-- WINDOW 2: TERMINAL.APP -->
    <section class="mac-win term-win" id="win-terminal" data-win="terminal" aria-label="Terminal">
      <div class="mac-titlebar" data-drag="terminal">
        <div class="mac-lights">
          <button type="button" class="tl tl-close" data-target="terminal" aria-label="Close">×</button>
          <button type="button" class="tl tl-min" data-target="terminal" aria-label="Minimize">−</button>
          <button type="button" class="tl tl-zoom" data-target="terminal" aria-label="Zoom">⤢</button>
        </div>
        <span class="mac-win-title mono">tung@macbook-164 — -zsh</span>
        <div class="mac-tb-right"></div>
      </div>
      <div class="mac-win-body">
        <div class="term-body">
          <div class="term-out" id="termOut"></div>
          <div class="term-chips">
            <button type="button" class="term-chip" data-cmd="neofetch">neofetch</button>
            <button type="button" class="term-chip" data-cmd="projects">projects</button>
            <button type="button" class="term-chip" data-cmd="open notes">open notes</button>
            <button type="button" class="term-chip" data-cmd="wallpaper next">wallpaper</button>
            <button type="button" class="term-chip" id="termThemeChip" data-cmd="theme">light</button>
            <button type="button" class="term-chip" data-cmd="help">help</button>
          </div>
          <form class="term-form" id="termForm" autocomplete="off">
            <span class="term-prompt">~ %</span>
            <input class="term-input" id="termInput" type="text" placeholder="type command &amp; press Enter..." spellcheck="false" />
          </form>
        </div>
      </div>
      <div class="mac-resize" data-resize="terminal"></div>
    </section>

    <!-- WINDOW 3: NOTES.APP (Apple Notes Full Markdown Reader) -->
    <section class="mac-win win-hidden" id="win-notes" data-win="notes" aria-label="Notes">
      <div class="mac-titlebar" data-drag="notes">
        <div class="mac-lights">
          <button type="button" class="tl tl-close" data-target="notes" aria-label="Close">×</button>
          <button type="button" class="tl tl-min" data-target="notes" aria-label="Minimize">−</button>
          <button type="button" class="tl tl-zoom" data-target="notes" aria-label="Zoom">⤢</button>
        </div>
        <span class="mac-win-title">Notes — Engineering Journal</span>
        <div class="mac-tb-right">
          <span class="mono" style="font-size:10px;color:var(--mac-notes-accent);">{len(posts)} Markdown notes</span>
        </div>
      </div>
      <div class="mac-win-body">
        <div class="notes-split">
          <aside class="notes-list-pane">
            <input class="notes-search" id="notesSearch" type="search" placeholder="Search notes..." aria-label="Search notes" />
            <div id="notesList" style="display:flex;flex-direction:column;gap:3px;"></div>
          </aside>
          <article class="notes-reader" id="notesReader"></article>
        </div>
      </div>
      <div class="mac-resize" data-resize="notes"></div>
    </section>

    <!-- WINDOW 4: ACTIVITY MONITOR.APP -->
    <section class="mac-win win-hidden" id="win-activity" data-win="activity" aria-label="Activity Monitor">
      <div class="mac-titlebar" data-drag="activity">
        <div class="mac-lights">
          <button type="button" class="tl tl-close" data-target="activity" aria-label="Close">×</button>
          <button type="button" class="tl tl-min" data-target="activity" aria-label="Minimize">−</button>
          <button type="button" class="tl tl-zoom" data-target="activity" aria-label="Zoom">⤢</button>
        </div>
        <span class="mac-win-title">Activity Monitor — GitHub Signal</span>
        <div class="mac-tb-right">
          <span class="mono" style="font-size:10px;color:var(--mac-green);">● LIVE</span>
        </div>
      </div>
      <div class="mac-win-body">
        <div class="am-body">
          <div class="am-kpis">
            <div class="am-kpi"><div class="am-val">{tel['total_releases']}</div><div class="am-lbl">RELEASES</div></div>
            <div class="am-kpi"><div class="am-val">{tel['total_commits']}</div><div class="am-lbl">COMMITS 1Y</div></div>
            <div class="am-kpi"><div class="am-val">{tel['years']}+</div><div class="am-lbl">YEARS</div></div>
            <div class="am-kpi"><div class="am-val">01:00</div><div class="am-lbl">PEAK UTC+7</div></div>
          </div>
          <div class="am-card">
            <div class="am-card-head"><span>PROJECT ACTIVITY MATRIX</span><span>{html.escape(tel['proj_range'])}</span></div>
            <div id="amMatrix"></div>
          </div>
          <div class="am-card">
            <div class="am-card-head"><span>CODING HOURS 24H (UTC+7)</span><span>WEEKDAY PEAK · TUE</span></div>
            <svg id="amHoursSvg" viewBox="0 0 450 84" width="100%" height="84"></svg>
          </div>
        </div>
      </div>
      <div class="mac-resize" data-resize="activity"></div>
    </section>

    <!-- WINDOW 5: ABOUT THIS MAC -->
    <section class="mac-win win-hidden" id="win-about" data-win="about" aria-label="About This Mac">
      <div class="mac-titlebar" data-drag="about">
        <div class="mac-lights">
          <button type="button" class="tl tl-close" data-target="about" aria-label="Close">×</button>
          <button type="button" class="tl tl-min" data-target="about" aria-label="Minimize">−</button>
          <button type="button" class="tl tl-zoom" data-target="about" aria-label="Zoom">⤢</button>
        </div>
        <span class="mac-win-title">About This Mac</span>
        <div class="mac-tb-right"></div>
      </div>
      <div class="mac-win-body">
        <div class="about-body">
          <div class="about-emblem">164</div>
          <div>
            <div style="font-size:16px;font-weight:700;letter-spacing:-0.02em;">Tùng — tungOS Sequoia</div>
            <div class="mono" style="font-size:10.5px;color:var(--mac-fg-2);margin-top:2px;">@nguyentung164 · Since {tel['since_year']}</div>
          </div>
          <div class="about-specs">
            <div class="spec-line"><span class="spec-k">Focus</span><span class="spec-v">Native Desktop &amp; Dev Tooling</span></div>
            <div class="spec-line"><span class="spec-k">Core Stack</span><span class="spec-v">Rust · GPUI · Tauri · TS · Python</span></div>
            <div class="spec-line"><span class="spec-k">Platforms</span><span class="spec-v">Windows · macOS · Linux</span></div>
            <div class="spec-line"><span class="spec-k">Location</span><span class="spec-v">Vietnam (UTC+7)</span></div>
          </div>
          <div class="pf-detail-actions" style="justify-content:center;margin-top:4px;">
            <a class="mac-btn mac-btn-primary" href="{github_url}" target="_blank" rel="noopener noreferrer">GitHub Profile ↗</a>
            <button type="button" class="mac-btn" data-launch="notes">Read Notes</button>
          </div>
        </div>
      </div>
    </section>

  </main>

  <!-- ICONIC macOS SEQUOIA FLOATING GLASS DOCK (Glossy Squircle Icons) -->
  <div class="mac-dock-wrap">
    <nav class="mac-dock" id="macDock" aria-label="Application Dock">
      <!-- 1. Portfolio (Finder-Style Glossy Blue Squircle) -->
      <button type="button" class="dock-item running" data-app="portfolio" aria-label="Portfolio">
        <span class="dock-tip">Portfolio</span>
        <svg viewBox="0 0 64 64" fill="none">
          <defs>
            <linearGradient id="icFinderL" x1="0" y1="0" x2="0" y2="64"><stop stop-color="#64d2ff"/><stop offset="1" stop-color="#0a84ff"/></linearGradient>
            <linearGradient id="icFinderR" x1="32" y1="0" x2="64" y2="64"><stop stop-color="#f2f7ff"/><stop offset="1" stop-color="#c9dcf5"/></linearGradient>
          </defs>
          <rect width="64" height="64" rx="15" fill="url(#icFinderL)"/>
          <path d="M35 0h14a15 15 0 0 1 15 15v34a15 15 0 0 1-15 15H33c-3-11-4-20-3-29h6c-2-11-3-22-1-35Z" fill="url(#icFinderR)"/>
          <rect x="0.75" y="0.75" width="62.5" height="62.5" rx="14.25" stroke="rgba(255,255,255,0.42)" stroke-width="1.5"/>
          <path d="M20 21v7M44 21v7" stroke="#0d2240" stroke-width="3.6" stroke-linecap="round"/>
          <path d="M18 42c6 6.5 22 6.5 28 0" stroke="#0d2240" stroke-width="3.6" stroke-linecap="round"/>
        </svg>
        <span class="dock-dot"></span>
      </button>

      <!-- 2. Notes (Authentic Apple Notes Squircle) -->
      <button type="button" class="dock-item" data-app="notes" aria-label="Notes">
        <span class="dock-tip">Notes</span>
        <svg viewBox="0 0 64 64" fill="none">
          <defs>
            <linearGradient id="icNotesTop" x1="0" y1="0" x2="0" y2="18"><stop stop-color="#ffdc51"/><stop offset="1" stop-color="#f2a900"/></linearGradient>
          </defs>
          <rect width="64" height="64" rx="15" fill="#fbfbfd"/>
          <path d="M0 15A15 15 0 0 1 15 0h34a15 15 0 0 1 15 15v5H0v-5Z" fill="url(#icNotesTop)"/>
          <line x1="0" y1="20.5" x2="64" y2="20.5" stroke="#d5d8e0" stroke-width="1.2" stroke-dasharray="3 3"/>
          <line x1="12" y1="31" x2="52" y2="31" stroke="#dfe2ea" stroke-width="2" stroke-linecap="round"/>
          <line x1="12" y1="41" x2="52" y2="41" stroke="#dfe2ea" stroke-width="2" stroke-linecap="round"/>
          <line x1="12" y1="51" x2="38" y2="51" stroke="#dfe2ea" stroke-width="2" stroke-linecap="round"/>
          <rect x="0.75" y="0.75" width="62.5" height="62.5" rx="14.25" stroke="rgba(255,255,255,0.55)" stroke-width="1.5"/>
        </svg>
        <span class="dock-dot"></span>
      </button>

      <!-- 3. Terminal (Sleek macOS Terminal Squircle) -->
      <button type="button" class="dock-item running" data-app="terminal" aria-label="Terminal">
        <span class="dock-tip">Terminal</span>
        <svg viewBox="0 0 64 64" fill="none">
          <defs>
            <linearGradient id="icTermFrame" x1="0" y1="0" x2="0" y2="64"><stop stop-color="#d7dce6"/><stop offset="1" stop-color="#7c8394"/></linearGradient>
            <linearGradient id="icTermBg" x1="0" y1="6" x2="0" y2="58"><stop stop-color="#22252e"/><stop offset="1" stop-color="#111319"/></linearGradient>
          </defs>
          <rect width="64" height="64" rx="15" fill="url(#icTermFrame)"/>
          <rect x="4" y="4" width="56" height="56" rx="11.5" fill="url(#icTermBg)"/>
          <path d="M16 22 26 30 16 38" stroke="#f4f6fa" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>
          <line x1="30" y1="38" x2="46" y2="38" stroke="#30d158" stroke-width="3.6" stroke-linecap="round"/>
        </svg>
        <span class="dock-dot"></span>
      </button>

      <!-- 4. Activity Monitor (Glossy Dark ECG Squircle) -->
      <button type="button" class="dock-item" data-app="activity" aria-label="Activity Monitor">
        <span class="dock-tip">Activity Monitor</span>
        <svg viewBox="0 0 64 64" fill="none">
          <defs>
            <linearGradient id="icActBg" x1="0" y1="0" x2="0" y2="64"><stop stop-color="#2b313e"/><stop offset="1" stop-color="#141820"/></linearGradient>
          </defs>
          <rect width="64" height="64" rx="15" fill="url(#icActBg)"/>
          <path d="M10 35h10l5-15 8 25 6-14 4 4h11" stroke="#30d158" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>
          <rect x="0.75" y="0.75" width="62.5" height="62.5" rx="14.25" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/>
        </svg>
        <span class="dock-dot"></span>
      </button>

      <!-- 5. About 164 (Brushed Titanium Squircle) -->
      <button type="button" class="dock-item" data-app="about" aria-label="About Tùng 164">
        <span class="dock-tip">About 164</span>
        <svg viewBox="0 0 64 64" fill="none">
          <defs>
            <linearGradient id="ic164" x1="0" y1="0" x2="64" y2="64"><stop stop-color="#3c4252"/><stop offset="0.5" stop-color="#1b1e27"/><stop offset="1" stop-color="#0f1117"/></linearGradient>
          </defs>
          <rect width="64" height="64" rx="15" fill="url(#ic164)"/>
          <g stroke="rgba(255,255,255,0.52)" stroke-width="2" stroke-linecap="square">
            <path d="M13 22V13h9M42 13h9v9M13 42v9h9M42 51h9v-9"/>
          </g>
          <text x="32" y="38" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="18" font-weight="700" fill="#f5f7fb">164</text>
          <rect x="0.75" y="0.75" width="62.5" height="62.5" rx="14.25" stroke="rgba(255,255,255,0.34)" stroke-width="1.5"/>
        </svg>
        <span class="dock-dot"></span>
      </button>

      <div class="dock-divider" aria-hidden="true"></div>

      <!-- 6. Spotlight Search -->
      <button type="button" class="dock-item" id="dockSpotBtn" aria-label="Spotlight">
        <span class="dock-tip">Spotlight ⌘K</span>
        <svg viewBox="0 0 64 64" fill="none">
          <defs>
            <linearGradient id="icSpot" x1="0" y1="0" x2="64" y2="64"><stop stop-color="#5e5ce6"/><stop offset="1" stop-color="#0a84ff"/></linearGradient>
          </defs>
          <rect width="64" height="64" rx="15" fill="url(#icSpot)"/>
          <circle cx="29" cy="29" r="11.5" stroke="#fff" stroke-width="3.6"/>
          <path d="m38 38 9.5 9.5" stroke="#fff" stroke-width="3.8" stroke-linecap="round"/>
          <rect x="0.75" y="0.75" width="62.5" height="62.5" rx="14.25" stroke="rgba(255,255,255,0.38)" stroke-width="1.5"/>
        </svg>
      </button>

      <!-- 7. GitHub External -->
      <a class="dock-item" href="{github_url}" target="_blank" rel="noopener noreferrer" aria-label="GitHub">
        <span class="dock-tip">GitHub ↗</span>
        <svg viewBox="0 0 64 64" fill="none">
          <defs>
            <linearGradient id="icGh" x1="0" y1="0" x2="0" y2="64"><stop stop-color="#2c303a"/><stop offset="1" stop-color="#13151b"/></linearGradient>
          </defs>
          <rect width="64" height="64" rx="15" fill="url(#icGh)"/>
          <path fill="#f5f7fb" fill-rule="evenodd" clip-rule="evenodd" d="M32 14c-9.94 0-18 8.06-18 18 0 7.96 5.16 14.7 12.31 17.08.9.17 1.23-.39 1.23-.87 0-.43-.02-1.85-.02-3.36-5.01 1.09-6.06-2.12-6.06-2.12-.82-2.08-2-2.63-2-2.63-1.64-1.12.12-1.1.12-1.1 1.81.13 2.76 1.86 2.76 1.86 1.61 2.75 4.22 1.96 5.25 1.5.16-1.17.63-1.96 1.14-2.41-4-.45-8.2-2-8.2-8.9 0-1.97.7-3.57 1.86-4.83-.19-.46-.81-2.29.18-4.77 0 0 1.52-.49 4.95 1.85a17.2 17.2 0 0 1 9 0c3.44-2.34 4.95-1.85 4.95-1.85.99 2.48.37 4.31.18 4.77 1.16 1.26 1.86 2.86 1.86 4.83 0 6.92-4.21 8.44-8.22 8.89.65.56 1.22 1.65 1.22 3.33 0 2.41-.02 4.35-.02 4.94 0 .48.33 1.05 1.24.87C44.84 46.7 50 39.96 50 32c0-9.94-8.06-18-18-18Z"/>
          <rect x="0.75" y="0.75" width="62.5" height="62.5" rx="14.25" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/>
        </svg>
      </a>
    </nav>
  </div>

  <!-- Spotlight Search Overlay (⌘K) -->
  <div class="mac-spot-overlay" id="macSpotOverlay">
    <div class="mac-spot">
      <div class="spot-input-wrap">
        <svg width="18" height="18" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" style="opacity:.65;flex-shrink:0;"><circle cx="7" cy="7" r="4.8"/><path d="m10.7 10.7 3.4 3.4"/></svg>
        <input class="spot-input" id="spotInput" type="text" placeholder="Spotlight Search — apps, projects, notes, wallpapers..." autocomplete="off" />
      </div>
      <div class="spot-results" id="spotResults"></div>
    </div>
  </div>
</div>
<script id="tungos-data" type="application/json">{safe_json}</script>"""


def render_home(tel, posts):
    markup = render_desktop_markup(tel, posts, is_preview=False)
    return f"""<!DOCTYPE html>
<html lang="vi" data-theme="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Tùng (@nguyentung164) — tungOS Sequoia</title>
  <meta name="description" content="Interactive macOS-inspired desktop portfolio, open-source releases, and engineering notes by Tùng (@nguyentung164) — Rust (GPUI / Tauri), TypeScript &amp; Python." />
  <link rel="icon" type="image/svg+xml" href="static/favicon.svg" />
  <link rel="alternate" type="application/rss+xml" title="Tùng (@nguyentung164) — Engineering Notes" href="feed.xml" />
  <link rel="stylesheet" href="static/tungos.css" />
  <script>
    (function(){{
      var s=localStorage.getItem("theme");
      var l=window.matchMedia&&window.matchMedia("(prefers-color-scheme: light)").matches;
      document.documentElement.setAttribute("data-theme",s||(l?"light":"dark"));
    }})();
  </script>
</head>
<body class="os-body">
{markup}
<script src="static/tungos.js"></script>
</body>
</html>
"""


def blog_shell(*, title: str, description: str, root_rel: str, content: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="vi" data-theme="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}" />
  <link rel="icon" type="image/svg+xml" href="{root_rel}static/favicon.svg" />
  <link rel="alternate" type="application/rss+xml" title="Tùng (@nguyentung164) — Engineering Notes" href="{root_rel}feed.xml" />
  <link rel="stylesheet" href="{root_rel}static/tungos.css" />
  <script>
    (function(){{
      var s=localStorage.getItem("theme");
      var l=window.matchMedia&&window.matchMedia("(prefers-color-scheme: light)").matches;
      document.documentElement.setAttribute("data-theme",s||(l?"light":"dark"));
    }})();
  </script>
</head>
<body class="blog-body">
  <header class="blog-topbar">
    <a class="mac-btn" href="{root_rel}">← tungOS Desktop</a>
    <div style="display:flex;align-items:center;gap:8px;">
      <a class="mac-btn" href="{root_rel}blog/">All Notes</a>
      <a class="mac-btn" href="{root_rel}feed.xml">RSS</a>
      <button type="button" class="mac-btn" id="blogThemeBtn">Dark / Light</button>
    </div>
  </header>
  <main class="blog-wrap">
{content}
  </main>
  <script>
    document.getElementById("blogThemeBtn")?.addEventListener("click", function(){{
      var cur = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
      document.documentElement.setAttribute("data-theme", cur);
      try {{ localStorage.setItem("theme", cur); }} catch(e) {{}}
    }});
    document.querySelectorAll(".copy-btn").forEach(function(btn){{
      btn.addEventListener("click", function(){{
        var code = btn.closest(".code-block")?.querySelector("code")?.textContent || "";
        navigator.clipboard?.writeText(code).catch(function(){{}});
        btn.textContent = "COPIED";
        setTimeout(function(){{ btn.textContent = "COPY"; }}, 1200);
      }});
    }});
  </script>
</body>
</html>
"""


def render_blog_index(posts):
    cards = []
    for p in posts:
        tags_str = " · ".join(f"#{html.escape(t)}" for t in p["tags"])
        cards.append(
            f"""    <a class="blog-card" href="{p['slug']}/">
      <div class="mono" style="font-size:11px;color:var(--mac-notes-accent);margin-bottom:4px;">{html.escape(p['date'])} · {p['read_mins']} min · {tags_str}</div>
      <h2 style="font-size:17px;font-weight:650;letter-spacing:-0.02em;margin-bottom:5px;">{html.escape(p['title'])}</h2>
      <p style="font-size:13px;color:var(--mac-fg-2);line-height:1.55;">{html.escape(p['summary'])}</p>
    </a>"""
        )
    content = f"""    <div class="mono" style="font-size:11px;color:var(--mac-fg-2);margin-bottom:6px;">ENGINEERING NOTES · {len(posts)} ARTICLES</div>
    <h1 style="font-size:28px;font-weight:700;letter-spacing:-0.03em;margin-bottom:20px;">Ghi chú kỹ thuật &amp; Nhật ký phát triển</h1>
{chr(10).join(cards)}"""
    return blog_shell(
        title="Engineering Notes — Tùng (@nguyentung164)",
        description="Technical notes on Rust, GPUI, Tauri v2, desktop tooling, and AI localization workflows.",
        root_rel="../",
        content=content,
    )


def render_post_page(post, prev_post, next_post):
    tags_str = " · ".join(f"#{html.escape(t)}" for t in post["tags"])
    prev_link = f'<a class="mac-btn" href="../{prev_post["slug"]}/">← {html.escape(prev_post["title"])}</a>' if prev_post else "<span></span>"
    next_link = f'<a class="mac-btn" href="../{next_post["slug"]}/">{html.escape(next_post["title"])} →</a>' if next_post else "<span></span>"
    content = f"""    <article>
      <div class="mono" style="font-size:11px;color:var(--mac-notes-accent);margin-bottom:8px;">{html.escape(post['date'])} · {post['read_mins']} phút đọc · {tags_str}</div>
      <h1 style="font-size:28px;font-weight:700;letter-spacing:-0.03em;line-height:1.2;margin-bottom:10px;">{html.escape(post['title'])}</h1>
      <p style="font-size:14.5px;color:var(--mac-fg-2);line-height:1.6;margin-bottom:24px;">{html.escape(post['summary'])}</p>
      <div class="nr-prose" style="font-size:14px;">
{post['body_html']}
      </div>
      <nav style="display:flex;justify-content:space-between;gap:12px;margin-top:34px;padding-top:18px;border-top:0.5px solid var(--mac-hairline);flex-wrap:wrap;">
        {prev_link}
        {next_link}
      </nav>
    </article>"""
    return blog_shell(
        title=f"{post['title']} — Tùng (@nguyentung164)",
        description=post["summary"],
        root_rel="../../",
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
    content = """    <div style="padding:48px 0;">
      <div class="mono" style="font-size:11px;color:var(--mac-fg-2);margin-bottom:8px;">404 / NOT FOUND</div>
      <h1 style="font-size:28px;font-weight:700;letter-spacing:-0.03em;margin-bottom:10px;">Không tìm thấy trang này</h1>
      <p style="color:var(--mac-fg-2);margin-bottom:22px;">Đường dẫn có thể đã thay đổi hoặc bài viết chưa được xuất bản.</p>
      <a class="mac-btn mac-btn-primary" href="/">← Quay về tungOS Desktop</a>
    </div>"""
    return blog_shell(
        title="404 — Tùng (@nguyentung164)",
        description="Page not found.",
        root_rel="/",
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

    print(f"Built tungOS site into {DIST_DIR} ({len(posts)} posts, {tel['total_releases']} releases)")


if __name__ == "__main__":
    main()
