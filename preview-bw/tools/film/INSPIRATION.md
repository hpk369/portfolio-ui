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
- an hourglass or a sundial (rate limits, latency, timeouts)
- scales on a plinth (policy, fairness, evaluation)
- a maze of low walls seen from above-ish (routing, orchestration)
- a radio dish or telescope (observability, listening, search)
- a tethered balloon or kite (deployments, uptime)
- a wall with a keyhole-shaped opening (auth, secrets)
- a line of hanging slabs or banners (versions, releases)
- chain links lying on the ground (ledgers, dependencies)
- an undercroft: a row of round columns standing in shallow water under a concrete canopy, seen from
  low down (platform foundations, infrastructure, capacity)
- a block hovering in fog, its base lost in the haze (abstraction layers, managed services)

Places: canyon, snowfield, black-sand beach, salt-white dunes, lava plain, rooftop at dusk,
reed marsh.

Light: blue hour, storm light breaking through cloud, low winter sun, aurora at night,
harsh noon with short shadows, sunrise through fog.

Film stocks: cross-processed (cyan shadows, yellow highlights), vivid slide film (deep blues,
saturated warm tones), bleach-bypass teal, a cold violet-blue "chrome" grade (blue and purple
with glassy highlights). Offer `mono` to more heroes or lights once their projects are pinned
(adding it to a light's stock list changes what existing unpinned seeds pick).

Motion (all seamless): a flock of birds on a closed path, slow fog rolling one way, rain
streaks, a light sweep across the hero, ripples spreading from a point, reeds swaying.

Composition: a low worm's-eye view, a wide panorama with a tiny hero, a reflection-only frame,
two heroes in conversation, the low sun framed inside an opening (arch, ring, gate).

Quality fixes: the sea still shows thin dark dashes along the waterline at the hero's distance
(not the swell, which is now calmed far off; possibly the reflected sky or the hero trace at grazing
angles). The `fog` place washes out heroes that stand far from the camera.

## Log (newest first)

### 2026-12-13 — Arch bridge hero, `mono` black-and-white stock
Research (in my own words; no images downloaded, nothing traced):
- [David Altrath's Barbican series, designboom](https://www.designboom.com/architecture/concrete-towers-water-gardens-elevated-paths-barbican-david-altrath-lens-11-21-2025/):
  concrete meeting still water, long reflections tying verticals to horizontals, warm grainy motion-picture film.
- [Roberto Conte on brutalism, Outlook Luxe](https://luxe.outlookindia.com/art-design/architecture/how-roberto-conte-captures-the-power-of-brutalism-through-light-mass-and-atmosphere):
  massive concrete read as cliffs, low sun raking across it, fog turning buildings into hovering blocks, empty stillness.
- [Analysing brutalist photography, ArchDaily](https://www.archdaily.com/en/994163/colour-composition-and-scale-analysing-brutalist-photography):
  tiny figures dwarfed by concrete; much of the strongest work is black and white with hard light and shadow.
- [Drew Doggett's Reverie and Shape of Dreams, My Modern Met](https://mymodernmet.com/drew-doggett-reverie-shape-of-dreams/):
  arches and doorways against blank space, one small figure, black and white beside soft pastel washes.
- [Why films look so dark now, SlashFilm](https://www.slashfilm.com/2142030/why-movies-tv-shows-dark-now):
  the move to desaturated, low-contrast "premium" grades; a reason to give the studio one clean, contrasty
  black-and-white option instead of another muted colour grade.
- [Hanna Hark's 3D dreamscapes, Creative Boom](https://www.creativeboom.com/work/hanna-hark/) and
  [Claude's "Keep thinking" film, Creative Bloq](https://www.creativebloq.com/creative-inspiration/advertising/claudes-new-ad-is-a-refreshing-take-on-ai-branding):
  minimal objects with water and glass in cold blue-violet, and a warm retro palette standing out from sterile AI
  imagery. Both went to the backlog (a "chrome" grade) rather than this week's build.

Added:
- **Hero `arch`**: one span of a board-formed concrete bridge standing alone in the water, with a person
  halfway across the deck. Slender deck slab with a shadow gap and rails, shallow elliptical arch, abutments
  that lean in slightly, plank marks and a tide stain. Places: sea (weighted) and salt flat, so the arch and its
  reflection close into a full ellipse. Lights: golden, dusk, dawn (overcast and fog left it too pale). Framed
  small, with lots of sky. Keywords: migration, migrate, cutover, cut-over, legacy, replatform, re-platform,
  interoperab(ility), cross-cloud, multi-cloud, bridge. Why: "the way across from the old system to the new".
  It sits just before the agent metaphor and only wins a topic outright, so no existing project or note topic
  changed hero (checked: 600 topic and seed combinations pick exactly what they did before).
- **Stock `mono`**: high-contrast black and white with deep blacks, coarse grain and a hint of warm paper; no
  colour fringing. Heroes can now list extra stocks (`HEROES[...]["stocks"]`); the arch offers `mono` beside
  its light's stocks, and any shot can ask for it with `"stock": "mono"`. Alt text adds "in black and white".
- **Sea fix**: far water calms to a flat sheet where one pixel covers metres of swell, which removes most of
  the striping toward the horizon. Near ripples are unchanged.

Previews: `previews/2026-12-13-new.jpg` (six arch candidates for a migration topic),
`previews/2026-12-13-regression.jpg` (KPI dashboard, loan pricing policy, MCP, SSO: unchanged).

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
