# demo-ui · one configurable page for every project demo

demo-ui is the page around a demo, built from the black-and-white portfolio's own elements:

- the glass bar and the "← All projects" link
- the glass project card, with the label and status mark, the big title and the pitch
- the "Questions to try" cards, the Proves and Built with facts, and the customer artifact pills
- the Source on GitHub button, the dithered background and the footer

**Layouts.** The default, `focus` (since 1.2), gives the demo most of the screen: a slim header
(back link, status, title, pitch, **How it works** and **Source** buttons), a one-line notice, the
examples in a narrow rail on the left with "What just happened" under them, and the demo filling the
rest of the window. On a phone the examples become a row you swipe and the demo starts right below.
How it works, facts and customer artifacts are left to the project's blog post (`links.blog`) and
GitHub. `"layout": "detailed"` brings back the 1.1 card with every section on the page.

A demo doesn't write any HTML. It writes one `demo.config.json`, and the package builds the
page from it. The portfolio elements mirror `preview-bw/assets/css/site.css` on the
`preview/bw-redesign` branch. Keep the two in step when either changes.

It follows the demo standard in `CLAUDE.md`:

- **Live, Recorded and Simulation modes.** The page picks the best mode that works.
- **Automatic fallback.** If the backend is asleep, slow, erroring or rate limited, the page
  switches to a recorded run. A visible note explains why and offers "Try live again".
- **A "waking up" state with a timer.** Never a blank screen.
- **Honest labels on every mode:**
  - `Live · no sign-in`
  - `Recorded run · 2026-11-20 · claude-haiku-4-5`
  - `Synthetic example · not a real run`
  - `Simulation · runs in your browser`
- **Guardrails:** input caps, a per-visitor cooldown, and a guard that turns live mode off if
  the config contains anything that looks like a key.
- **Looks:** `bw` (the portfolio, the default) and `mono` (the current site: square corners, one
  red accent). Both are dark by default like the portfolio, with a light version if you need it.
- **Lightweight:** plain HTML, CSS and ES modules, with no build step. It runs on GitHub Pages
  and works at phone width.

The examples at [`examples/index.html`](examples/index.html) show the present demos (ETL Triage
Agent, Northlake, KPI Variance Explainer, Banking, CineMatch) and a future one (Bank Policy
Assistant), each driven only by its config. To view them:

1. From the repo root, run `python3 -m http.server 8000`.
2. Open http://localhost:8000/kit/demo-ui/examples/.

## Add it to a demo (3 steps)

```bash
# 1. Copy the package, the page and a starter config into the folder GitHub Pages serves
python3 kit/demo-ui/tools/new_demo.py ../my-repo/docs --name "My Project" --stage embed
#    --stage: embed (an app in an iframe), api (a form sent to your backend), replay, or sim

# 2. Edit docs/demo.config.json, then check it (errors stop you; warnings are advice)
python3 ../my-repo/docs/demo-ui/tools/check_config.py ../my-repo/docs/demo.config.json

# 3. Preview it locally (serves the folder; Ctrl+C stops it)
python3 -m http.server 8080 --directory ../my-repo/docs      # open http://localhost:8080
```

`new_demo.py` never overwrites your `index.html`, `demo.config.json` or recordings. To move a
demo to a newer demo-ui later, run the same command with `--update`. That only replaces the
`demo-ui/` folder.

A demo folder ends up like this:

```
docs/
  index.html            the page (identical for every demo)
  demo.config.json      everything specific to this demo
  recordings/*.json     recorded runs for replay and fallback
  sim.js                only if the demo has its own in-browser code
  demo-ui/              this package, pinned (see demo-ui/VERSION)
```

## The config

Your editor autocompletes and validates the file through `demo.config.schema.json`, which the
starter config points to with `$schema`.

**`project`**

| Field | What it's for |
| --- | --- |
| `name` | The big title. |
| `pitch` | One plain-English sentence under it. The recruiter reads this first. |
| `proves` | The customer-facing skill this demo proves: the portfolio's **Proves** fact. |
| `stack` | The **Built with** fact. |
| `facts` | Extra fact rows: `[{label, value}]`. Detailed layout only. |
| `notice` | The honesty line: what is fictional, synthetic, simulated or recorded. `**bold**` works. |
| `links` | `blog` (the How it works post), `readme`, `source`, `video`, `portfolio`. |
| `nav` | Extra links for the bar. |

**`intro`**

| Field | What it's for |
| --- | --- |
| `eyebrow` | The small label above the title. Defaults to "Live demo", "Replay demo" or "Interactive demo", to match the first mode. |
| `text` | One or two sentences under the pitch. |
| `hint` | A line above the examples. |

**`examples`**

These are the 2–3 one-click **Try it** examples. Each one has:

