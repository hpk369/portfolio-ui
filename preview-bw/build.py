"""Builds the black-and-white portfolio preview.

Reads data/projects.json and content/notes/*.md and writes plain static files,
so the site works from any static host:

    index.html                 home page
    projects/<slug>.html       one page per project
    notes.html                 Field notes: project write-ups, posts, what's coming
    articles/<slug>.html       one page per write-up or published post

Run again after editing anything in data/ or content/:  python3 build.py
A project with no GIF yet gets its film loop from tools/abstract_gif.py
(needs numpy, Pillow, Playwright and ffmpeg).

Notes are Markdown with a short header:

    ---
    title: The customer side of RAG
    kind: note                  # note, or project for a "How it works" write-up
    project: cinematch          # project write-ups only
    status: planned             # planned, draft or published
    date: 2026-12-08            # publish date, or the planned date
    summary: One line for the list and the page lead.
    tags: RAG, Support
    ---
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
PROJECTS = json.loads((ROOT / "data" / "projects.json").read_text())
BY_SLUG = {p["slug"]: p for p in PROJECTS}
NOTES_DIR = ROOT / "content" / "notes"
ART_DIR = ROOT / "assets" / "media" / "art"

# Demo status is the only colour on the site: live (green), simulated (amber), static (grey).
STATUS_LABEL = {"live": "Live", "sim": "Simulated", "static": "Static"}
TILE = {"feature": "tile--feature", "wide": "tile--wide", "narrow": "tile--narrow"}
NOTE_STATUSES = ("published", "draft", "planned")

EMAIL = "keshruwalaharsh@gmail.com"
LINKEDIN = "https://www.linkedin.com/in/hpk369"
GITHUB = "https://github.com/hpk369"
ARROW = '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
GH = '<svg aria-hidden="true" width="15" height="15" viewBox="0 0 16 16" fill="currentColor"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>'
OUT = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M7 17L17 7M9 7h8v8"/></svg>'


# ---------------------------------------------------------------- shared chrome
def head(title: str, description: str, prefix: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<meta name="color-scheme" content="dark">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E%3Crect width=%2732%27 height=%2732%27 rx=%278%27 fill=%27%230A0A0A%27/%3E%3Ctext x=%2716%27 y=%2722%27 font-family=%27Arial%27 font-weight=%27700%27 font-size=%2716%27 fill=%27%23F2F2F2%27 text-anchor=%27middle%27%3Ehk%3C/text%3E%3C/svg%3E">
<link rel="preload" href="{prefix}assets/fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{prefix}assets/css/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="bg" data-bg aria-hidden="true"></div>
"""


def bar(prefix: str, current: str = "") -> str:
    home = f"{prefix}index.html" if prefix else ""
    notes_attr = ' aria-current="page"' if current == "notes" else ""
    return f"""<header class="wrap bar">
  <nav class="bar__inner" aria-label="Main">
    <a class="bar__mark" href="{home}#top" aria-label="Harsh Keshruwala, home">hk.</a>
    <div class="bar__links">
      <a href="{home}#work">Work</a>
      <a href="{home}#about">About</a>
      <a href="{prefix}notes.html"{notes_attr}>Field notes</a>
      <a href="{home}#contact">Contact</a>
    </div>
    <a class="btn btn--solid btn--small bar__cta" href="{prefix}docs/resume.pdf">Résumé</a>
  </nav>
</header>
"""


def foot(prefix: str) -> str:
    return f"""<footer class="wrap foot">
  <span>Harsh Keshruwala · Windsor, Ontario</span>
  <span>Orb and dither background ported from React Bits · <a href="{prefix}THIRD_PARTY_NOTICES.md">notices</a></span>
</footer>
<script src="{prefix}assets/js/dither.js" defer></script>
<script src="{prefix}assets/js/orb.js" defer></script>
<script src="{prefix}assets/js/site.js" defer></script>
</body>
</html>
"""


def status(p: dict) -> str:
    kind = p.get("status", "static")
    return f'<span class="status status--{kind}">{STATUS_LABEL[kind]}</span>'


