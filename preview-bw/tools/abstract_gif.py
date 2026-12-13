#!/usr/bin/env python3
"""Film-look art for every project and post: original images and seamless loops,
made from a topic, with no reference needed.

Two kinds of scene:

  studio   tools/film/studio.py + studio.glsl. A director reads the topic (a project's
           title, summary and stack, or any phrase), picks a visual metaphor (a bar chart in
           stone for metrics, a gate for approvals, a lit door for sign-in, a ring for
           integrations, a beacon for monitoring...), then a place, a light and a film stock
           that suit it, and frames the shot by the rule of thirds with a person for scale.
           The shader draws it; a lens and film finish adds depth of field, light shafts,
           halation, the stock's colour and grain. Each seed is a different candidate.
  classic  hand-made scenes in tools/film/<scene>.glsl: monoliths, portal, trails, screen, meadow.

Each project gets one ten-second loop in three files:

    assets/media/art/<slug>.gif   10 frames a second, for sharing (X, LinkedIn, READMEs)
    assets/media/art/<slug>.mp4   20 frames a second, two loops long, full colour and much smaller:
                                  the site plays this
    assets/media/art/<slug>.png   shown to visitors who turn on reduced motion
    assets/media/grain.png        film grain the page lays over the video and still

Usage:
    python3 tools/abstract_gif.py                         # make the project loops that are missing
    python3 tools/abstract_gif.py --only cinematch        # remake one project
    python3 tools/abstract_gif.py --force                 # remake all of them
    python3 tools/abstract_gif.py --list                  # what each project's art is, and why
    python3 tools/abstract_gif.py --only <slug> --variants 8          # eight candidates to choose from
    python3 tools/abstract_gif.py --topic "The customer side of RAG"  # a 1600x900 post image
    python3 tools/abstract_gif.py --topic "..." --variants 6          # candidates for a topic
    python3 tools/abstract_gif.py --topic "..." --seed 4 --size 1200x675
    python3 tools/abstract_gif.py --notes                 # a post image for every Field note
    python3 tools/abstract_gif.py --check                 # test that every loop is seamless
    python3 tools/abstract_gif.py --vocab                 # everything the studio can draw, and how much it's been used
    python3 tools/abstract_gif.py --scene trails --preview   # stills of a classic scene, to tune it

Pick a project's art in data/projects.json:
    "art": {"seed": 8}                                    studio, the director picks the rest
    "art": {"seed": 3, "place": "sea", "light": "dusk"}   studio, with some choices pinned
    "art": {"hero": "ring", "seed": 2}                    studio, a different metaphor
    "art": {"scene": "trails"}                            a classic scene
Studio choices: hero (monoliths, portal + variant round/door, sphere, dome, ring, stack +
variant layers/pages, stairs, screen, pillars, beacon, cube, arch), place (meadow, desert,
saltflat, sea, night, fog), light (golden, dusk, dawn, overcast, night), stock (portra,
ektachrome, faded70s, cinestill, bleach, mono), side (-1, 0, 1), figure (true/false).

Loop rule: everything that moves must end exactly where it started, so a loop reads
as endless motion and never as a reset. Shaders keep to it with the helpers in
common.glsl (driftFbm for clouds, haze and water; dustField for particles; pfbm1
for scenery that pans; loopv for sways; rotations by whole steps of a symmetry).
Every render checks it: the frame after the last must match the first, and the step
across the seam must be no bigger than any other step.

Needs: pip3 install numpy pillow playwright && python3 -m playwright install chromium,
and ffmpeg (brew install ffmpeg).
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "media" / "art"
SHADERS = Path(__file__).resolve().parent / "film"

W, H = 640, 400            # output size (16:10)
RENDER = 1.5               # rendered 1.5x larger, then scaled down for smooth edges
FRAMES = 200               # ten seconds at 20 frames a second (the video)
GIF_STEP = 2               # the GIF takes every other frame: 10 a second, a smaller file
FRAME_MS = 100
SCENES = ["monoliths", "portal", "trails", "screen", "meadow"]

PAGE = """<!doctype html><html><body style="margin:0;background:#000">
<canvas id="c" width="{w}" height="{h}"></canvas>
<script>
const gl = document.getElementById('c').getContext('webgl2', {{preserveDrawingBuffer: true, antialias: false}});
function sh(type, src) {{
  const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
  return s;
}}
const prog = gl.createProgram();
gl.attachShader(prog, sh(gl.VERTEX_SHADER, `#version 300 es
in vec2 p; void main() {{ gl_Position = vec4(p, 0.0, 1.0); }}`));
gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, {frag}));
gl.linkProgram(prog);
if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
gl.useProgram(prog);
const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc);
gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
gl.uniform2f(gl.getUniformLocation(prog, 'uRes'), {w}, {h});
gl.uniform1f(gl.getUniformLocation(prog, 'uSeed'), {seed});
const uT = gl.getUniformLocation(prog, 'uT');
window.frame = (t) => {{ gl.uniform1f(uT, t); gl.drawArrays(gl.TRIANGLES, 0, 3); return gl.canvas.toDataURL('image/png'); }};
window.ready = true;
</script></body></html>"""

MAIN = """
out vec4 outColor;
vec3 aces(vec3 x) { return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
void main() {
    vec2 uv = (gl_FragCoord.xy - 0.5 * uRes) / uRes.y;
    vec3 c = aces(max(render(uv), 0.0) * 0.9);
    outColor = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
}
"""


def fragment(scene: str) -> str:
    return "#version 300 es\nprecision highp float;\n" + (SHADERS / "common.glsl").read_text() + \
        (SHADERS / f"{scene}.glsl").read_text() + MAIN


def render(scene: str, seed: int, times: list[float]) -> list[np.ndarray]:
    """Render the scene at each loop time; returns RGB float frames, 0..1, at W x H."""
    from playwright.sync_api import sync_playwright

    rw, rh = int(W * RENDER), int(H * RENDER)
    html = PAGE.format(w=rw, h=rh, seed=float(seed), frag=json.dumps(fragment(scene)))
    frames = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                           "--ignore-gpu-blocklist"])
        page = browser.new_page(viewport={"width": rw, "height": rh})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content(html)
        try:
            page.wait_for_function("window.ready === true", timeout=20000)
        except Exception:
            raise SystemExit(f"Shader {scene} didn't compile:\n" + "\n".join(errors))
        for t in times:
            url = page.evaluate(f"window.frame({t})")
            im = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGB")
            frames.append(np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255)
        browser.close()
    return frames


# ------------------------------------------------------------------ film finish
_ys, _xs = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = 1.0 - 0.38 * np.clip(((_xs - W / 2) / (W * 0.6)) ** 2 + ((_ys - H / 2) / (H * 0.68)) ** 2, 0, 1) ** 1.4
HALATION = np.array([1.0, 0.36, 0.14], np.float32)     # red-orange glow film gets around highlights
SHADOWS = np.array([0.02, 0.035, 0.04], np.float32)    # lifted, slightly teal blacks


def blur(a: np.ndarray, radius: float) -> np.ndarray:
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), np.float32) / 255


def finish(frames: list[np.ndarray], seed: int, grainy: bool = True) -> list[np.ndarray]:
    """Film finish. grainy=False leaves the grain out (the video gets its grain from the page)."""
    rng = np.random.default_rng(seed)
    # Grain stays put between frames: moving grain looks lovely but makes GIFs enormous.
    grain = rng.normal(0, 1, (H, W)).astype(np.float32)
    grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1)) / 3 * 0.035
    chroma = rng.normal(0, 1, (H, W, 3)).astype(np.float32) * 0.008
    out = []
    for x in frames:
        lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        hi = np.clip((lum - 0.6) / 0.4, 0, 1)
        halo = np.clip(blur(hi, 8) - 0.6 * hi, 0, 1)        # glow around highlights, not over them
        x = x + halo[..., None] * HALATION * 0.6 + blur(x, 18) * 0.1
        x = x / (1 + 0.22 * x) * 1.12                      # soft shoulder on the highlights
        x = np.clip(x, 0, 1)
        x = x + 0.35 * (x * x * (3 - 2 * x) - x)            # gentle S-curve for contrast
        lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        x = lum[..., None] + (x - lum[..., None]) * 0.92     # a touch less saturated, like print film
        x = SHADOWS + x * (1 - SHADOWS)
        x = x * VIGNETTE[..., None]
        if grainy:
            x = x + grain[..., None] * (0.6 + 0.4 * x) + chroma
        out.append(np.clip(x, 0, 1))
    return out


def steady(frames: list[np.ndarray], levels: int = 64, band: float = 0.8) -> list[np.ndarray]:
    """Change a pixel only when it has moved most of a step, so tiny flickers don't
    rewrite the whole frame (much smaller GIFs). Laps the loop until the state at the end
    of a lap equals the state at its start, so the last frame flows exactly into the first."""
    q = np.round(frames[-1] * (levels - 1))
    for _ in range(6):
        start, out = q.copy(), []
        for f in frames:
            v = f * (levels - 1)
            q = np.where(np.abs(v - q) > band, np.round(v), q)
            out.append(q)
        if np.array_equal(q, start):
            break
    else:
        out[-1] = np.round(frames[-1] * (levels - 1))     # settle any last stragglers
    return [(o / (levels - 1) * 255).astype(np.uint8) for o in out]


def save_gif(frames: list[np.ndarray], path: Path) -> None:
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is needed to write the GIFs (brew install ffmpeg).")
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(frames):
            Image.fromarray(f, "RGB").save(f"{tmp}/f{i:03d}.png")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-framerate", str(1000 / FRAME_MS), "-i", f"{tmp}/f%03d.png",
             "-filter_complex",
             "[0]split[a][b];[a]palettegen=max_colors=255:reserve_transparent=1:stats_mode=full[p];"
             "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
             "-loop", "0", str(path)],
            check=True,
        )


def save_mp4(frames: list[np.ndarray], path: Path) -> None:
    """The same loop as an H.264 video: full colour, no dithering, and far smaller than
    the GIF, so it's what the website plays."""
    with tempfile.TemporaryDirectory() as tmp:
        for i, f in enumerate(frames + frames):            # two loops, end to end
            Image.fromarray(f, "RGB").save(f"{tmp}/f{i:03d}.png")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-framerate", str(FRAMES / 10), "-i", f"{tmp}/f%03d.png",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "slow",
             "-movflags", "+faststart", "-an", str(path)],
            check=True,
        )


