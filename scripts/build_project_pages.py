#!/usr/bin/env python3
"""Build the static project pages and the home page project list (spec §7).

Reads site/data/projects.json (and the replay JSON it points to) and writes:
  - site/projects/<slug>/index.html for every project with "ready": true. Each page
    is complete on its own: readable without JavaScript and shareable on LinkedIn.
    With JavaScript, it forwards to the home page, which opens the project as a panel.
  - the project showcase and gallery items in site/index.html, between the
    "projects:list:*" and "projects:gallery:*" markers, so both work without JS.
  - site/work/index.html, the Work page: one slide per project (pitch, stack,
    demo link). Readable as a stacked list without JavaScript.

Run from the repo root:  python3 scripts/build_project_pages.py
Standard library only. Safe to re-run; it rewrites only the files above.
"""

from __future__ import annotations

import json
import re
import shutil
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DATA = SITE / "data"
TIER_ORDER = {"featured": 0, "supporting": 1, "more": 2}
PLACEHOLDER = {
    "pitch": "[One-sentence pitch to come]",
    "proves": "[To come]",
}
TYPE_WIDTH = 11


def load_projects() -> list[dict]:
    projects = json.loads((DATA / "projects.json").read_text(encoding="utf-8"))
    ready = [p for p in projects if p.get("ready")]
    # Stable sort keeps the plan's order inside each tier.
    return sorted(ready, key=lambda p: TIER_ORDER.get(p["tier"], 9))


def title_html(project: dict) -> str:
    title, italic = project["title"], project.get("titleItalicWord")
    if italic and title.endswith(italic):
        head = title[: -len(italic)]
        return f'{escape(head)}<em class="em-muted">{escape(italic)}</em>'
    return escape(title)


def text_or_placeholder(value: str | None, key: str) -> str:
    if value:
        return escape(value)
    return f'<span class="is-placeholder">{escape(PLACEHOLDER[key])}</span>'


def rich(text: str) -> str:
    """Escape text and render `backtick` spans as <code>, like the JS player."""
    parts = escape(text).split("`")
    return "".join(f"<code>{p}</code>" if i % 2 else p for i, p in enumerate(parts))


def recorded_label(replay: dict) -> str:
    if replay["source"] == "recorded":
        return f'Recorded run · {replay["recorded_at"]} · {replay["model"]}'
    if replay["source"] == "synthetic":
        return "Sample replay · synthetic data · not a real run"
    raise ValueError(f'Replay {replay["id"]} has unknown source {replay["source"]!r}')


def payload_text(payload: dict | None) -> str:
    if not payload:
        return ""
    if payload.get("text"):
        return payload["text"]
    return " · ".join(f"{k}: {v}" for k, v in payload.items() if not isinstance(v, (dict, list)) and v is not None)


def replay_html(project: dict) -> str:
    blocks = []
    for scenario in project["scenarios"]:
        replay = json.loads((DATA / scenario["replay"]).read_text(encoding="utf-8"))
        steps = []
        for step in replay["steps"]:
            detail = payload_text(step.get("payload"))
            steps.append(
                '<li class="replay__step" data-type="{t}">'
                '<span class="replay__time">{s:.1f}s</span>'
                '<span class="replay__type">{t}</span>'
                '<span class="replay__label">{label}</span>{detail}</li>'.format(
                    t=escape(step["type"]),
                    s=step["t_ms"] / 1000,
                    label=rich(step["label"]),
                    detail=f'<span class="replay__detail">{rich(detail)}</span>' if detail else "",
                )
            )
        happened = project.get("whatHappened", {}).get(scenario["id"])
        happened_html = (
            f'<p class="what-happened"><span class="meta-label">What just happened · </span>{escape(" ".join(happened))}</p>'
            if happened
            else ""
        )
        blocks.append(
            f"""
      <section class="static-scenario" aria-labelledby="scenario-{escape(scenario['id'])}">
        <h3 id="scenario-{escape(scenario['id'])}">{escape(scenario['label'])}</h3>
        <div class="replay replay--static">
          <div class="replay__head"><p class="replay__title meta-label">{escape(replay['title'])}</p><p class="recorded-label meta-label">{escape(recorded_label(replay))}</p></div>
          <ol class="replay__steps">{''.join(steps)}</ol>
        </div>
        {happened_html}
      </section>"""
        )
    return "".join(blocks)