# What each classic film scene shows, for screen readers (studio shots describe themselves).
SCENE_ALT = {
    "monoliths": "Stone bars standing like a bar chart in a field at sunset, one of them a mirror",
    "portal": "A person standing in a round gate cut through an orange wall, with the sea beyond",
    "trails": "Long-exposure light trails sweeping over a dark horizon, one orange trail breaking away",
    "screen": "A lone figure on a dune at night, watching a giant glowing screen",
    "meadow": "A mirror ball resting in a mountain meadow, reflecting the clouds",
}


def art_alt(slug: str) -> str:
    """What the project's loop shows, in one sentence."""
    p = BY_SLUG.get(slug, {})
    a = p.get("art") or {}
    if a.get("scene"):
        return SCENE_ALT.get(a["scene"], "")
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import abstract_gif
        _, shot, _ = abstract_gif.art_for(p, PROJECTS)
        return abstract_gif.studio.describe(shot)
    except Exception:
        return f"Generated film-style art for {p.get('title', 'this project')}"


def art(slug: str, prefix: str, cls: str = "art", describe: bool = False) -> str:
    """The project's film loop: the MP4 where there is one (smaller, full colour), else the
    GIF. Visitors who turn on reduced motion get the still (see site.js)."""
    base = ART_DIR / slug
    if not (base.with_suffix(".mp4").exists() or base.with_suffix(".gif").exists()):
        return ""
    src = f"{prefix}assets/media/art/{slug}"
    label = f'role="img" aria-label="{escape(art_alt(slug))}"' if describe else 'aria-hidden="true"'
    if base.with_suffix(".mp4").exists():
        inner = (f'<video autoplay muted loop playsinline preload="metadata" poster="{src}.png" data-loop>'
                 f'<source src="{src}.mp4" type="video/mp4"></video>')
    else:
        inner = f'<img src="{src}.gif" width="640" height="400" alt="" loading="lazy" decoding="async">'
    return f'<div class="{cls} media" {label}>{inner}</div>'


def ensure_art() -> None:
    """Make the film loop for any project that doesn't have one yet."""
    missing = [p for p in PROJECTS if not (ART_DIR / f"{p['slug']}.gif").exists()]
    if not missing:
        return
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import abstract_gif
    except ImportError as err:
        names = ", ".join(p["slug"] for p in missing)
        print(f"No GIFs for {names} ({err}). See tools/abstract_gif.py for what it needs.")
        return
    for p in missing:
        for gif in abstract_gif.write(p, PROJECTS):
            print(f"Made {gif.relative_to(ROOT)}")


# ---------------------------------------------------------------- Markdown (the small subset the notes use)
BLOCK = re.compile(r"^(#{2,4}\s|```|>|\s*[-*]\s|\s*\d+\.\s|\|)")


def inline(text: str) -> str:
    codes: list[str] = []

    def keep(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    text = escape(re.sub(r"`([^`]+)`", keep, text), quote=False)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1" loading="lazy">', text)

    def link(m):
        ext = ' target="_blank" rel="noopener"' if m.group(2).startswith("http") else ""
        return f'<a href="{m.group(2)}"{ext}>{m.group(1)}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub("\x00(\\d+)\x00", lambda m: f"<code>{escape(codes[int(m.group(1))])}</code>", text)


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def markdown(src: str) -> str:
    lines = re.sub(r"<!--.*?-->", "", src, flags=re.S).splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            buf, i = [], i + 1
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{escape(chr(10).join(buf))}</code></pre>")
        elif m := re.match(r"^(#{2,4})\s+(.*)", line):
            level, text = len(m.group(1)), m.group(2).strip()
            anchor = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            out.append(f'<h{level} id="{anchor}">{inline(text)}</h{level}>')
            i += 1
        elif line.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i][1:].strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(buf))}</p></blockquote>")
        elif line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|?\s*:?-{3,}", lines[i + 1]):
            header, rows, i = cells(line), [], i + 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            thead = "".join(f"<th>{inline(c)}</th>" for c in header)
            tbody = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f'<div class="table"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>')
        elif m := re.match(r"^\s*([-*]|\d+\.)\s+", line):
            ordered = m.group(1)[0].isdigit()
            pat = r"^\s*\d+\.\s+" if ordered else r"^\s*[-*]\s+"
            items: list[str] = []
            while i < len(lines) and lines[i].strip():
                if re.match(pat, lines[i]):
                    items.append(re.sub(pat, "", lines[i]))
                elif items:
                    items[-1] += " " + lines[i].strip()
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
        else:
            buf, i = [line.strip()], i + 1
            while i < len(lines) and lines[i].strip() and not BLOCK.match(lines[i]):
                buf.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(buf))}</p>")
    return "\n".join(out)