def save_grain(path: Path = ROOT / "assets" / "media" / "grain.png") -> None:
    """A tile of film grain the page lays over the videos (blend mode: overlay). It never
    moves, so it can't pop when a video restarts."""
    if path.exists():
        return
    g = np.random.default_rng(7).normal(0, 1, (256, 256)).astype(np.float32)
    g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1)) / 3
    Image.fromarray(np.clip(128 + g * 14, 0, 255).astype(np.uint8), "L").save(path, optimize=True)


def check_loop(scene: str, seed: int) -> tuple[bool, str]:
    """Render the first frames and the last frames of the loop: the frame after the last
    (t = 1) must equal the first, and the step across the seam must look like any other."""
    f0, f1, fl, fend = render(scene, seed, [0.0, 1 / FRAMES, 1 - 1 / FRAMES, 1.0])
    same = float(np.percentile(np.abs(fend - f0), 99.9))   # ignore a stray edge pixel or two
    seam = float(np.abs(f0 - fl).mean())
    step = float(np.abs(f1 - f0).mean())
    ok = same <= 2 / 255 and seam <= 1.5 * step + 1e-4
    return ok, f"{scene:10} end matches start within {same * 255:.1f}/255; seam step {seam * 255:.2f} vs normal step {step * 255:.2f}"