def demo_html(project: dict) -> str:
    mode = project["demoMode"]
    if mode == "replay":
        return replay_html(project)
    if mode == "embed":
        src = escape(project["embed"])
        return f"""
      <div class="embed">
        <iframe src="{src}" title="{escape(project['title'])} demo" loading="lazy"></iframe>
      </div>
      <p><a class="pill" href="{src}">Open the demo in a new tab ↗</a></p>"""
    if mode == "external":
        return external_html(project)
    existing = project["links"].get("existingDemo")
    existing_html = (
        f'<p><a class="pill" href="{escape(existing)}">See the current demo ↗</a></p>' if existing else ""
    )
    return f"""
      <div class="demo-placeholder">
        <p class="demo-placeholder__title">Demo coming soon</p>
        <p class="meta-label">This project is being rebuilt so you can try it in under a minute.</p>
      </div>{existing_html}"""


def external_html(project: dict) -> str:
    """A demo that lives on its own site: what to try, then a button that opens it."""
    href = escape(project["links"]["existingDemo"])
    tries = "".join(
        f'<li class="try__item"><code class="try__prompt">{escape(t["prompt"])}</code>'
        f'<span class="try__expect">{escape(t["expect"])}</span></li>'
        for t in project.get("tryThis", [])
    )
    tries_html = f'<p class="meta-label try__label">Try asking</p><ol class="try__list">{tries}</ol>' if tries else ""
    note = project.get("tryNote")
    note_html = f'<p class="try__note">{escape(note)}</p>' if note else ""
    return f"""
      <div class="try">
        {tries_html}{note_html}
        <p><a class="pill pill--ember" href="{href}" target="_blank" rel="noopener">Open the live demo ↗</a></p>
      </div>"""


def stack_html(project: dict) -> str:
    stack = project.get("stack") or []
    return " · ".join(escape(s) for s in stack)


def facts_html(project: dict, demo_label: str) -> str:
    rows = []
    if project.get("proves"):
        rows.append(f'<div><dt class="meta-label">Proves</dt><dd>{escape(project["proves"])}</dd></div>')
    if project.get("stack"):
        rows.append(f'<div><dt class="meta-label">Built with</dt><dd>{stack_html(project)}</dd></div>')
    rows.append(f'<div><dt class="meta-label">Demo</dt><dd>{escape(demo_label)}</dd></div>')
    return "\n      ".join(rows)


def artifacts_html(project: dict) -> str:
    items = project.get("artifacts") or []
    if not items:
        return ""
    lis = "".join(f'<li><a href="{escape(a["href"])}">{escape(a["label"])} ↗</a></li>' for a in items)
    return f"""
    <section class="project-page__section" aria-labelledby="artifacts">
      <h2 id="artifacts" class="project-page__h2">Customer artifacts</h2>
      <ul class="artifacts">{lis}</ul>
    </section>
"""


def links_html(project: dict) -> str:
    links = project["links"]
    items = [
        ("How it works", links.get("howItWorks")),
        ("Source", links.get("source")),
        ("90s video", links.get("video")),
    ]
    out = [f'<a class="pill" href="{escape(href)}">{label}</a>' for label, href in items if href]
    return "\n        ".join(out)


def page_html(project: dict, index: int, total: int) -> str:
    slug = project["slug"]
    pitch = project.get("pitch") or f'{project["title"]}: a project by Harsh Keshruwala.'
    demo_label = project.get("demoLabel") or "Coming soon"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(project['title'])} · Harsh Keshruwala</title>
  <meta name="description" content="{escape(pitch)}">
  <meta name="color-scheme" content="dark light">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{escape(project['title'])} · Harsh Keshruwala">
  <meta property="og:description" content="{escape(pitch)}">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%230A0A0A'/%3E%3Ctext x='5' y='22' font-family='Arial,sans-serif' font-weight='700' font-size='17' letter-spacing='-1' fill='%23F0F0F0'%3Ehk%3Ctspan fill='%23FF1E00'%3E.%3C/tspan%3E%3C/text%3E%3C/svg%3E">
  <!-- With JavaScript, show this project as a panel over the home page. -->
  <script>location.replace('../../?project={escape(slug)}' + location.hash);</script>
  <link rel="stylesheet" href="../../../kit/css/tokens.css">
  <link rel="stylesheet" href="../../../kit/css/base.css">
  <link rel="stylesheet" href="../../../kit/css/components.css">
  <link rel="stylesheet" href="../../css/site.css">
