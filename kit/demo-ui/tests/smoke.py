"""Smoke test for demo-ui: every example config, every fallback path, phone width.

    pip install playwright && python3 -m playwright install chromium   # once
    python3 kit/demo-ui/tests/smoke.py                                  # from the repo root

It serves this folder, runs a tiny fake backend on another port, and blocks every
other host, so it also proves the "replay works with the network blocked" rule.
Screenshots go to /tmp/demo-ui-smoke/.
"""
from __future__ import annotations

import http.server
import json
import shutil
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
TMP = HERE / ".tmp"
SHOTS = Path("/tmp/demo-ui-smoke")
STATIC, API = 8781, 8782
failures: list[str] = []


def check(ok: bool, what: str) -> None:
    print(("  ok    " if ok else "  FAIL  ") + what)
    if not ok:
        failures.append(what)


class Backend(http.server.BaseHTTPRequestHandler):
    """Fake live backend: /health wakes up after `wake` calls; /api/ask answers, rate limits or hangs."""
    wake = 0

    def log_message(self, *a):
        pass

    def send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept")
        self.end_headers()
        try:
            self.wfile.write(data)
        except BrokenPipeError:   # the page gave up waiting, which is the point of the slow test
            pass

    def do_OPTIONS(self):
        self.send(204, {})

    def do_GET(self):
        if self.path.startswith("/health"):
            if Backend.wake > 0:
                Backend.wake -= 1
                return self.send(503, {"status": "starting"})
            return self.send(200, {"status": "ok"})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        q = body.get("question", "")
        if "limit" in q:
            return self.send(429, {"error": "rate limited"})
        if "slow" in q:
            time.sleep(4)
        self.send(200, {"verdict": "Answered", "answer": f"Live answer to: **{q}**",
                        "sources": [{"title": "Fee Schedule", "section": "§4.2", "snippet": "Test passage."}],
                        "metrics": [{"label": "retrieval score", "value": 0.9}]})


class Static(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(KIT), **kw)

    def log_message(self, *a):
        pass


def serve(handler, port):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def fixtures():
    """Configs that point at the fake backend, written where ?config= may load them."""
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir()
    base = json.loads((KIT / "examples/policy-assistant/demo.config.json").read_text())
    shutil.copytree(KIT / "examples/policy-assistant/recordings", TMP / "recordings")
    live = base["modes"]["live"]
    live.update(endpoint=f"http://127.0.0.1:{API}/api/ask", timeoutMs=2500, cooldownMs=0,
                health={"type": "json", "url": f"http://127.0.0.1:{API}/health", "path": "status", "expect": "ok"})
    (TMP / "api.json").write_text(json.dumps(base))
    secret = json.loads(json.dumps(base))
    secret["modes"]["live"]["apiKey"] = "sk-" + "ant-" + "x" * 24   # built here so no key-like literal is committed
    (TMP / "secret.json").write_text(json.dumps(secret))


def page_for(browser, path, width=1280):
    ctx = browser.new_context(viewport={"width": width, "height": 900})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    allowed = (f"http://localhost:{STATIC}", f"http://127.0.0.1:{API}")
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(allowed) else r.abort())
    page.goto(f"http://localhost:{STATIC}/{path}")
    return ctx, page, errors


def main():
    fixtures()
    SHOTS.mkdir(exist_ok=True)
    serve(Static, STATIC)
    serve(Backend, API)
    examples = sorted(p.parent.name for p in (KIT / "examples").glob("*/demo.config.json"))

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        print("Every example, outside network blocked, desktop and phone:")
        for name in examples:
            for width in (1280, 390):
                ctx, page, errors = page_for(browser, f"preview.html?config=examples/{name}/demo.config.json", width)
                page.wait_for_selector(".du-status", timeout=10000)
                page.wait_for_timeout(7000)
                status = page.locator(".du-status").text_content()
                overflow = page.evaluate("Math.max(document.documentElement.scrollWidth - innerWidth, "
                                         "...[...document.querySelectorAll('.project, .project__try, .du-stage__body')].map(e => e.scrollWidth - e.clientWidth))")
                page.screenshot(path=str(SHOTS / f"{name}-{width}.png"), full_page=True)
                check(not errors, f"{name} @{width}: no script errors {errors[:1]}")
                check(bool(status) and status != "Starting", f"{name} @{width}: settled on a labelled state ({status})")
                check(overflow <= 1, f"{name} @{width}: nothing wider than its box ({overflow}px)")
                ctx.close()

        print("API stage against the fake backend:")
        ctx, page, errors = page_for(browser, "preview.html?config=tests/.tmp/api.json")
        page.wait_for_selector(".du-status--live", timeout=8000)
        page.locator(".du-ex").first.click()
        page.wait_for_selector(".du-badge", timeout=8000)
        check("Live answer" in page.locator(".du-result").text_content(), "an example runs live and renders the answer")
        check(page.locator(".du-cites li").count() == 1, "citations render")
        page.fill("textarea", "please hit the limit")
        page.click("button[type=submit]")
        page.wait_for_selector(".du-status--rec", timeout=8000)
        check("rate limit" in page.locator(".du-stage__note").text_content(), "429 falls back to a recording with a note")
        page.click("text=Try live again")
        page.wait_for_selector(".du-status--live", timeout=8000)
        page.fill("textarea", "a slow question")
        page.click("button[type=submit]")
        page.wait_for_selector(".du-status--rec", timeout=8000)
        check("didn't answer within" in page.locator(".du-stage__note").text_content(), "a timeout falls back to a recording")
        check(not errors, f"no script errors {errors[:1]}")
        ctx.close()

        print("Waking up:")
        Backend.wake = 2
        ctx, page, errors = page_for(browser, "preview.html?config=tests/.tmp/api.json")
        page.wait_for_selector(".du-status--wait", timeout=8000)
        check(page.locator(".du-wake").is_visible(), "a waking state shows instead of a blank stage")
        page.wait_for_selector(".du-status--live", timeout=15000)
        check(not page.locator(".du-wake").is_visible(), "the stage goes live once the backend is up")
        ctx.close()

        print("Secret guard:")
        ctx, page, errors = page_for(browser, "preview.html?config=tests/.tmp/secret.json")
        page.wait_for_selector(".du-guard", timeout=8000)
        check(page.locator(".du-modes button[data-mode=live]").count() == 0, "a key in the config turns live mode off")
        ctx.close()

        print("Config from outside the site is refused:")
        ctx, page, errors = page_for(browser, "preview.html?config=https://example.com/x.json")
        page.wait_for_timeout(1500)
        check("only accepts a path inside this site" in page.content(), "?config= with a URL is refused")
        ctx.close()
        browser.close()

    shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{'All checks passed' if not failures else f'{len(failures)} failed'}. Screenshots: {SHOTS}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