| Field | What it's for |
| --- | --- |
| `id`, `label` | Required. |
| `prompt` | Text that embed demos copy and API demos run. |
| `inputs` | Values for an API form with several fields. |
| `expect` | A tag showing the expected result. |
| `kind: "break"` | Adds a "Try to break it" tag. |
| `recording` | Replay file for this example. |
| `scenario` | Passed to a sim module. |
| `note` | What to do, for embed demos without a prompt. |
| `explain` | Three plain sentences for "What just happened". |

**Everything else**

| Field | What it's for |
| --- | --- |
| `how` | "How it works" steps. `**bold**` the first words. Detailed layout only. |
| `happened` | Default "What just happened" text before an example is picked. |
| `artifacts` | Customer artifacts: Architecture, Quickstart, Troubleshooting and Known limitations. Detailed layout only; `check_config.py` warns if one is missing. |
| `footer` | The footer line. Defaults to the notice. |
| `layout` | `"focus"` (default: the demo gets the room) or `"detailed"` (every section on the page). |
| `look` | `"bw"` (default) or `"mono"`. |
| `appearance` | `"dark"` (default), `"light"` or `"auto"`. |
| `background` | `"dither"` (default) or `"none"`. |
| `site` | The bar, back link and footer. `home`, `owner`, `location`, `nav`, `cta` (the Résumé button; `null` hides it), `back`. The defaults match the portfolio, with links relative to `https://portfolio.inkandinfra.com/`. They assume the redesigned portfolio's pages (`#work`, `notes.html`, `docs/resume.pdf`), so check them before a demo moves over while the old site is still live. |

**`modes`**

| Field | What it's for |
| --- | --- |
| `default` | `live`, `replay` or `sim`: the mode to try first. |
| `live` | A real backend (one of the three stages below). |
| `replay` | `title`, `speed` (0.5, 1 or 2), `autoplay`, `recordings` (extra files), `output`. |
| `sim` | `module`, `title`, `name` (button text), `label` (status text), `options`. |

A live address that starts with `REPLACE` means the demo isn't connected yet. The page skips
live mode until you fill it in, so a new demo can launch on recordings first.

### Live stages

**`embed`** puts someone else's live app in a frame: a Hugging Face Space, Copilot Studio or
Streamlit. The page can't type into another site's frame, so examples copy their prompt to the
clipboard.

```json
"live": {
  "stage": "embed",
  "url": "https://owner-space.hf.space/",
  "health": { "type": "hf-space", "space": "owner/space" },
  "limits": "Limited to 50 requests a day",
  "wakeMs": 90000
}
```

**`api`** builds a form from `inputs` and sends JSON to your endpoint. The `output` blocks draw
the JSON that comes back. The key lives in the backend's environment. The page only knows the
endpoint.

```json
"live": {
  "stage": "api",
  "endpoint": "https://owner-space.hf.space/api/ask",
  "health": { "type": "json", "url": "https://owner-space.hf.space/health", "path": "status", "expect": "ok" },
  "inputs": [{ "name": "question", "type": "textarea", "label": "Your question", "maxLength": 300 }],
  "output": [
    { "type": "badge", "from": "verdict", "tones": { "Answered": "good", "Refused": "bad" } },
    { "type": "answer", "from": "answer" },
    { "type": "citations", "from": "sources", "label": "Sources" },
    { "type": "json", "from": "", "label": "Raw response" }
  ],
  "timeoutMs": 20000,
  "cooldownMs": 4000
}
```

The backend contract:

- **Request:** a POST with the input values plus `example` (the example's id, when one was
  clicked).
- **Response:** JSON.
- **Errors:**
  - Return `429` when a visitor hits the rate limit. The page falls back to the example's
    recording and says why.
  - A `5xx`, a timeout or a network error does the same.
  - A `4xx` with `{"error": "..."}` shows that message, for example an input that was too long
    or refused.
- **CORS:** allow the demo's origin.

The `output` block types:

| Type | Draws |
| --- | --- |
| `answer` | Text with paragraphs, lists, `**bold**`, `*italic*`, `` `code` `` and links |
| `text` | Plain text |
| `badge` | A word, with `tones` mapping values to `good`, `warn` or `bad` |
| `metrics` | Tiles, from `[{label, value, unit}]` or `{label: value}` |
| `citations` | `[{title, section, snippet, href}]` |
| `table` | Rows, with optional `columns: [{key, label}]` |
| `list` | An array of strings |
| `kv` | An object as two columns |
| `json` | Raw JSON, collapsed |

**`custom`** runs your own browser code. Use it for a WebSocket stream or a client-side model.
It also powers `modes.sim`.