</head>
<body class="project-page">
  <header class="project-page__head">
    <a class="projects__mono" href="../../">hk<span class="accent-dot">.</span></a>
    <a class="pill" href="../../#demos">← All projects</a>
  </header>
  <main class="project-page__main">
    <p class="meta-label project-page__meta">{index:02d} / {total:02d} · /projects/{escape(slug)}</p>
    <h1 class="project-page__title">{title_html(project)}</h1>
    <p class="project-page__pitch">{text_or_placeholder(project.get('pitch'), 'pitch')}</p>
    <dl class="facts">
      {facts_html(project, demo_label)}
    </dl>

    <section class="project-page__section" aria-labelledby="try-it">
      <h2 id="try-it" class="project-page__h2">Try it</h2>{demo_html(project)}
    </section>

{artifacts_html(project)}
    <nav class="project-page__links" aria-label="Project links">
        {links_html(project)}
    </nav>
  </main>
</body>
</html>
"""


TIER_LABEL = {"featured": "Featured", "supporting": "Supporting", "more": "More"}
LIVE_MODES = {"replay", "embed", "live", "simulation", "static"}


def demo_link(project: dict, base: str = "") -> tuple[str, str, bool]:
    """(href, label, external) for the demo link that sits on every project image.

    A demo that runs in the panel opens the panel; otherwise the existing demo
    opens in a new tab; otherwise the project page, which says the demo is coming.
    """
    slug = escape(project["slug"])
    if project["demoMode"] in LIVE_MODES:
        return f"{base}projects/{slug}/", "Try the demo", False
    existing = project["links"].get("existingDemo")
    if existing:
        return escape(existing), "Open the demo ↗", True
    return f"{base}projects/{slug}/", "Demo · coming soon", False


SHORT_LABEL = {"Try the demo": "Try demo", "Open the demo ↗": "Demo ↗", "Demo · coming soon": "Demo soon"}


def demo_anchor(project: dict, cls: str, short: bool = False, base: str = "") -> str:
    href, label, external = demo_link(project, base)
    soon = " is-soon" if label.startswith("Demo ·") else ""
    if short:
        label = SHORT_LABEL[label]
    attrs = ' target="_blank" rel="noopener"' if external else f' data-slug="{escape(project["slug"])}"'
    return f'<a class="{cls}{soon}" href="{href}"{attrs}>{label}<span class="sr-only">: {escape(project["title"])}</span></a>'


def media_html(project: dict, cls: str, decorative: bool = False, base: str = "") -> str:
    media = project.get("media")
    if media:
        alt = "" if decorative else escape(media["alt"])
        return (
            f'<img class="{cls}" src="{base}{escape(media["poster"])}" alt="{alt}" '
            f'loading="lazy" decoding="async" data-video="{base}{escape(media["video"])}">'
        )
    # No image yet: a typographic tile. With JS it becomes the HTML preview card.
    return f'<span class="{cls} media-tile" data-card="{escape(project["slug"])}" aria-hidden="true"><span>{escape(project["title"])}</span></span>'


def showcase_html(projects: list[dict]) -> str:
    total = len(projects)
    items = []
    for i, p in enumerate(projects, start=1):
        slug = escape(p["slug"])
        items.append(f"""          <li class="showcase__item" data-slug="{slug}">
            <a class="showcase__title" href="projects/{slug}/" data-slug="{slug}">{escape(p["title"])}</a>
            <figure class="showcase__figure">
              <figcaption class="showcase__meta meta-label"><span>{i:02d} / {total:02d} · {TIER_LABEL.get(p["tier"], "")}</span><span>Preview</span></figcaption>
              <div class="showcase__frame">
                {media_html(p, "showcase__media")}
                {demo_anchor(p, "demo-link")}
              </div>
            </figure>
          </li>""")
    return "\n".join(items)


def gallery_html(projects: list[dict]) -> str:
    items = []
    for p in projects:
        items.append(f"""          <li class="gallery__card">
            {media_html(p, "gallery__media", decorative=True)}
            {demo_anchor(p, "demo-link demo-link--small", short=True)}
          </li>""")
    return "\n".join(items)


def work_tags(project: dict) -> str:
    """The one tag pill on a Work slide: the first three parts of the stack."""
    stack = project.get("stack") or []
    return " · ".join(escape(s) for s in stack[:3]) if stack else "Stack · to come"


def work_slides_html(projects: list[dict]) -> str:
    slides = []
    for p in projects:
        slug = escape(p["slug"])
        slides.append(f"""        <article class="work-slide" id="{slug}" aria-labelledby="work-{slug}">
          <div class="work-slide__media">
            {media_html(p, "work-slide__img", base="../")}
            <h2 class="work-slide__title" id="work-{slug}">{escape(p["title"])}</h2>
          </div>
          <div class="work-slide__info">
            <p class="work-slide__pitch">{text_or_placeholder(p.get("pitch"), "pitch")}</p>
            <p class="work-slide__tags meta-label">{work_tags(p)}</p>
            <p class="work-slide__links">
              {demo_anchor(p, "work-slide__demo", base="../")}
              <a class="work-slide__more" href="../projects/{slug}/">Project page<span class="sr-only">: {escape(p["title"])}</span></a>
            </p>
          </div>
        </article>""")
    return "\n".join(slides)


def work_page_html(projects: list[dict]) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Work · Harsh Keshruwala</title>
  <meta name="description" content="Every project by Harsh Keshruwala: what it does, what it is built with, and a demo link.">
  <meta name="color-scheme" content="dark light">
  <meta property="og:type" content="website">
  <meta property="og:title" content="Work · Harsh Keshruwala">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%230A0A0A'/%3E%3Ctext x='5' y='22' font-family='Arial,sans-serif' font-weight='700' font-size='17' letter-spacing='-1' fill='%23F0F0F0'%3Ehk%3Ctspan fill='%23FF1E00'%3E.%3C/tspan%3E%3C/text%3E%3C/svg%3E">
  <script>
    // Before first paint: the drum and the entrance only run with full motion.
    (function () {{
      var root = document.documentElement;
      root.classList.add('js');
      try {{ sessionStorage.removeItem('hk-page-in'); }} catch (e) {{ /* storage blocked */ }}
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches) root.classList.add('work-enter');
    }})();
  </script>
  <link rel="preload" href="../../kit/fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="../../kit/css/tokens.css">
  <link rel="stylesheet" href="../../kit/css/base.css">
  <link rel="stylesheet" href="../../kit/css/components.css">
  <link rel="stylesheet" href="../css/site.css">
  <link rel="stylesheet" href="../css/work.css">
  <script type="module" src="../js/work.js"></script>
</head>
<body class="work-page">
  <header class="work-head">
    <h1 class="work-head__title">Work</h1>
    <a class="work-head__back meta-label" href="../" data-transition>Back<span class="sr-only"> to the home page</span></a>
  </header>
  <main class="work" aria-labelledby="work-hint">
    <p class="sr-only" id="work-hint">All {len(projects)} projects, featured first.</p>
    <div class="work__stage">
      <div class="work__window">
        <div class="work__drum">
<!-- generated by scripts/build_project_pages.py -->
{work_slides_html(projects)}
        </div>
      </div>
      <p class="work__count meta-label" aria-hidden="true"><span class="work__current">01</span> / {len(projects):02d}</p>
      <button type="button" class="work__next" aria-label="Next project">
        <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>
      </button>
    </div>
  </main>
</body>
</html>
"""