# ---------------------------------------------------------------- notes
def load_notes() -> list[dict]:
    notes = []
    for path in sorted(NOTES_DIR.glob("*.md")):
        text = path.read_text()
        m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
        meta, body = {}, text
        if m:
            body = m.group(2)
            for row in m.group(1).splitlines():
                if ":" in row and not row.lstrip().startswith("#"):
                    key, value = row.split(":", 1)
                    meta[key.strip()] = value.split(" #")[0].strip()
        kind = meta.get("kind", "note")
        state = meta.get("status", "draft")
        if state not in NOTE_STATUSES:
            print(f"{path.name}: status {state!r} isn't one of {', '.join(NOTE_STATUSES)}; treating it as a draft")
            state = "draft"
        project = meta.get("project", "")
        if kind == "project" and project not in BY_SLUG:
            print(f"{path.name}: project {project!r} isn't in data/projects.json; skipped")
            continue
        notes.append({
            "slug": meta.get("slug") or (project if kind == "project" else path.stem),
            "title": meta.get("title") or path.stem.replace("-", " ").capitalize(),
            "kind": kind,
            "project": project,
            "status": state,
            "date": meta.get("date", ""),
            "summary": meta.get("summary", ""),
            "tags": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
            "body": body,
            "words": len(re.sub(r"<!--.*?-->", "", body, flags=re.S).split()),
        })
    # Every project gets a write-up page, so its "How it works" button always lands somewhere.
    covered = {n["project"] for n in notes if n["kind"] == "project"}
    for p in PROJECTS:
        if p["slug"] not in covered:
            notes.append({
                "slug": p["slug"], "title": f"How {p['title']} works", "kind": "project", "project": p["slug"],
                "status": "planned", "date": "", "summary": p.get("summary") or p["pitch"], "tags": p.get("stack", [])[:4],
                "body": "", "words": 0,
            })
    return notes


NOTES = load_notes()


def project_note(slug: str) -> dict:
    return next(n for n in NOTES if n["kind"] == "project" and n["project"] == slug)


def nice_date(iso: str, weekday: bool = False) -> str:
    try:
        d = date.fromisoformat(iso)
    except ValueError:
        return ""
    return (f"{d:%a}, " if weekday else "") + f"{d:%b} {d.day}, {d.year}"


def read_time(n: dict) -> str:
    return f"{max(1, round(n['words'] / 220))} min read"


def note_meta(n: dict) -> str:
    """The small line above a note: its state, date and length."""
    if n["status"] == "planned":
        when = nice_date(n["date"], weekday=True)
        return f"Coming {when}" if when else "Coming soon"
    bits = ["Draft" if n["status"] == "draft" else nice_date(n["date"])]
    return " · ".join(b for b in bits + [read_time(n)] if b)


def has_page(n: dict) -> bool:
    return n["kind"] == "project" or n["status"] != "planned"


# ---------------------------------------------------------------- home
def tile(p: dict, n: int) -> str:
    tier = "Featured" if p["tier"] == "featured" else "Project"
    stack = " · ".join(p.get("stack", [])[:4])
    return f"""      <a class="tile {TILE[p.get('tile', 'wide')]}" href="projects/{p['slug']}.html" data-spotlight>
        {art(p['slug'], '', cls='tile__art')}
        <div class="tile__top"><span class="label">{n:02d} · {tier}</span>{status(p)}</div>
        <div class="tile__body">
          <h3>{escape(p['title'])}</h3>
          <p>{escape(p.get('summary') or p['pitch'])}</p>
          <span class="stack">{escape(stack)}</span>
        </div>
      </a>
"""


