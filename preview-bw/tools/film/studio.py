"""The studio: turns a topic into an original, film-look image or loop.

Three stages:

1. The director reads a topic (a project's title, pitch and stack, or any phrase) and
   picks a visual metaphor for it from METAPHORS: a hero object that means something
   (a bar chart in stone for metrics, a gate for approvals, a lit doorway for sign-in).
   It then picks a place, a light and a film stock that suit that hero, and composes the
   shot by the rule of thirds with a person for scale. A seed changes the choices, so
   one topic has many candidate images; pick the best with --variants.
2. studio.glsl draws the shot (shapes, light, shadows, reflections, haze) in headless
   Chromium, writing colour and depth.
3. The lens and film finish in Python adds depth of field, light shafts from the sun,
   bloom, halation, the film stock's colour, vignette and grain.

Nothing is copied from a reference: references set the bar, the work is drawn from code.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import random
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
W, H = 640, 400
RENDER = 1.5

# ------------------------------------------------------------------ the director's vocabulary
# keywords (any match counts), hero, variant, why it fits
METAPHORS = [
    (("kpi", "metric", "variance", "analytics", "dashboard", "power bi", "reporting", "forecast", "chart"),
     "monoliths", None, "A bar chart in stone: the numbers become things you can stand beside."),
    (("pipeline", "etl", "lakehouse", "medallion", "bronze", "silver", "gold", "warehouse", "delta", "data quality"),
     "stack", "layers", "Data in layers, each one lifted, checked and stacked on the last."),
    (("rag", "retrieval", "citation", "cite", "knowledge", "document", "docs", "glossary", "search"),
     "stack", "pages", "A stack of pages with one lit: every answer comes from a source."),
    (("approval", "approve", "approver", "policy", "pricing", "compliance", "governance", "hurdle", "raroc", "risk"),
     "portal", "round", "A gate you pass through only with someone's say-so."),
    (("sso", "saml", "scim", "identity", "auth", "login", "sign-in", "permission", "access", "okta", "entra"),
     "portal", "door", "A lit doorway: who gets in, and how."),
    (("stream", "kafka", "real-time", "realtime", "event", "transaction", "fraud", "spark streaming"),
     "trails", None, "Traffic as a long exposure; one light breaks away from the rest."),
    (("recommend", "movie", "film", "media", "cinema", "watch", "content", "ranking"),
     "screen", None, "Someone watching: what to show them next."),
    (("mcp", "integration", "connector", "plugin", "api", "tool use", "protocol", "webhook"),
     "ring", None, "A ring standing between two places: the connection itself."),
    (("monitor", "observability", "eval", "alert", "usage", "cost", "tracing", "logging", "latency"),
     "beacon", None, "A beacon turning in the dark: something is always watching."),
    (("self-hosted", "local", "on-prem", "open model", "open-weight", "private", "offline", "sovereign"),
     "dome", None, "Something kept under glass, close to home."),
    (("escalation", "support", "ticket", "incident", "on-call", "triage", "runbook"),
     "stairs", None, "Steps up to a lit door: where a problem goes to get solved."),
    (("rate limit", "throttl", "backoff", "retry", "429", "quota", "queue"),
     "pillars", None, "A colonnade: things pass through at a steady pace."),
    (("cache", "redis", "key-value", "in-memory", "store"),
     "cube", None, "One solid block: fast, close and simple."),
    (("ledger", "blockchain", "audit", "tamper", "supply chain"),
     "monoliths", "chain", "A line of standing stones: each one placed after the last, none moved."),
    (("migration", "migrate", "cutover", "cut-over", "legacy", "replatform", "re-platform", "interoperab",
      "cross-cloud", "multi-cloud", "bridge"),
     "arch", None, "A lone arch over still water: the way across from the old system to the new."),
    (("agent", "assistant", "chatbot", "claude", "gpt", "copilot", "llm"),
     "sphere", None, "A mirror that answers back."),
]

# hero: places that suit it, how much of the frame it fills, symmetric (centred) or not
# Hero size in metres per unit: big enough that a person beside it looks small.
SCALE = {"monoliths": 2.3, "portal": 1.7, "sphere": 2.8, "dome": 3.0, "ring": 1.9, "stack": 2.6, "stairs": 1.6,
         "screen": 2.2, "pillars": 1.7, "beacon": 2.0, "cube": 2.7, "arch": 1.6}
FRONT_LIT = {"portal", "stairs", "cube", "pillars"}      # faces toward the camera; light them from the front

HEROES = {
    "monoliths": dict(places=["desert", "saltflat", "meadow"], fill=0.5, centred=False),
    "portal": dict(places=["desert", "sea", "meadow"], fill=0.55, centred=True),
    "sphere": dict(places=["meadow", "saltflat", "desert"], fill=0.36, centred=False),
    "dome": dict(places=["meadow", "desert", "night"], fill=0.3, centred=False),
    "ring": dict(places=["sea", "saltflat", "desert"], fill=0.58, centred=True),
    "stack": dict(places=["saltflat", "fog", "sea"], fill=0.46, centred=False),
    "stairs": dict(places=["desert", "fog"], fill=0.62, centred=True, lights=["golden", "dawn"], cam=(2.6, 3.6)),
    "screen": dict(places=["night"], fill=0.38, centred=False),
    "pillars": dict(places=["fog", "desert", "saltflat"], fill=0.6, centred=True),
    "beacon": dict(places=["night"], fill=0.66, centred=False),
    "cube": dict(places=["saltflat", "fog", "desert"], fill=0.42, centred=False),
    # stocks: extra film stocks this hero may use, on top of the light's own
    "arch": dict(places=["sea", "saltflat", "sea"], fill=0.5, centred=True, stocks=["mono"],   # sea twice: it suits the arch best
                 lights=["golden", "dusk", "dawn"]),
    "trails": dict(places=["night"], fill=0.5, centred=True),    # drawn by the classic trails scene
}

PLACES = {
    "meadow": dict(lights=["golden", "dawn", "overcast"], ground=((0.06, 0.06, 0.022), (0.19, 0.14, 0.05)), wet=0.0),
    "desert": dict(lights=["golden", "dusk"], ground=((0.24, 0.13, 0.065), (0.42, 0.26, 0.13)), wet=0.0),
    "saltflat": dict(lights=["dawn", "dusk", "overcast"], ground=((0.5, 0.48, 0.46), (0.66, 0.64, 0.6)), wet=0.65),
    "sea": dict(lights=["dusk", "dawn", "golden"], ground=((0.015, 0.04, 0.055), (0.03, 0.07, 0.09)), wet=1.0),
    "night": dict(lights=["night"], ground=((0.045, 0.032, 0.024), (0.09, 0.065, 0.045)), wet=0.0),
    "fog": dict(lights=["overcast", "dawn"], ground=((0.1, 0.105, 0.11), (0.16, 0.165, 0.17)), wet=0.0),
}

# sun: elevation (degrees), azimuth from straight ahead (degrees, sign chosen by the shot)
LIGHTS = {
    "golden": dict(elev=4.5, az=16, sun=(3.4, 2.0, 1.0), top=(0.03, 0.055, 0.1), hor=(0.62, 0.31, 0.14),
                   amb=0.22, fog=(0.34, 0.2, 0.12), fogd=0.003, clouds=0.45, stars=0, stocks=["portra", "faded70s"]),
    "dusk": dict(elev=-1.2, az=10, sun=(0.9, 0.4, 0.22), top=(0.012, 0.02, 0.05), hor=(0.52, 0.2, 0.1),
                 amb=0.38, fog=(0.22, 0.11, 0.09), fogd=0.003, clouds=0.4, stars=0, stocks=["faded70s", "portra"]),
    "dawn": dict(elev=7.0, az=58, sun=(2.5, 1.95, 1.55), top=(0.05, 0.1, 0.21), hor=(0.48, 0.4, 0.4),
                 amb=0.33, fog=(0.36, 0.33, 0.35), fogd=0.0035, clouds=0.35, stars=0, stocks=["ektachrome", "portra"]),
    "overcast": dict(elev=35.0, az=30, sun=(0.5, 0.5, 0.52), top=(0.2, 0.22, 0.25), hor=(0.36, 0.37, 0.38),
                     amb=0.75, fog=(0.31, 0.32, 0.34), fogd=0.008, clouds=0.0, stars=0, stocks=["bleach", "ektachrome"]),
    "night": dict(elev=24.0, az=40, sun=(0.09, 0.11, 0.17), top=(0.004, 0.008, 0.018), hor=(0.025, 0.035, 0.055),
                  amb=0.2, fog=(0.02, 0.03, 0.045), fogd=0.006, clouds=0.0, stars=1, stocks=["cinestill"]),
}

STOCKS = {
    # lift: black level; gain: white balance; contrast: S-curve; sat; split toning; halation; bloom; grain
    "portra": dict(lift=(0.032, 0.03, 0.028), gain=(1.03, 1.0, 0.95), contrast=0.3, sat=0.9,
                   shadows=(0.0, 0.008, 0.014), highs=(0.02, 0.008, -0.012), halation=0.5, bloom=0.07, grain=0.03),
    "ektachrome": dict(lift=(0.016, 0.02, 0.03), gain=(0.98, 1.0, 1.04), contrast=0.42, sat=1.06,
                       shadows=(-0.004, 0.004, 0.02), highs=(0.0, 0.0, 0.0), halation=0.3, bloom=0.08, grain=0.025),
    "faded70s": dict(lift=(0.045, 0.04, 0.03), gain=(1.0, 0.96, 0.86), contrast=0.22, sat=0.8,
                     shadows=(0.0, 0.02, 0.012), highs=(0.03, 0.014, -0.02), halation=0.75, bloom=0.1, grain=0.04),
    "cinestill": dict(lift=(0.018, 0.024, 0.036), gain=(1.0, 0.98, 1.0), contrast=0.34, sat=1.0,
                      shadows=(-0.01, 0.01, 0.03), highs=(0.02, 0.0, -0.01), halation=1.35, bloom=0.12, grain=0.035),
    "bleach": dict(lift=(0.02, 0.02, 0.022), gain=(1.0, 1.0, 1.0), contrast=0.48, sat=0.55,
                   shadows=(0.0, 0.004, 0.01), highs=(0.01, 0.008, 0.0), halation=0.25, bloom=0.08, grain=0.03),
    # Black and white, like a fast, contrasty press film: deep blacks, bright whites, coarse grain, a hint of warm paper.
    "mono": dict(lift=(0.016, 0.015, 0.014), gain=(1.14, 1.14, 1.14), contrast=0.9, sat=0.0,
                 shadows=(0.0, 0.0, 0.004), highs=(0.012, 0.008, 0.0), halation=0.35, bloom=0.07, grain=0.055),
}

HERO_LOOK = {
    # main surface colour, metal colour, mirror tint, light colour
    "monoliths": dict(col=[(0.2, 0.17, 0.15), (0.32, 0.29, 0.26), (0.09, 0.08, 0.075)], glow=(1.0, 0.7, 0.4)),
    "portal": dict(col=[(0.62, 0.2, 0.06), (0.7, 0.62, 0.52), (0.5, 0.12, 0.07)], glow=(1.0, 0.72, 0.42)),
    "sphere": dict(col=[(0.3, 0.3, 0.3)], glow=(1.0, 0.8, 0.6)),
    "dome": dict(col=[(0.55, 0.52, 0.48), (0.25, 0.24, 0.23)], glow=(1.0, 0.8, 0.6)),
    "ring": dict(col=[(0.4, 0.38, 0.35)], glow=(1.0, 0.8, 0.6)),
    "stack": dict(col=[(0.78, 0.76, 0.72), (0.2, 0.2, 0.21), (0.62, 0.4, 0.22)], glow=(1.0, 0.66, 0.32)),
    "stairs": dict(col=[(0.62, 0.56, 0.48), (0.7, 0.68, 0.66)], glow=(1.0, 0.7, 0.4)),
    "screen": dict(col=[(0.05, 0.05, 0.05)], glow=(1.0, 0.7, 0.45)),
    "pillars": dict(col=[(0.62, 0.56, 0.48), (0.72, 0.7, 0.68)], glow=(1.0, 0.7, 0.4)),
    "beacon": dict(col=[(0.72, 0.7, 0.66), (0.62, 0.2, 0.08)], glow=(1.0, 0.82, 0.55)),
    "cube": dict(col=[(0.05, 0.05, 0.055), (0.62, 0.2, 0.06), (0.7, 0.68, 0.64)], glow=(1.0, 0.7, 0.4)),
    "arch": dict(col=[(0.6, 0.58, 0.55), (0.56, 0.49, 0.41), (0.3, 0.29, 0.28)], glow=(1.0, 0.7, 0.4)),
}
METALS = [(0.75, 0.5, 0.28), (0.62, 0.62, 0.64), (0.3, 0.3, 0.32)]    # bronze, steel, dark steel


@dataclass
class Shot:
    topic: str
    hero: str
    variant: str | None
    why: str
    place: str
    light: str
    stock: str
    seed: int
    side: int = 1                       # which third the hero sits on (-1 left, 1 right, 0 centre)
    figure: bool = True
    data: list = field(default_factory=list)
    data_hi: int = 0
    s: float = 1.5                      # hero scale (metres per unit)
    zoom: float = 2.2
    cam_h: float = 1.5
    horizon: float = -0.17              # where the horizon sits (uv y, -0.5 bottom .. 0.5 top)
    colour: int = 0                     # which of the hero's colours
    metal: int = 0
    aspect: float = 1.6                 # width / height of the frame

    def label(self) -> str:
        return f"{self.hero}{'/' + self.variant if self.variant else ''} · {self.place} · {self.light} · {self.stock} · seed {self.seed}"


def _score(text: str, words: tuple) -> int:
    t = f" {text.lower()} "
    return sum(1 for w in words if re.search(r"(?<![a-z])" + re.escape(w), t))


def direct(topic: str, seed: int = 1, **override) -> Shot:
    """Pick the metaphor for a topic, then place, light, stock and composition.
    The topic can be "title || more words": words in the title count three times.
    Anything in `override` (hero, variant, place, light, stock, side, figure...) wins."""
    title, _, body = topic.partition("||")
    best, best_score = METAPHORS[-1], 0
    for m in METAPHORS:
        sc = 3 * _score(title, m[0]) + _score(body, m[0])
        if sc > best_score:
            best, best_score = m, sc
    _, hero, variant, why = best
    if override.get("hero"):
        hero = override["hero"]
        variant = override.get("variant", next((m[2] for m in METAPHORS if m[1] == hero), None))
        why = next((m[3] for m in METAPHORS if m[1] == hero and m[2] == variant), why)
    # The seed alone decides the choices (not the wording of the topic), and every choice is
    # drawn even when overridden, so a seed keeps its look when the text or one setting changes.
    rng = random.Random(f"{hero}|{variant}|{seed}")
    info = HEROES[hero]
    place = rng.choice(info["places"])
    place = override.get("place") or place
    lights = [l for l in PLACES[place]["lights"] if l in info.get("lights", PLACES[place]["lights"])] or PLACES[place]["lights"]
    light = rng.choice(lights)
    light = override.get("light") or light
    stock = rng.choice(LIGHTS[light]["stocks"] + info.get("stocks", []))
    stock = override.get("stock") or stock
    side = rng.choice([-1, 1])
    side = 0 if info["centred"] else side
    shot = Shot(topic=topic, hero=hero, variant=override.get("variant", variant), why=why, place=place, light=light,
                stock=stock, seed=seed, side=override.get("side", side))
    shot.zoom = rng.uniform(2.0, 2.6)
    shot.cam_h = rng.uniform(*info.get("cam", (1.1, 1.7)))
    shot.horizon = -0.08 if place in ("sea", "saltflat") else rng.uniform(-0.22, -0.15)
    shot.colour = rng.randrange(len(HERO_LOOK[hero]["col"]))
    shot.metal = rng.randrange(len(METALS))
    if hero == "monoliths":
        n = rng.randint(5, 7)
        base = [rng.uniform(1.6, 3.2)]
        for _ in range(n - 1):
            base.append(max(1.2, base[-1] + rng.uniform(-1.0, 1.8)))
        shot.data = [round(v, 2) for v in base]
        shot.data_hi = int(np.argmax(base)) if rng.random() < 0.5 else rng.randrange(n)
    elif hero == "stack":
        shot.data_hi = rng.randrange(1, 5)
    shot.s = SCALE.get(hero, 1.5)
    shot.figure = override.get("figure", hero not in ("trails",))
    for k, v in override.items():
        if hasattr(shot, k) and v is not None and k not in ("hero",):
            setattr(shot, k, v)
    return shot


# ------------------------------------------------------------------ geometry of each hero (in units of s)
def hero_width(shot: Shot) -> float:
    if shot.hero == "monoliths":
        return len(shot.data) * 1.4 + 0.8
    return {"portal": 11.2, "stairs": 10.0, "screen": 6.8, "ring": 6.6, "pillars": 5.6, "dome": 5.2,
            "sphere": 3.6, "stack": 3.4, "beacon": 1.2, "cube": 5.0, "arch": 19.0}.get(shot.hero, 4.0)


def hero_bounds(shot: Shot):
    """Height used for framing, and a bounding sphere (centre, radius), in units of s."""
    h = shot.hero
    if h == "monoliths":
        n, mx = len(shot.data), max(shot.data)
        return mx, (0.0, mx / 2, 0.0), math.hypot(n * 0.75 + 0.5, mx / 2) + 0.6
    return {
        "portal": (7.2, (0.0, 3.6, 0.0), 7.0),
        "sphere": (3.6, (0.0, 1.8, 0.0), 1.95),
        "dome": (2.5, (0.0, 1.2, 0.0), 2.9),
        "ring": (5.9, (0.0, 2.55, 0.0), 3.45),
        "stack": (4.4, (0.0, 2.6, 0.0), 2.9),
        "stairs": (10.5, (0.0, 5.0, 3.8), 8.6),
        "screen": (5.4, (0.0, 3.4, 0.0), 4.0),
        "pillars": (6.5, (0.0, 3.2, 9.6), 12.0),
        "beacon": (9.1, (0.0, 4.6, 0.0), 4.9),
        "cube": (4.3, (0.0, 2.3, 0.0), 3.6),
        "arch": (3.7, (0.0, 1.85, 0.0), 6.9),
    }[h]


def _v(x):
    return "vec3(" + ", ".join(f"{float(c):.5f}" for c in x) + ")"


def compose(shot: Shot) -> dict:
    """Camera, hero and figure positions so the shot follows the rule of thirds."""
    s = shot.s
    height, bc, br = hero_bounds(shot)
    info = HEROES[shot.hero]
    zoom = shot.zoom
    pitch = math.atan(-shot.horizon / zoom)
    dist = max(height * s * zoom / info["fill"], hero_width(shot) * s * zoom / (shot.aspect * 0.74))
    if shot.hero == "pillars":
        dist = 7.0 * s
    ux = shot.aspect / 6.0 * shot.side                       # a third of the way in from the centre
    hx = ux * dist / zoom
    hero = (hx, 0.0, dist)
    cam = (0.0, shot.cam_h, 0.0)
    target = (0.0, shot.cam_h + math.tan(pitch) * 10.0, 10.0)
    # The person: small, for scale, placed where the hero's story needs them.
    fig, yaw = None, 0.0
    if shot.figure:
        if shot.hero == "portal" and shot.variant != "door":
            fig = (hx + 0.35 * s, 2.75 * s - math.sqrt((1.75 * s) ** 2 - (0.35 * s) ** 2), dist)
        elif shot.hero == "portal":
            fig = (hx + 0.5 * s, 0.0, dist - 1.6 * s)
        elif shot.hero == "stairs":
            fig = (hx + 0.7 * s, 4 * 0.3 * s, dist + 3 * 0.55 * s)
        elif shot.hero == "pillars":
            fig = (0.3 * s, 0.0, dist + 5.0 * s)
        elif shot.hero == "screen":
            fig = (hx - shot.side * 2.6 * s, 0.0, dist - 6.0 * s)
        elif shot.hero == "ring":
            fig = (hx + 1.0 * s, 0.0, dist - 2.2 * s)
        elif shot.hero == "arch":                              # halfway across, on the deck
            fig = (hx + 1.9 * s, 3.47 * s, dist - 0.3 * s)
            yaw = 1.35
        else:
            half = hero_width(shot) * 0.5
            fig = (hx - (shot.side or 1) * (half + 0.9) * s, 0.0, dist + 0.6 * s)
            yaw = 0.6 * (shot.side or 1)
    bcw = (hx + bc[0] * s, bc[1] * s, dist + bc[2] * s)
    brw = br * s
    if fig:                                                   # grow the bounding sphere to hold the person
        d = math.dist(bcw, (fig[0], fig[1] + 0.9, fig[2]))
        if d + 1.0 > brw:
            newr = (brw + d + 1.0) / 2
            k = (newr - brw) / d
            bcw = tuple(bcw[i] + ((fig[0], fig[1] + 0.9, fig[2])[i] - bcw[i]) * k for i in range(3))
            brw = newr
    lt = LIGHTS[shot.light]
    az = math.radians(lt["az"]) * (-(shot.side or 1))       # the sun sits across from the hero
    if shot.hero in FRONT_LIT and shot.light in ("golden", "dawn", "overcast"):
        az = math.radians(180 - 35) * (-(shot.side or 1))     # from behind the camera, raking across the face
    el = math.radians(lt["elev"])
    sun = (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))
    return dict(cam=cam, target=target, zoom=zoom, hero=hero, fig=fig, yaw=yaw, bound_c=bcw, bound_r=brw,
                sun=sun, dist=dist, pitch=pitch)


def header(shot: Shot) -> str:
    c = compose(shot)
    lt, pl, look = LIGHTS[shot.light], PLACES[shot.place], HERO_LOOK[shot.hero]
    data = (shot.data + [0.0] * 8)[:8]
    defs = [
        f"#define HERO_{shot.hero.upper()} 1",
        f"#define ENV_{shot.place.upper()} 1",
        f"#define FIGURE {1 if c['fig'] else 0}",
        f"#define STARS {lt['stars']}",
    ]
    if shot.variant:
        defs.append(f"#define VARIANT_{shot.variant.upper()} 1")
    consts = {
        "CAM_POS": _v(c["cam"]), "CAM_TARGET": _v(c["target"]), "ZOOM": f"{c['zoom']:.4f}",
        "SUN_DIR": _v(c["sun"]), "SUN_COL": _v(lt["sun"]), "SKY_TOP": _v(lt["top"]), "SKY_HOR": _v(lt["hor"]),
        "AMBIENT": f"{lt['amb']:.4f}", "FOG_COL": _v(lt["fog"]), "FOG_DENSITY": f"{lt['fogd'] * (2.2 if shot.place == 'fog' else 1.0):.5f}",
        "CLOUDS": f"{lt['clouds']:.3f}",
        "GROUND_A": _v(pl["ground"][0]), "GROUND_B": _v(pl["ground"][1]), "WET": f"{pl['wet']:.3f}",
        "HERO_POS": _v(c["hero"]), "S": f"{shot.s:.4f}", "HERO_COL": _v(look["col"][shot.colour % len(look['col'])]),
        "HERO_METAL": _v(METALS[shot.metal]), "MIRROR_TINT": _v((0.92, 0.88, 0.8)), "GLOW_COL": _v(look["glow"]),
        "FIG_POS": _v(c["fig"] or (0, -100, 0)), "FIG_YAW": f"{c['yaw']:.4f}",
        "BOUND_C": _v(c["bound_c"]), "BOUND_R": f"{c['bound_r']:.4f}",
        "DUST": f"{0.6 if shot.light in ('golden', 'dusk') else 0.3:.3f}", "SEEDF": f"{shot.seed * 1.7:.3f}",
    }
    lines = defs + [f"const vec3 {k} = {v};" if v.startswith("vec3") else f"const float {k} = {v};" for k, v in consts.items()]
    lines.append(f"const int DATA_N = {max(len(shot.data), 1)};")
    lines.append(f"const int DATA_HI = {shot.data_hi};")
    lines.append("const float DATA[8] = float[8](" + ", ".join(f"{float(x):.3f}" for x in data) + ");")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ rendering
PAGE = """<!doctype html><html><body style="margin:0;background:#000">
<canvas id="c" width="{w}" height="{h}"></canvas>
<script>
const gl = document.getElementById('c').getContext('webgl2', {{preserveDrawingBuffer: true, antialias: false, premultipliedAlpha: false, alpha: true}});
function sh(type, src) {{
  const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {{ window.err = gl.getShaderInfoLog(s); throw new Error(window.err); }}
  return s;
}}
const prog = gl.createProgram();
gl.attachShader(prog, sh(gl.VERTEX_SHADER, `#version 300 es
in vec2 p; void main() {{ gl_Position = vec4(p, 0.0, 1.0); }}`));
gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, {frag}));
gl.linkProgram(prog);
if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {{ window.err = gl.getProgramInfoLog(prog); throw new Error(window.err); }}
gl.useProgram(prog);
const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc);
gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
gl.uniform2f(gl.getUniformLocation(prog, 'uRes'), {w}, {h});
gl.uniform1f(gl.getUniformLocation(prog, 'uSeed'), {seed});
const uT = gl.getUniformLocation(prog, 'uT');
const px = new Uint8Array({w} * {h} * 4);
window.frame = (t) => {{
  gl.uniform1f(uT, t); gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.readPixels(0, 0, {w}, {h}, gl.RGBA, gl.UNSIGNED_BYTE, px);
  let s = ''; for (let i = 0; i < px.length; i += 0x8000) s += String.fromCharCode.apply(null, px.subarray(i, i + 0x8000));
  return btoa(s);
}};
window.ready = true;
</script></body></html>"""

MAIN = """
out vec4 outColor;
vec3 aces(vec3 x) { return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
void main() {
    vec2 uv = (gl_FragCoord.xy - 0.5 * uRes) / uRes.y;
    vec4 c = renderScene(uv);
    outColor = vec4(pow(aces(max(c.rgb, 0.0) * 0.95), vec3(1.0 / 2.2)), c.a);
}
"""


def fragment(shot: Shot) -> str:
    return ("#version 300 es\nprecision highp float;\n" + header(shot) + (HERE / "common.glsl").read_text()
            + (HERE / "studio.glsl").read_text() + MAIN)


def render(shot: Shot, times: list[float], size: tuple[int, int] = (W, H), scale: float = RENDER) -> list[tuple[np.ndarray, np.ndarray]]:
    """(colour 0..1, depth 0..1) at `size` for each loop time."""
    return list(render_each(shot, times, size, scale))


def render_each(shot: Shot, times: list[float], size: tuple[int, int] = (W, H), scale: float = RENDER):
    """Like render, but hands back one frame at a time (a loop is too big to hold at once)."""
    from playwright.sync_api import sync_playwright

    ow, oh = size
    rw, rh = int(ow * scale), int(oh * scale)
    html = PAGE.format(w=rw, h=rh, seed=float(shot.seed), frag=json.dumps(fragment(shot)))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                           "--ignore-gpu-blocklist"])
        page = browser.new_page(viewport={"width": rw, "height": rh})
        page.set_content(html)
        try:
            page.wait_for_function("window.ready === true", timeout=30000)
        except Exception:
            raise SystemExit("The studio shader didn't compile:\n" + str(page.evaluate("window.err || ''")))
        for t in times:
            raw = np.frombuffer(base64.b64decode(page.evaluate(f"window.frame({t})")), np.uint8).reshape(rh, rw, 4)[::-1]
            im = Image.fromarray(np.ascontiguousarray(raw), "RGBA").resize((ow, oh), Image.LANCZOS)
            a = np.asarray(im, np.float32) / 255
            yield a[..., :3], a[..., 3]
        browser.close()


# ------------------------------------------------------------------ lens and film
def _blur(a: np.ndarray, r: float) -> np.ndarray:
    if r <= 0:
        return a
    mode = "RGB" if a.ndim == 3 else "L"
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), mode)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def _depth_m(d: np.ndarray) -> np.ndarray:
    return np.exp((1.0 - d) * 2.0 * math.log(1501.0)) - 1.0


def sun_on_screen(shot: Shot, w: int, h: int):
    c = compose(shot)
    ro, ta = np.array(c["cam"]), np.array(c["target"])
    f = (ta - ro) / np.linalg.norm(ta - ro)
    r = np.cross([0, 1, 0], f); r /= np.linalg.norm(r)
    u = np.cross(f, r)
    sd = np.array(c["sun"])
    z = sd @ f
    if z <= 0.05:
        return None
    ux, uy = c["zoom"] * (sd @ r) / z, c["zoom"] * (sd @ u) / z
    return (w / 2 + ux * h, h / 2 - uy * h)


def finish(shot: Shot, frames: list[tuple[np.ndarray, np.ndarray]], grain: bool = True) -> list[np.ndarray]:
    st = STOCKS[shot.stock]
    c = compose(shot)
    focus = c["dist"]
    H, W = frames[0][1].shape
    k = H / 400.0                                              # lens effects scale with the image
    ys, xs = np.mgrid[0:H, 0:W]
    rr = np.sqrt(((xs - W / 2) / (W / 2)) ** 2 + ((ys - H / 2) / (H / 2)) ** 2)
    vignette = (1.0 - 0.32 * np.clip(rr / 1.25, 0, 1) ** 2.2).astype(np.float32)
    sun = sun_on_screen(shot, W, H) if shot.light in ("golden", "dusk", "dawn") else None
    rng = np.random.default_rng(shot.seed)
    g = rng.normal(0, 1, (H, W)).astype(np.float32)
    g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1)) / 3 * st["grain"]
    out = []
    for rgb, depth in frames:
        x = rgb
        # Depth of field: sharp at the hero, softer in front and behind.
        depth = np.clip(depth, 0.5, 1.0)
        z = _depth_m(depth)
        coc = np.clip(np.abs(1.0 - focus / np.maximum(z, 0.1)) * 0.9, 0, 3.0)
        layers = [x, _blur(x, 1.2 * k), _blur(x, 2.6 * k), _blur(x, 4.5 * k)]
        i0 = np.clip(np.floor(coc).astype(int), 0, 2)
        f = (coc - i0)[..., None]
        stack = np.stack(layers)
        x = stack[i0, ys, xs] * (1 - f) + stack[i0 + 1, ys, xs] * f
        lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        # Light shafts: bright sky streaked away from the sun.
        if sun is not None:
            sky = np.clip((lum - 0.45) / 0.55, 0, 1) * (depth < 0.52)
            acc = np.zeros_like(sky)
            im = Image.fromarray((sky * 255).astype(np.uint8), "L")
            for j in range(1, 18):
                sc = 1.0 + 0.028 * j
                cx, cy = sun
                a = (1 / sc, 0, cx - cx / sc, 0, 1 / sc, cy - cy / sc)
                acc += np.asarray(im.transform((W, H), Image.AFFINE, a, Image.BILINEAR), np.float32) / 255 * (1 - j / 18)
            x = x + (acc / 9.0)[..., None] * np.array(LIGHTS[shot.light]["sun"], np.float32) / 3.2 * 0.5
        # Bloom and halation (red-orange glow around bright edges, like film).
        hi = np.clip((lum - 0.62) / 0.38, 0, 1)
        halo = np.clip(_blur(hi, 7 * k) - 0.6 * hi, 0, 1)
        x = x + halo[..., None] * np.array([1.0, 0.35, 0.12], np.float32) * st["halation"] * 0.6 \
            + _blur(x * hi[..., None], 14 * k) * st["bloom"] * 3.0
        # The stock: white balance, contrast, saturation, split toning, lifted blacks.
        x = np.clip(x * np.array(st["gain"], np.float32), 0, 1.2)
        x = x / (1 + 0.18 * x) * 1.1
        x = np.clip(x, 0, 1)
        x = x + st["contrast"] * (x * x * (3 - 2 * x) - x)
        lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        x = lum[..., None] + (x - lum[..., None]) * st["sat"]
        w = lum[..., None]
        x = x + np.array(st["shadows"], np.float32) * (1 - w) ** 2 + np.array(st["highs"], np.float32) * w ** 2
        lift = np.array(st["lift"], np.float32)
        x = lift + x * (1 - lift)
        # The lens: a little colour fringing toward the edges, and vignette.
        fr = Image.fromarray(np.clip(x * 255, 0, 255).astype(np.uint8), "RGB")
        def zoom(ch, k):
            return np.asarray(fr.getchannel(ch).transform((W, H), Image.AFFINE, (1 / k, 0, W / 2 * (1 - 1 / k), 0, 1 / k, H / 2 * (1 - 1 / k)), Image.BILINEAR), np.float32) / 255
        if st["sat"] > 0:                                      # black and white has no colour to fringe
            x = np.stack([zoom(0, 1.003), zoom(1, 1.0015), x[..., 2]], -1)
        x = x * vignette[..., None]
        if grain:
            x = x + g[..., None] * (0.55 + 0.45 * x)
        out.append(np.clip(x, 0, 1))
    return out


def still(shot: Shot, t: float = 0.66, grain: bool = True, size: tuple[int, int] = (W, H)) -> np.ndarray:
    shot.aspect = size[0] / size[1]
    return finish(shot, render(shot, [t], size), grain)[0]


HERO_ALT = {
    "monoliths": "Stone bars standing like a bar chart", "portal": "A wall with a round gate cut through it",
    "sphere": "A giant mirror ball", "dome": "A glass dome over a small machine", "ring": "A giant ring standing upright",
    "stack": "Slabs floating in a stack, one of them glowing", "stairs": "Steps leading up to a lit door",
    "screen": "A giant glowing screen", "pillars": "A long colonnade", "beacon": "A beacon tower sweeping its light",
    "cube": "A giant stone cube", "arch": "A lone concrete arch bridge",
}
PLACE_ALT = {"meadow": "in a meadow", "desert": "in the desert", "saltflat": "on a wet salt flat", "sea": "in a calm sea",
             "night": "in the desert", "fog": "in fog"}
LIGHT_ALT = {"golden": "at golden hour", "dusk": "at dusk", "dawn": "at dawn", "overcast": "under a grey sky", "night": "at night"}


def describe(shot: Shot) -> str:
    """One plain sentence of what the image shows, for screen readers."""
    what = HERO_ALT.get(shot.hero, "A large object")
    if shot.hero == "portal" and shot.variant == "door":
        what = "A wall with a lit doorway"
    if shot.hero == "stack" and shot.variant == "pages":
        what = "Pages floating in a stack, one of them lit"
    who = ", with a person standing nearby for scale" if shot.figure else ""
    if shot.figure and shot.hero == "arch":
        who = ", with a person crossing it"
    tone = ", in black and white" if shot.stock == "mono" else ""
    return f"{what} {PLACE_ALT.get(shot.place, '')} {LIGHT_ALT.get(shot.light, '')}{tone}{who}.".replace("  ", " ")


# ------------------------------------------------------------------ keeping it fresh
# Every image made is written to history.json. When no seed is given, the director tries
# seeds until it finds the look least like what it has made lately (same place, light,
# stock, or the same hero in the same place all count against a candidate).
HISTORY = HERE / "history.json"


def load_history() -> list[dict]:
    try:
        return json.loads(HISTORY.read_text())
    except (OSError, ValueError):
        return []


def record(shot: Shot, where: str) -> None:
    import datetime
    hist = [h for h in load_history() if h.get("file") != where]
    hist.append(dict(date=datetime.date.today().isoformat(), file=where, topic=shot.topic.split("||")[0].strip()[:80],
                     hero=shot.hero, variant=shot.variant, place=shot.place, light=shot.light, stock=shot.stock, seed=shot.seed))
    HISTORY.write_text(json.dumps(hist[-300:], indent=1) + "\n")


def staleness(shot: Shot, hist: list[dict]) -> float:
    score = 0.0
    for age, h in enumerate(reversed(hist[-40:])):
        w = 1.0 / (1.0 + 0.15 * age)                         # recent images count most
        score += w * ((h["place"] == shot.place) + (h["light"] == shot.light) + 0.5 * (h["stock"] == shot.stock)
                      + 2.0 * (h["hero"] == shot.hero and h["place"] == shot.place)
                      + 3.0 * (h["place"] == shot.place and h["light"] == shot.light and h["stock"] == shot.stock))
    return score


def fresh_seeds(topic: str, n: int = 1, tries: int = 30, **override) -> list[int]:
    """The n seeds (of the first `tries`) whose looks are least like recent images, all different from each other."""
    hist = load_history()
    picked: list[int] = []
    pool = {sd: direct(topic, sd, **override) for sd in range(1, tries + 1)}
    for _ in range(min(n, tries)):
        best = min((sd for sd in pool if sd not in picked),
                   key=lambda sd: (staleness(pool[sd], hist + [asdict(pool[q]) for q in picked]), sd))
        picked.append(best)
    return picked


def topic_of(project: dict) -> str:
    return project.get("title", "") + " || " + " ".join([project.get("summary", ""), project.get("pitch", ""),
                                                         " ".join(project.get("stack", []))])


def seed_of(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest(), 16) % 1000