# ------------------------------------------------------------------ projects and topics
import sys as _sys
_sys.path.insert(0, str(SHADERS))
import studio  # noqa: E402  (tools/film/studio.py: the director, the studio shader, the lens and film)

# Every choice a shot makes. A project that lists them all in its "art" is pinned: it keeps its look
# however the generator grows (new places, lights or heroes change what a seed picks).
SHOT_KEYS = ("hero", "variant", "place", "light", "stock", "side", "figure", "colour", "metal", "zoom", "cam_h", "horizon",
             "data", "data_hi", "s")


def art_for(project: dict, projects: list[dict] = ()):
    """("classic", scene name, seed) for the hand-made scenes in tools/film/*.glsl, or
    ("studio", Shot, seed) for a shot the director composes from the project's topic."""
    art = project.get("art") or {}
    if art.get("scene") in SCENES:
        return "classic", art["scene"], int(art.get("seed", 1))
    seed = int(art.get("seed", studio.seed_of(project["slug"])))
    overrides = {k: art[k] for k in SHOT_KEYS if k in art}
    return "studio", studio.direct(art.get("topic") or studio.topic_of(project), seed, **overrides), seed


def describe(kind, what, seed) -> str:
    return f"classic scene {what}, seed {seed}" if kind == "classic" else f"{what.label()}  ({what.why})"


def check_shot(shot) -> tuple[bool, str]:
    """The loop rule for a studio shot: same test as check_loop."""
    frames = [rgb for rgb, _ in studio.render(shot, [0.0, 1 / FRAMES, 1 - 1 / FRAMES, 1.0])]
    f0, f1, fl, fend = frames
    same = float(np.percentile(np.abs(fend - f0), 99.9))   # ignore a stray edge pixel or two
    seam = float(np.abs(f0 - fl).mean())
    step = float(np.abs(f1 - f0).mean())
    ok = same <= 2 / 255 and seam <= 1.5 * step + 1e-4
    return ok, f"{shot.hero:10} end matches start within {same * 255:.1f}/255; seam step {seam * 255:.2f} vs normal step {step * 255:.2f}"


