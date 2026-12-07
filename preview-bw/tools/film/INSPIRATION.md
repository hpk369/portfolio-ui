# Art direction notes and weekly refresh log

The studio (`studio.py` + `studio.glsl`) draws every image from code. To keep it from
repeating itself, a scheduled task looks at current campaign and editorial imagery once a
week and adds one or two new things it can draw. This file is its memory: the rules it
follows, the ideas it hasn't built yet, and what it added each week.

## Rules for every refresh

1. **Inspiration, never copies.** Note what makes an image work (the light, the composition,
   the palette, the kind of motion, the type of object) and write it down in your own words.
   Never trace, recreate or closely imitate a specific artwork, photograph, film still, logo,
   character or a brand's signature mark. Never download images into this folder or use them
   as textures. Everything stays drawn from shapes, light and noise in code.
2. **No real people.** The only person in the images is the generic figure in `common.glsl`.
3. **Small steps.** Add one or two things a week (a hero, a place, a light, a film stock, a
   motion, or a fix that makes an existing one look better). Don't rewrite what works.
4. **The loop rule holds.** Anything that moves must be exactly where it started at the end of
   the loop (use `driftFbm`, `driftFbm3`, `dustField`, `pfbm1`, `loopv`, or rotations by whole
   steps of a symmetry). `python3 tools/abstract_gif.py --check` must pass.
5. **Don't change picked art.** Projects whose `art` in `data/projects.json` lists every choice are
   pinned; leave those entries alone and don't re-render their loops. Don't overwrite existing
   post images in `assets/media/posts/`.
6. **Prove it.** Render a sheet of the new addition (several topics or seeds) and a regression
   sheet of the existing heroes, look at both, and fix or revert anything that looks worse.
7. **Branch only.** Commit to the `preview/bw-redesign` branch of `hpk369/portfolio-ui` and push
   that branch (fast-forward, never force). Never push to `main` (it is the live site), never
   deploy, and never edit CLAUDE.md, the site's pages, or anything outside `preview-bw/`.

## Ideas not built yet

Heroes (with the topics they'd suit):
- a bridge or arch spanning water (integrations, migrations)
- an hourglass or a sundial (rate limits, latency, timeouts)
- scales on a plinth (policy, fairness, evaluation)
- a maze of low walls seen from above-ish (routing, orchestration)
- a radio dish or telescope (observability, listening, search)
- a tethered balloon or kite (deployments, uptime)
- a wall with a keyhole-shaped opening (auth, secrets)
- a line of hanging slabs or banners (versions, releases)
- chain links lying on the ground (ledgers, dependencies)

Places: canyon, snowfield, black-sand beach, salt-white dunes, lava plain, rooftop at dusk,
reed marsh.

Light: blue hour, storm light breaking through cloud, low winter sun, aurora at night,
harsh noon with short shadows, sunrise through fog.

Film stocks: cross-processed (cyan shadows, yellow highlights), black-and-white (Tri-X-like
grain and contrast), vivid slide film (deep blues, saturated warm tones), bleach-bypass teal.

Motion (all seamless): a flock of birds on a closed path, slow fog rolling one way, rain
streaks, a light sweep across the hero, ripples spreading from a point, reeds swaying.

Composition: a low worm's-eye view, a wide panorama with a tiny hero, a reflection-only frame,
two heroes in conversation.

## Log (newest first)

### 2026-12-07 — Baseline
- Heroes: monoliths (bar chart, chain), portal (round gate, lit door), sphere, dome, ring, stack
  (layers, pages), stairs, screen, pillars, beacon, cube. Classic scenes: monoliths, portal,
  trails, screen, meadow.
- Places: meadow, desert, salt flat, sea, night, fog. Light: golden, dusk, dawn, overcast, night.
  Stocks: portra, ektachrome, faded70s, cinestill, bleach.
- Inspiration so far: Perplexity's hub, blog and X imagery (surreal object in a real landscape,
  warm film colour, grain, halation, tiny figure for scale, very slow motion).
- Added the history (`history.json`) and fresh seeds, so topics without a seed get the look
  least like recent images.
