#!/usr/bin/env python3
"""Set up demo-ui in a project repo: copy the package, the page and a starter config.

    python3 kit/demo-ui/tools/new_demo.py ../my-repo/docs --name "My Project" --stage embed
    python3 kit/demo-ui/tools/new_demo.py ../my-repo/docs --update      # refresh the package only

--stage picks the starter: embed (someone else's live app in a frame), api (a form sent to
your backend), replay (recordings only) or sim (your own in-browser module).
It never overwrites an existing demo.config.json, index.html or recording. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
PACKAGE = ["demo-ui.css", "demo-ui.js", "demo.config.schema.json", "VERSION", "THIRD_PARTY_NOTICES.md", "lib", "fonts", "vendor", "tools"]


def starter(name: str, stage: str) -> dict:
    cfg = json.loads((KIT / "template/demo.config.json").read_text())
    cfg["project"]["name"] = name
    modes = cfg["modes"]
    if stage == "api":
        modes["live"] = {"stage": "api", "endpoint": "REPLACE_WITH_https://your-backend/api/ask", "title": "Ask the live demo",
                         "health": {"type": "json", "url": "REPLACE_WITH_https://your-backend/health", "path": "status", "expect": "ok"},
                         "inputs": [{"name": "question", "type": "textarea", "label": "Your question", "maxLength": 300}],
                         "output": [{"type": "answer", "from": "answer"}, {"type": "citations", "from": "sources", "label": "Sources"},
                                    {"type": "json", "from": "", "label": "Raw response"}]}
    elif stage == "replay":
        modes.pop("live")
        modes["default"] = "replay"
        cfg["intro"]["eyebrow"] = "Replay demo"
    elif stage == "sim":
        modes.pop("live")
        modes["default"] = "sim"
        modes["sim"] = {"module": "sim.js", "title": "Simulation", "label": "Simulation · runs in your browser"}
    return cfg


SIM_STARTER = """// Your in-browser demo. demo-ui calls mount(element, ctx) and shows it in the stage.
// ctx: config, h (element helper), render(outputSpec, data), note(text, 'warn'?), ended(), fallback(reason)
export function mount(el, ctx) {
  const out = ctx.h('div', { class: 'du-result', style: 'border-top:0' }, 'Pick an example on the left.');
  el.append(out);
  return {
    onExample(ex) { out.replaceChildren(ctx.h('p', {}, `You picked: ${ex.label}`)); ctx.ended(ex); },
    destroy() {},
  };
}
"""


def copy_package(dest: Path) -> None:
    target = dest / "demo-ui"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for item in PACKAGE:
        src = KIT / item
        if src.is_dir():
            shutil.copytree(src, target / item, ignore=shutil.ignore_patterns("__pycache__", "new_demo.py"))
        else:
            shutil.copy2(src, target / item)
    print(f"copied demo-ui {(KIT / 'VERSION').read_text().split()[-1]} to {target}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dest", type=Path, help="folder that will serve the demo, e.g. ../repo/docs")
    ap.add_argument("--name", default="Project name")
    ap.add_argument("--stage", choices=["embed", "api", "replay", "sim"], default="embed")
    ap.add_argument("--update", action="store_true", help="only replace the package folder (demo-ui/)")
    args = ap.parse_args()
    dest = args.dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    copy_package(dest)
    if args.update:
        return

    def put(rel: str, text: str) -> None:
        path = dest / rel
        if path.exists():
            print(f"kept your {rel}")
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(f"wrote {rel}")

    put("index.html", (KIT / "template/index.html").read_text())
    put("demo.config.json", json.dumps(starter(args.name, args.stage), indent=2, ensure_ascii=False) + "\n")
    put("recordings/first.json", (KIT / "template/recordings/first.json").read_text())
    if args.stage == "sim":
        put("sim.js", SIM_STARTER)
    print("\nNext: edit demo.config.json, then check it with\n"
          f"  python3 {dest.name}/demo-ui/tools/check_config.py {dest.name}/demo.config.json\n"
          f"and preview with  python3 -m http.server 8080 --directory {dest}  (open http://localhost:8080)")


if __name__ == "__main__":
    main()
