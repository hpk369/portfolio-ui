"""Renders a storyboard page in tools/gif/ to assets/media/<name>.gif.

Each storyboard exposes window.setT(seconds) and window.DURATION; this script steps
through time at a fixed frame rate, screenshots each frame with Playwright, and
encodes a looping GIF with ffmpeg (palette built from the frames).

  pip install playwright && python3 -m playwright install chromium   # once
  python3 tools/make_gif.py kpi-variance-explainer
"""
import asyncio
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
FPS = 12


async def render(name: str, frames_dir: Path) -> int:
    page_path = ROOT / "tools" / "gif" / f"{name}.html"
    async with async_playwright() as p:
        browser = await p.chromium.launch(**({"executable_path": sys.argv[2]} if len(sys.argv) > 2 else {}))
        page = await browser.new_page(viewport={"width": 960, "height": 600}, device_scale_factor=1)
        await page.goto(page_path.as_uri())
        await page.wait_for_timeout(800)
        duration = await page.evaluate("window.DURATION")
        count = int(duration * FPS)
        for i in range(count):
            await page.evaluate(f"window.setT({i / FPS})")
            await page.screenshot(path=str(frames_dir / f"f{i:04d}.png"))
        await browser.close()
    return count


def main() -> None:
    name = sys.argv[1]
    out = ROOT / "assets" / "media" / f"{name}.gif"
    with tempfile.TemporaryDirectory() as tmp:
        frames = Path(tmp)
        asyncio.run(render(name, frames))
        palette = frames / "palette.png"
        pattern = str(frames / "f%04d.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", pattern,
                        "-vf", "palettegen=max_colors=64:stats_mode=full", str(palette)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", pattern, "-i", str(palette),
                        "-lavfi", "paletteuse=dither=none", "-loop", "0", str(out)], check=True)
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