def notes_teaser() -> str:
    posts = [n for n in NOTES if n["kind"] == "note"]
    published = sorted((n for n in posts if n["status"] == "published"), key=lambda n: n["date"], reverse=True)
    upcoming = sorted((n for n in posts if n["status"] == "planned" and n["date"]), key=lambda n: n["date"])
    cards = []
    for n in (published + upcoming)[:3]:
        href = f"articles/{n['slug']}.html" if has_page(n) else "notes.html#upcoming"
        cards.append(
            f'      <a class="note" href="{href}" data-spotlight><strong>{escape(n["title"])}</strong>'
            f'<span>{escape(note_meta(n))}</span></a>\n'
        )
    return f"""  <section class="wrap section" id="notes">
    <div class="section__head"><h2>Field notes</h2><a class="more" href="notes.html">All field notes {ARROW}</a></div>
    <div class="notes">
{''.join(cards)}    </div>
  </section>
"""


def home() -> str:
    tiles = "".join(tile(p, i + 1) for i, p in enumerate(PROJECTS))
    return head(
        "Harsh Keshruwala · Support & Customer Engineer",
        "Support and customer engineer for teams running AI and data platforms. Working demos you can try in under a minute.",
        "",
    ) + bar("") + f"""<main id="main">
  <section class="wrap hero" id="top">
    <div class="hero__text">
      <span class="open">Open to support &amp; customer engineer roles · Canada · remote</span>
      <h1 data-decrypt>Support &amp; customer engineer<span class="dim">, fixing what breaks.</span></h1>
      <p>For teams running AI and data platforms. Two years supporting enterprise customers on Anthropic Claude and OpenAI, and working demos you can try in under a minute.</p>
      <div class="hero__actions">
        <a class="btn btn--solid" href="#work">Try a demo {ARROW}</a>
        <a class="btn" href="#about">How I work</a>
      </div>
    </div>
    <div class="hero__orb"><div class="orb" data-orb aria-hidden="true"></div></div>
  </section>

  <section class="wrap section" id="work">
    <div class="section__head">
      <h2>Work you can try</h2>
      <p class="label" style="margin:0">{len(PROJECTS)} projects · each opens in under a minute</p>
    </div>
    <div class="bento">
{tiles}    </div>
  </section>

  <section class="wrap section about" id="about">
    <div class="about__lead">
      <p class="label">About</p>
      <p>I keep enterprise AI platforms working, <span class="dim">from the first ticket to the fix. I reproduce bugs with SQL and Python, trace API errors in Datadog, and hand engineering a test case they can act on.</span></p>
    </div>
    <div class="roles">
      <div class="card" data-spotlight><strong>Boldr</strong><span>Enterprise support · Anthropic Claude</span></div>
      <div class="card" data-spotlight><strong>Accenture</strong><span>Platform support · OpenAI, financial services</span></div>
      <div class="card" data-spotlight><strong>Apple</strong><span>Technical support</span></div>
    </div>
  </section>

{notes_teaser()}
  <section class="wrap contact" id="contact">
    <h2>Hiring for support<br>or customer engineering?</h2>
    <a class="btn btn--solid" href="mailto:{EMAIL}">{EMAIL}</a>
    <div class="contact__links"><a href="{LINKEDIN}">LinkedIn</a><a href="{GITHUB}">GitHub</a><a href="docs/resume.pdf">Résumé</a></div>
  </section>
</main>
""" + foot("")