def replace_block(html: str, name: str, body: str) -> str:
    pattern = re.compile(rf"(<!-- projects:{name}:start[^>]*-->\n).*?(<!-- projects:{name}:end -->)", re.S)
    if not pattern.search(html):
        raise SystemExit(f"site/index.html is missing the projects:{name} markers")
    return pattern.sub(lambda m: m.group(1) + body + "\n" + m.group(2), html)


def main() -> None:
    projects = load_projects()
    out_dir = SITE / "projects"
    # Remove pages for projects that are no longer listed, then rebuild all.
    if out_dir.exists():
        for child in out_dir.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
    for i, project in enumerate(projects, start=1):
        target = out_dir / project["slug"] / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page_html(project, i, len(projects)), encoding="utf-8")

    index_path = SITE / "index.html"
    index = index_path.read_text(encoding="utf-8")
    index = replace_block(index, "list", showcase_html(projects))
    index = replace_block(index, "gallery", gallery_html(projects))
    index_path.write_text(index, encoding="utf-8")

    work_path = SITE / "work" / "index.html"
    work_path.parent.mkdir(exist_ok=True)
    work_path.write_text(work_page_html(projects), encoding="utf-8")

    print(f"Wrote {len(projects)} project pages, the home page projects and gallery, and the Work page.")


if __name__ == "__main__":
    main()