def write(project: dict, projects: list[dict] = ()) -> list[Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    kind, what, seed = art_for(project, projects)
    print(f"{project['slug']}: {describe(kind, what, seed)}")
    gif, mp4, png = (OUT_DIR / f"{project['slug']}.{ext}" for ext in ("gif", "mp4", "png"))
    times = [i / FRAMES for i in range(FRAMES)]
    if kind == "classic":
        ok, report = check_loop(what, seed)
        shot = render(what, seed, times)
        gif_frames = finish(shot[::GIF_STEP], seed)
        # The video and still carry no grain of their own: the page lays a fixed grain over them
        # (assets/media/grain.png). Baked-in grain makes a video visibly pop each time it restarts,
        # because the first frame is re-encoded crisply while later frames smooth the grain out.
        video = [(np.round(f * 255)).astype(np.uint8) for f in finish(shot, seed, grainy=False)]
    else:
        ok, report = check_shot(what)
        studio.record(what, f"assets/media/art/{project['slug']}")
        gif_frames, video = [], []
        for i, frame in enumerate(studio.render_each(what, times)):
            if i % GIF_STEP == 0:
                gif_frames.append(studio.finish(what, [frame], grain=True)[0].astype(np.float32))
            video.append((np.round(studio.finish(what, [frame], grain=False)[0] * 255)).astype(np.uint8))
    print(("  loops cleanly: " if ok else "  WARNING, this loop jumps: ") + report)
    save_gif(steady(gif_frames), gif)
    save_mp4(video, mp4)
    save_grain()
    Image.fromarray(video[FRAMES * 2 // 3], "RGB").save(png, optimize=True)
    return [gif, mp4]


def slugify(text: str) -> str:
    return "-".join(re.findall(r"[a-z0-9]+", text.lower()))[:60] or "topic"


def sheet(images: list[np.ndarray], labels: list[str], path: Path) -> None:
    """Stills side by side, two to a row, each with its label underneath."""
    from PIL import ImageDraw
    h, w = images[0].shape[:2]
    cols = 2 if len(images) > 1 else 1
    rows = (len(images) + cols - 1) // cols
    out = Image.new("RGB", (cols * w, rows * (h + 26)), (12, 12, 12))
    d = ImageDraw.Draw(out)
    for i, (im, label) in enumerate(zip(images, labels)):
        x, y = (i % cols) * w, (i // cols) * (h + 26)
        out.paste(Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)), (x, y))
        d.text((x + 10, y + h + 7), label, fill=(200, 200, 200))
    out.save(path)


def preview(scene: str, seed: int, path: Path) -> None:
    """Four stills of a classic scene across the loop, side by side, for tuning it."""
    frames = finish(render(scene, seed, [0.0, 0.25, 0.5, 0.75]), seed)
    sheet(frames, [f"{scene} t={t}" for t in (0, 0.25, 0.5, 0.75)], path)
    print(f"Wrote {path}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="remake GIFs that already exist")
    ap.add_argument("--only", help="one project slug")
    ap.add_argument("--list", action="store_true", help="show what each project's art is, and why")
    ap.add_argument("--topic", help="make art for any topic, e.g. \"The customer side of RAG\"")
    ap.add_argument("--variants", type=int, metavar="N", help="with --topic or --only: N candidate stills on one sheet")
    ap.add_argument("--seed", type=int, help="the seed (choices of place, light, stock and framing)")
    ap.add_argument("--size", default="1600x900", help="with --topic: the still's size (default 1600x900, a post image)")
    ap.add_argument("--out", help="with --topic: where to write the still or sheet")
    ap.add_argument("--scene", choices=SCENES, help="with --preview: a classic scene to preview")
    ap.add_argument("--preview", action="store_true", help="write four stills of --scene to /tmp/<scene>.png")
    ap.add_argument("--check", action="store_true", help="test that every scene and project loops seamlessly")
    ap.add_argument("--notes", action="store_true", help="a post image (1600x900) for every Field note in content/notes")
    ap.add_argument("--vocab", action="store_true", help="list everything the studio can draw (metaphors, places, lights, stocks)")
    args = ap.parse_args()

    everything = json.loads((ROOT / "data" / "projects.json").read_text())
    if args.vocab:
        print("Metaphors (topic words -> hero):")
        for words, hero, variant, why in studio.METAPHORS:
            print(f"  {hero + ('/' + variant if variant else ''):16} {', '.join(words[:6])}  -- {why}")
        print("Heroes: ", ", ".join(studio.HEROES))
        print("Places: ", ", ".join(studio.PLACES))
        print("Lights: ", ", ".join(studio.LIGHTS))
        print("Stocks: ", ", ".join(studio.STOCKS))
        print("Classic scenes:", ", ".join(SCENES))
        print(f"History: {len(studio.load_history())} images recorded in tools/film/history.json")
        return
    if args.check:
        results = [check_loop(sc, 1) for sc in ([args.scene] if args.scene else SCENES)]
        for p in everything:
            kind, what, seed = art_for(p, everything)
            if kind == "studio":
                results.append(check_shot(what))
        for ok, report in results:
            print(("ok    " if ok else "JUMPS ") + report)
        raise SystemExit(0 if all(ok for ok, _ in results) else 1)
    if args.preview:
        preview(args.scene or "meadow", args.seed or 1, Path(tempfile.gettempdir()) / f"{args.scene or 'meadow'}.png")
        return

    if args.notes:
        out_dir = ROOT / "assets" / "media" / "posts"
        out_dir.mkdir(parents=True, exist_ok=True)
        w, h = (int(v) for v in args.size.lower().split("x"))
        for md in sorted((ROOT / "content" / "notes").glob("*.md")):
            meta = dict(re.findall(r"^(\w+):\s*(.*)$", md.read_text().split("---")[1], re.M))
            if meta.get("kind") == "project":
                continue                                   # project write-ups use the project's own art
            out = out_dir / f"{md.stem}.png"
            if out.exists() and not args.force:
                continue
            topic = meta.get("title", "") + " || " + " ".join([meta.get("tags", ""), meta.get("summary", "")])
            over = {"hero": "ring"} if studio.direct(topic, 1).hero == "trails" else {}   # trails is a classic scene
            seed = args.seed or int(meta.get("art_seed", 0) or 0) or studio.fresh_seeds(topic, 1, **over)[0]
            shot = studio.direct(topic, seed, **over)
            Image.fromarray((studio.still(shot, size=(w, h)) * 255).astype(np.uint8)).save(out, optimize=True)
            studio.record(shot, str(out.relative_to(ROOT)))
            print(f"{out.relative_to(ROOT)}  {shot.label()}  ({shot.why})")
        return

    if args.topic or (args.only and args.variants):
        if args.topic:
            topic, name, base = args.topic, slugify(args.topic), {}
        else:
            p = next((p for p in everything if p["slug"] == args.only), None)
            if not p:
                raise SystemExit(f"No project with slug {args.only!r} in data/projects.json")
            art = p.get("art") or {}
            topic, name, base = art.get("topic") or studio.topic_of(p), p["slug"], {k: art[k] for k in SHOT_KEYS if k in art}
        w, h = (int(v) for v in args.size.lower().split("x"))
        if args.variants:
            seeds = studio.fresh_seeds(topic, args.variants, **base)      # the least-used looks first
            shots = [studio.direct(topic, sd, **base) for sd in seeds]
            ims = [studio.still(s, size=(640, 400)) for s in shots]
            out = Path(args.out or f"art-variants-{name}.png")
            sheet(ims, [f"seed {s.seed}: {s.label().split(' · seed')[0]}" for s in shots], out)
            print(f"{shots[0].why}\nWrote {out}. Pick one with \"art\": {{\"seed\": N}} (projects) or --seed N (topics).")
        else:
            shot = studio.direct(topic, args.seed or studio.fresh_seeds(topic, 1, **base)[0], **base)
            out = Path(args.out or f"{name}.png")
            Image.fromarray((studio.still(shot, size=(w, h)) * 255).astype(np.uint8)).save(out)
            studio.record(shot, str(out))
            print(f"{shot.label()}\n{shot.why}\nWrote {out}")
        return

    projects = [p for p in everything if not args.only or p["slug"] == args.only]
    if args.only and not projects:
        raise SystemExit(f"No project with slug {args.only!r} in data/projects.json")
    if args.list:
        for p in projects:
            print(f"{p['slug']:32} {describe(*art_for(p, everything))}")
        return
    for p in projects:
        if (OUT_DIR / f"{p['slug']}.gif").exists() and not (args.force or args.only):
            continue
        for path in write(p, everything):
            print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