# ---------------------------------------------------------------- project pages
def project_page(p: dict, n: int) -> str:
    slug = p["slug"]
    links = p["links"]
    live = p.get("status") == "live"
    facts = []
    if p.get("proves"):
        facts.append(f"<dt>Proves</dt><dd>{escape(p['proves'])}</dd>")
    if p.get("stack"):
        facts.append(f"<dt>Built with</dt><dd>{escape(' · '.join(p['stack']))}</dd>")
    prompts = "".join(
        f'<li><code>{escape(t["prompt"])}</code><span>{escape(t["expect"])}</span></li>'
        for t in p.get("tryThis") or []
    )
    try_block = (
        f'<div class="asks"><p class="label" style="margin:0 0 10px">Questions to try in the demo</p><ul>{prompts}</ul></div>'
        if prompts else ""
    )
    note = f'<p class="try-note">{escape(p["tryNote"])}</p>' if p.get("tryNote") else ""
    artifacts = "".join(f'<li><a href="{escape(a["href"])}">{escape(a["label"])} ↗</a></li>' for a in p.get("artifacts") or [])
    artifacts_html = f'<div><p class="label" style="margin:0 0 10px">Customer artifacts</p><ul class="artifacts">{artifacts}</ul></div>' if artifacts else ""

    # A recorded run (tools/make_gif.py) when one exists, else the project's film loop.
    if (ROOT / "assets" / "media" / f"{slug}.gif").exists():
        media_html = (
            f'<figure class="clip"><img src="../assets/media/{slug}.gif" width="960" height="600" '
            f'alt="A recorded run of the {escape(p["title"])}: the question, the governed tool calls, the number check and the answer." loading="lazy">'
            f'<figcaption>Recorded run, sped up. The live demo runs the same flow.</figcaption></figure>'
        )
    else:
        loop = art(slug, "../", describe=True)
        media_html = f'<figure class="clip clip--art">{loop}<figcaption>Generated art for this project, not a screen recording.</figcaption></figure>' if loop else ""
    page_links = (
        f'<a class="btn btn--small" href="{escape(links["source"])}" target="_blank" rel="noopener">{GH} Source on GitHub {OUT}</a>'
        if links.get("source") else ""
    )
    cta_label = "Open the live demo" if live else "Open the demo"
    return head(f"{p['title']} · Harsh Keshruwala", p["pitch"], "../") + bar("../") + f"""<main id="main" class="wrap">
  <a class="back" href="../index.html#work">← All projects</a>
  <article class="project">
    <div class="project__info">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px"><span class="label">{n:02d} / {len(PROJECTS):02d}</span>{status(p)}</div>
      <h1>{escape(p['title'])}</h1>
      <p>{escape(p.get('technical') or p['pitch'])}</p>
      <div class="cta">
        <div class="cta__row">
          <a class="btn btn--demo" href="{escape(links['existingDemo'])}" target="_blank" rel="noopener">{cta_label} {OUT}</a>
          <a class="btn" href="../articles/{project_note(slug)['slug']}.html">How it works</a>
        </div>
        <span>{escape(p.get('demoLabel') or '')}</span>
      </div>
      <dl class="facts">{''.join(facts)}</dl>
      {artifacts_html}
      <div class="project__links">{page_links}</div>
    </div>
    <div class="project__try">
      {media_html}
      {try_block}
      {note}
    </div>
  </article>
</main>
""" + foot("../")


# ---------------------------------------------------------------- Field notes
def note_card(n: dict) -> str:
    thumb = art(n["project"], "", cls="entry__art") if n["kind"] == "project" else ""
    tags = "".join(f"<li>{escape(t)}</li>" for t in n["tags"][:4])
    return f"""      <a class="entry" href="articles/{n['slug']}.html" data-spotlight>
        {thumb}
        <span class="label">{escape(note_meta(n))}</span>
        <h3>{escape(n['title'])}</h3>
        <p>{escape(n['summary'])}</p>
        <ul class="tags">{tags}</ul>
      </a>
"""


def notes_page() -> str:
    posts = [n for n in NOTES if n["kind"] == "note"]
    latest = sorted((n for n in posts if n["status"] != "planned"), key=lambda n: n["date"], reverse=True)
    upcoming = sorted((n for n in posts if n["status"] == "planned"), key=lambda n: n["date"] or "9999")
    write_ups = [project_note(p["slug"]) for p in PROJECTS]

    latest_html = ""
    if latest:
        latest_html = f"""  <section class="section" id="latest">
    <div class="section__head"><h2>Latest</h2><p class="label" style="margin:0">{len(latest)} posts</p></div>
    <div class="entries">
{''.join(note_card(n) for n in latest)}    </div>
  </section>
"""
    rows = "".join(
        f'      <li><time{" datetime=" + chr(34) + n["date"] + chr(34) if n["date"] else ""}>{escape(nice_date(n["date"], weekday=True) or "Later")}</time>'
        f'<div><strong>{escape(n["title"])}</strong><span>{escape(n["summary"])}</span></div></li>\n'
        for n in upcoming
    )
    upcoming_html = f"""  <section class="section" id="upcoming">
    <div class="section__head"><h2>Coming up</h2><p class="label" style="margin:0">New posts on Tuesdays and Thursdays</p></div>
    <ol class="upcoming">
{rows}    </ol>
  </section>
""" if upcoming else ""

    return head(
        "Field notes · Harsh Keshruwala",
        "How AI and data platforms look from the customer's side, and how each project on this site is built.",
        "",
    ) + bar("", current="notes") + f"""<main id="main" class="wrap notes-page">
  <header class="page-head">
    <p class="label">Field notes</p>
    <h1>Field notes</h1>
    <p>How AI and data platforms look from the customer's side, written by someone who answers the tickets. Plus how each project on this site is built.</p>
  </header>
{latest_html}  <section class="section" id="projects">
    <div class="section__head"><h2>How the projects work</h2><p class="label" style="margin:0">{len(write_ups)} write-ups</p></div>
    <div class="entries">
{''.join(note_card(n) for n in write_ups)}    </div>
  </section>
{upcoming_html}</main>
""" + foot("")