```js
// sim.js (or live.js): demo-ui calls mount(element, ctx)
export function mount(el, ctx) {
  // ctx.config, ctx.h(tag, attrs, ...children), ctx.render(outputSpec, data),
  // ctx.note(text, 'warn'), ctx.ended(example), ctx.fallback(reason)   (live only)
  return { onExample(example) { /* run example.scenario */ }, destroy() { /* stop timers */ } };
}
```

`examples/banking/sim.js` is a complete one: a seeded payment stream with three fraud rules and
an **Explain** button on each alert.

### Health checks and waking up

| `health.type` | Up when |
| --- | --- |
| `hf-space` | The Hugging Face Hub says the Space is `RUNNING`. While it is starting, the page shows "Waking up" with a timer and checks every 3 s, up to `wakeMs`. |
| `json` | `GET url` returns 200 and the value at `path` equals `expect`. A 503 counts as waking. |
| `reachable` (or a plain URL) | The host answers at all. |

With no health check, the page checks that the live URL's host answers. Embed demos load the
app straight away, so a sleeping Space starts waking while the page checks on it.

## Recordings

Recordings use the replay format from `CLAUDE.md`. Each one has steps of type `event`,
`tool_call`, `tool_result`, `message`, `metric`, `log` or `alert`, and an `outcome`. Two
optional fields are added:

- `response`: the backend's JSON. The page draws it with the same output blocks as live mode.
- `request`: what was sent.

| `source` | Label | When |
| --- | --- | --- |
| `"recorded"` | `Recorded run · <recorded_at> · <model>` | A real run. `recorded_at` and `model` are required. |
| `"synthetic"` | `Synthetic example · not a real run` | A placeholder written by hand. `check_config.py` warns until it is replaced. |

For API demos, `tools/record.py` makes real recordings. It sends each example to the live
endpoint, saves `recordings/<id>.json` with today's date and the model, scrubs emails, keys and
private hostnames, and points the example at the file:

```bash
python3 docs/demo-ui/tools/record.py docs/demo.config.json --model claude-haiku-4-5
```

For embed demos, write the steps by hand from a real session.

## Rules the package enforces

- **No secrets.** A field named like a key (`apiKey`, `token`, `secret`, `password` or
  `Authorization`), or a value shaped like one (`sk-ant-…` or `ghp_…`), puts a red banner on the
  page and turns live mode off. `check_config.py` fails on it.
- **Recordings are scrubbed.** `check_config.py` fails on emails, keys and private hostnames in
  recordings.
- **Links:** `?config=` only loads paths inside the same site, and only `http(s)`, `mailto` and
  relative links render. Text from configs, recordings and responses is never inserted as HTML.
- **Caps:** text inputs are capped (200 characters by default, 500 for a textarea, or
  `maxLength`), and requests have a cooldown. Real rate limiting and prompt-injection handling
  still belong on the server.

## Preview switches

Add these to the page URL:

| Switch | Effect |
| --- | --- |
| `?mode=replay` | See the fallback a visitor gets when the backend is down. |
| `?look=mono` | Try the other look. |
| `?appearance=light` | Force light or dark. |
| `?debug=1` | Show config warnings on the page. They always show on localhost. |

## Gradio Spaces

To make the app inside the frame match the page, copy `gradio/demo_ui_theme.py` next to
`app.py`:

```python
from demo_ui_theme import make_theme
THEME, CSS = make_theme("bw")                  # or "mono"
demo.launch(theme=THEME, css=CSS)              # Gradio 6 (Gradio 5: gr.Blocks(theme=..., css=...))
```

## Tests

```bash
pip install playwright && python3 -m playwright install chromium   # once
python3 kit/demo-ui/tests/smoke.py
```

The smoke test opens every example at desktop and phone width with all outside hosts blocked.
It checks for script errors and sideways scroll, and checks that each page settles on a
labelled state. Then it runs the API stage against a small fake backend and checks:

- an answer renders, with citations
- a 429 falls back with a note
- a timeout falls back
- the waking state shows, then clears
- the secret guard turns live mode off
- a `?config=` from another site is refused

## Present demos

Each present demo has a starting config in `examples/`, with the pitch, prompts, links and live
address taken from its current page. Moving one over means running `new_demo.py --update` into its `docs/` folder, then copying its example
config and recordings across. Its own `kit-demo v1` frame (`kit/demo`) keeps working until
then. Nothing in the project repos has been changed.

## Third-party code

`vendor/dither.js` is the portfolio's port of the React Bits Dither background (MIT + Commons
Clause). It may be used as part of Harsh's portfolio and demo sites, but not redistributed as a
component. See `THIRD_PARTY_NOTICES.md`; the footer links to it whenever the background is on.

## Versioning

`VERSION` holds the version. Bump it when the page or the config changes. Each demo keeps its
own pinned copy in `demo-ui/`.
