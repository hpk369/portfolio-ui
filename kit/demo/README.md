# kit/demo · the shared demo frame (kit-demo v1.0.0)

> New demos: use [`kit/demo-ui`](../demo-ui/README.md), which builds the whole page from one
> `demo.config.json` (live, recorded and simulation modes with automatic fallback). This
> hand-written frame stays for demos that already use it.

Every project demo page uses this so it reads as part of the portfolio: the same
tokens, bar, honesty notice, panels, example prompts, stage and footer as the
"Mono" site. Gradio apps (Hugging Face Spaces) use `kit/gradio/hk_theme.py`.

## Use it in a demo repo

Demos live on other domains, so each one carries its own pinned copy:

```bash
cp -r ../portfolio-ui/kit/demo docs/hk-kit        # or frontend/hk-kit
echo "kit-demo v1.0.0 (copied from hpk369/portfolio-ui kit/demo)" > docs/hk-kit/VERSION
```

Then in the page: `<link rel="stylesheet" href="hk-kit/hk-demo.css">`,
`<body class="hk-demo">`, and `<script src="hk-kit/hk-demo.js" defer></script>`.
Add `data-theme="dark"` to the body for a dashboard that is built dark-only.

## The shell

```html
<header class="hk-bar">
  <a class="hk-bar__mark" href="https://portfolio.inkandinfra.com/">hk<span>.</span></a>
  <div class="hk-bar__title"><h1>Project name</h1><p>Stack · in · one · line</p></div>
  <nav class="hk-bar__nav">
    <a href="…#readme">How it works</a>
    <a href="…">Source</a>
    <a class="hk-bar__home" href="https://portfolio.inkandinfra.com/">All projects ↗</a>
  </nav>
</header>
<p class="hk-notice"><b>Fictional company.</b> All data is synthetic.</p>

<main class="hk-main">
  <section class="hk-side">
    <div class="hk-panel">
      <h2 class="hk-h2">Try a prompt</h2>
      <div class="hk-prompt">
        <b>Label</b>
        <code>The prompt to copy</code>
        <div class="hk-prompt__row"><span class="hk-tag">Expected result</span><button class="hk-btn hk-copy" type="button">Copy</button></div>
      </div>
    </div>
    <div class="hk-panel"><h2 class="hk-h2">How it works</h2><ol class="hk-steps">…</ol></div>
  </section>
  <section class="hk-stage">
    <div class="hk-stage__bar"><strong>Chat with the agent</strong><span class="hk-live">Live · no sign-in</span></div>
    <iframe class="hk-stage__frame" data-src="https://…"></iframe>
    <div class="hk-empty" hidden>The demo isn't connected yet.</div>
  </section>
</main>

<footer class="hk-foot">…</footer>
```

`hk-demo.js` wires every `.hk-copy` button and loads `iframe[data-src]` unless the
value starts with `REPLACE`, in which case the sibling `.hk-empty` shows.

## Rules

- Everything is prefixed `hk-` and scoped to `body.hk-demo`, so a page's own CSS can sit beside it.
- The notice is always there: say what is fictional, simulated or recorded.
- Bump the version here and in each copy's `VERSION` file when the frame changes.

## Gradio

Copy `kit/gradio/hk_theme.py` next to `app.py`, then (Gradio 6):

```python
from hk_theme import HK_CSS, HK_THEME
demo.launch(theme=HK_THEME, css=HK_CSS + YOUR_CSS)
```

Leave the Space's URL without `?__theme=` so it follows the visitor's system
setting, like the page around it.