def article_page(n: dict) -> str:
    p = BY_SLUG.get(n["project"]) if n["kind"] == "project" else None
    kind_label = "How it works" if p else "Field note"
    crumbs = '<a href="../notes.html">← Field notes</a>'
    if p:
        crumbs += f'<span aria-hidden="true">/</span><a href="../projects/{p["slug"]}.html">{escape(p["title"])}</a>'
    if n["status"] == "planned":
        body = (
            "<p>This write-up is on its way: the problem it solves for a customer, how it is built, where it breaks, "
            "and how I would roll it out. Until then, the project's README covers the architecture and setup.</p>"
        )
    else:
        body = markdown(n["body"])
    tags = "".join(f"<li>{escape(t)}</li>" for t in n["tags"])
    cover = art(p["slug"], "../", cls="article__art", describe=True) if p else ""
    if p:
        links = p["links"]
        actions = (
            f'<a class="btn btn--demo" href="{escape(links["existingDemo"])}" target="_blank" rel="noopener">Open the demo {OUT}</a>'
            f'<a class="btn" href="../projects/{p["slug"]}.html">Back to the project</a>'
            + (f'<a class="btn" href="{escape(links["source"])}" target="_blank" rel="noopener">{GH} Source on GitHub {OUT}</a>' if links.get("source") else "")
        )
    else:
        actions = '<a class="btn" href="../notes.html">All field notes</a>'
    draft = '<p class="article__draft">Draft. Not published yet; the wording will change.</p>' if n["status"] == "draft" else ""
    return head(f"{n['title']} · Harsh Keshruwala", n["summary"], "../") + bar("../", current="notes") + f"""<main id="main" class="wrap article">
  <nav class="crumbs" aria-label="Breadcrumb">{crumbs}</nav>
  <header class="article__head">
    <p class="label">{kind_label} · {escape(note_meta(n))}</p>
    <h1>{escape(n['title'])}</h1>
    <p class="article__lead">{escape(n['summary'])}</p>
    {f'<ul class="tags">{tags}</ul>' if tags else ''}
    {draft}
  </header>
  {cover}
  <div class="prose">
{body}
  </div>
  <div class="article__links">{actions}</div>
</main>
""" + foot("../")


# ---------------------------------------------------------------- write it all
def main() -> None:
    ensure_art()
    (ROOT / "index.html").write_text(home())
    (ROOT / "notes.html").write_text(notes_page())
    for i, p in enumerate(PROJECTS):
        (ROOT / "projects" / f"{p['slug']}.html").write_text(project_page(p, i + 1))
    pages = [n for n in NOTES if has_page(n)]
    (ROOT / "articles").mkdir(exist_ok=True)
    for n in pages:
        (ROOT / "articles" / f"{n['slug']}.html").write_text(article_page(n))
    counts = {s: sum(1 for n in NOTES if n["status"] == s) for s in NOTE_STATUSES}
    print(
        f"Built index.html, notes.html, {len(PROJECTS)} project pages and {len(pages)} article pages "
        f"({counts['published']} published, {counts['draft']} draft, {counts['planned']} planned)."
    )


if __name__ == "__main__":
    main()
