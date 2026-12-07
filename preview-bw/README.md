# Portfolio preview · black and white

A preview of the redesigned portfolio. It lives in the `preview-bw/` folder on the
`preview/bw-redesign` branch of `hpk369/portfolio-ui`. GitHub Pages serves only `main`, so
nothing here is published.

## Open it

Get a copy once (or `git pull` in it later to pick up the weekly art changes):

```bash
git clone -b preview/bw-redesign https://github.com/hpk369/portfolio-ui.git   # downloads this branch
cd portfolio-ui/preview-bw                                                    # go into this folder
```

Browsers block fonts on pages opened straight from disk, so run a tiny local web server:

```bash
python3 -m http.server 8080   # serve this folder at http://localhost:8080 (Ctrl+C stops it)
```

Then open http://localhost:8080 in your browser. Or double-click `preview.command`, which does both.

## Change content

Project text lives in `data/projects.json`; articles and planned posts live in `content/notes/*.md`.
After editing either, rebuild the pages:

```bash
python3 build.py   # rewrites index.html, notes.html, projects/*.html and articles/*.html
```

Each project in `projects.json` can set `"status"` (`live`, `sim` or `static`: the coloured pill),
`"tile"` (`feature`, `wide` or `narrow`: its size on the home page) and `"art"` (see below).

## Field notes and articles

`notes.html` is the Field notes page. It lists the "How it works" write-up for every project,
any published posts, and the posts that are coming up. Every entry is one Markdown file in
`content/notes/` with a short header:

```
---
title: The customer side of RAG
kind: note                # note, or project for a "How it works" write-up
project: cinematch        # project write-ups only
status: planned           # planned (listed, no page), draft (page marked Draft) or published
date: 2026-12-08          # publish date, or the planned date
summary: One line for the list and the top of the page.
tags: RAG, Support
---
```

To publish a post: write it under the header in Markdown, set `status: published`, run `python3 build.py`.
A project with no write-up file still gets a "coming soon" page, so its How it works button always works.

## Project GIFs and post images

`tools/abstract_gif.py` makes original film-look art from a topic, with no reference image.
The look comes from Perplexity's campaign imagery (one surreal object in a real place, warm
film colour, grain, glowing highlights), but every image is drawn from code.

**How it decides what to draw** (`tools/film/studio.py`): a director reads the topic (a project's
title, summary and stack, or any phrase you give it) and picks a visual metaphor, then a place,
a light and a film stock that suit it, and frames the shot by the rule of thirds with a person
for scale. Each seed is a different candidate, so you can look at several and keep the best.

| Topic words | Image | Why |
|---|---|---|
| KPI, metrics, variance, dashboard | stone bars like a bar chart, one in bronze | numbers you can stand beside |
| pipeline, lakehouse, layers | slabs stacked in the air | data in layers, each checked |
| RAG, retrieval, citations, docs | floating pages, one lit | every answer comes from a source |
| approval, policy, pricing, risk | a wall with a round gate, a person in it | you pass only with someone's say-so |
| SSO, SAML, identity, access | a wall with a lit doorway | who gets in, and how |
| MCP, integrations, connectors, API | a giant ring standing in water | the connection itself |
| monitoring, evals, alerts, cost | a beacon sweeping the dark | something always watching |
| self-hosted, local, open models | a glass dome over a machine | kept under glass, close to home |
| escalation, tickets, incidents | steps up to a lit door | where a problem goes to get solved |
| rate limits, retries, quotas | a colonnade | things pass at a steady pace |
| cache, Redis, key-value | a giant cube | fast, close and simple |
| agents, assistants, chatbots | a mirror ball | a mirror that answers back |
| streams, Kafka, fraud | light trails (classic scene) | traffic as a long exposure |

Places: meadow, desert, salt flat, sea, night, fog. Light: golden hour, dusk, dawn, overcast, night.
Film stocks: portra, ektachrome, faded70s, cinestill, bleach. Then `studio.glsl` draws the shot and
a lens and film finish adds depth of field, light shafts, halation, the stock's colour and grain.

```bash
pip3 install numpy pillow playwright && python3 -m playwright install chromium   # once
brew install ffmpeg                                                              # once

python3 tools/abstract_gif.py --topic "The customer side of RAG"               # a 1600x900 post image
python3 tools/abstract_gif.py --topic "The customer side of RAG" --variants 6   # six candidates on one sheet
python3 tools/abstract_gif.py --topic "..." --seed 4 --size 1200x675           # the one you liked, any size
python3 tools/abstract_gif.py --notes                 # a post image for every Field note (assets/media/posts/)

python3 tools/abstract_gif.py --list                  # each project's art, and why
python3 tools/abstract_gif.py --only <slug> --variants 8   # candidates for a project
python3 tools/abstract_gif.py --only <slug>           # make that project's loop
python3 tools/abstract_gif.py --check                 # test that every loop is seamless
```

Keep a candidate by putting its seed in `projects.json`: `"art": {"seed": 8}`. You can pin any choice
(`"place": "sea"`, `"light": "dusk"`, `"hero": "ring"`) or use a hand-made scene (`"scene": "trails"`).
Each project gets three files: `assets/media/art/<project>.mp4` (what the site plays, with a fixed
film grain from `assets/media/grain.png` laid over it), `.gif` (for sharing) and `.png` (the still
for visitors who turn on reduced motion). `build.py` makes them for any new project.

**Keeping it fresh:** every image made is logged in `tools/film/history.json`. When you don't give a
seed, the director picks the look least like recent images (`--variants` shows the least-used looks
first). Once a week a scheduled task researches current campaign imagery and adds one or two new
things the studio can draw, following the rules in `tools/film/INSPIRATION.md`, which also keeps
the ideas backlog and a log of each week's additions. `--vocab` lists everything it can draw.
Projects whose `art` lists every choice (KPI and Northlake do) are pinned and keep their look.

**Loop rule:** everything that moves must end exactly where it started, so each loop reads as
endless motion and never as a reset. The shaders keep to it with the helpers in `tools/film/common.glsl`
(drifting clouds and water fade between two copies, dust specks each fade in and out on their own
schedule, panning scenery repeats exactly once per loop, rotations go by whole steps of a symmetry).
Every render checks it, and `--check` tests all of them.

## Recorded-run GIFs

A project page shows a recorded-run GIF instead of the film loop when it has one (the KPI
project does). Each project page can show a short GIF of a real recorded run, drawn in the site's own style.
The storyboard for each lives in `tools/gif/<project>.html` (built from the project's recorded
data); `tools/make_gif.py` turns it into `assets/media/<project>.gif`:

```bash
pip install playwright && python3 -m playwright install chromium   # once: installs a headless browser
python3 tools/make_gif.py kpi-variance-explainer                     # renders the GIF (needs ffmpeg)
python3 build.py                                                     # picks the GIF up on the project page
```

## What's in it

- `index.html`: home (hero with the orb, project cards with their film loops, about, the next three field notes, contact)
- `notes.html`: Field notes (project write-ups, published posts, coming up)
- `projects/*.html`: one page per project with the demo button, How it works, a recorded-run GIF or the film loop, and example questions
- `articles/*.html`: generated from `content/notes/*.md` on every build, so edit the Markdown, not the HTML
- `assets/js/orb.js`, `dither.js`: ported from React Bits (see THIRD_PARTY_NOTICES.md)
- `assets/js/site.js`: headline reveal, card spotlight
- Background: React Bits Dither on every page; the hero orb is dithered in the same grid.
- Colour appears only on status marks: green = live demo / open to work, amber = simulated.
