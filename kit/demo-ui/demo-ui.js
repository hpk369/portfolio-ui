// demo-ui v1.0.0 · builds a whole demo page from demo.config.json.
//
//   <body data-config="demo.config.json"> <div id="demo"></div>
//   <script type="module" src="demo-ui/demo-ui.js"></script>
//
// URL switches for previews and tests: ?mode=live|replay|sim  ?look=bw|mono
// ?appearance=dark|light  ?config=<path inside this site>  ?debug=1 (show config warnings)
import { h, append, inline, link, isExternal, seconds } from './lib/dom.js';
import { loadConfig, normalize, findSecrets, resolve } from './lib/config.js';
import { probe } from './lib/probe.js';
import { Player, recordingLabel } from './lib/replay.js';
import { embed, api, custom } from './lib/stages.js';

export const VERSION = '1.0.0';
const MODE_NAME = { live: 'Live', replay: 'Recorded', sim: 'Simulation' };
const ACTION = { embed: 'Copy prompt', api: 'Run', custom: 'Run', replay: 'Play recording', sim: 'Run' };

class DemoPage {
  constructor(root, config, warnings, secrets) {
    this.root = root;
    this.c = config;
    this.warnings = warnings;
    this.secrets = secrets;
    this.mode = null;
    this.stage = null;
    this.example = null;
    this.token = 0;
  }

  // ---------- page ----------
  build() {
    const { project: p, intro, examples, how, artifacts } = this.c;
    document.title = `${p.name} · live demo`;
    const links = p.links || {};
    const portfolio = links.portfolio || 'https://portfolio.inkandinfra.com/';
    const nav = [
      links.readme && link('How it works', links.readme),
      links.source && link('Source', links.source),
      links.video && link('Video', links.video),
      ...(p.nav || []).map((n) => link(n.label, n.href)),
      link('All projects ↗', portfolio, 'du-bar__home'),
    ];

    this.statusEl = h('span', { class: 'du-status' });
    this.metaEl = h('span', { class: 'du-stage__meta' });
    this.modesEl = h('div', { class: 'du-modes', role: 'group', 'aria-label': 'Demo mode' });
    this.openEl = h('span');
    this.noteEl = h('div', { class: 'du-stage__note', 'aria-live': 'polite' });
    this.bodyEl = h('div', { class: 'du-stage__body' });
    this.wakeEl = h('div', { class: 'du-wake', hidden: true });
    this.titleEl = h('strong');
    this.exampleEls = new Map();
    this.happenedEl = h('ol');

    const exampleList = h('div', { class: 'du-examples' }, examples.map((ex) => {
      const btn = h('button', { class: 'du-ex', type: 'button', 'aria-pressed': 'false', onclick: () => this.pick(ex) },
        h('span', { class: 'du-ex__label' }, ex.label),
        ex.prompt ? h('span', { class: 'du-ex__prompt' }, ex.prompt) : null,
        h('span', { class: 'du-ex__row' },
          ex.expect ? h('span', { class: 'du-tag' }, ex.expect) : null,
          ex.kind === 'break' ? h('span', { class: 'du-tag du-tag--break' }, 'Try to break it') : null,
          h('span', { class: 'du-ex__action' })));
      this.exampleEls.set(ex.id, btn);
      return btn;
    }));

    this.root.replaceChildren();
    append(this.root, [
      this.secrets.length ? h('div', { class: 'du-guard', role: 'alert' }, 'This config contains what looks like a key or token, so live mode is off. Keys belong in the backend’s environment, never in the page.') : null,
      h('header', { class: 'du-bar' }, h('div', { class: 'du-wrap' }, h('div', { class: 'du-bar__inner' },
        h('a', { class: 'du-bar__mark', href: portfolio, 'aria-label': 'Portfolio home' }, 'hk', h('span', {}, '.')),
        h('div', { class: 'du-bar__title' }, h('h1', {}, p.name), p.stack.length ? h('p', {}, p.stack.join(' · ')) : null),
        h('nav', { class: 'du-bar__nav', 'aria-label': 'Project links' }, nav)))),
      h('main', { class: 'du-wrap', id: 'main' },
        this.warnings.length ? h('div', { class: 'du-msg du-msg--warn', style: 'margin-top:14px', role: 'status' },
          h('div', {}, h('b', {}, 'Config check: '), this.warnings.join(' '))) : null,
        h('p', { class: 'du-notice' }, inline(p.notice || '')),
        h('section', { class: 'du-intro' },
          h('div', { class: 'du-label' }, intro.eyebrow || { live: 'Live demo', replay: 'Replay demo', sim: 'Interactive demo' }[this.c.modes.first] || 'Demo'),
          h('h2', {}, p.pitch),
          intro.text ? h('p', {}, inline(intro.text)) : null),
        h('div', { class: 'du-main' },
          h('aside', { class: 'du-side' },
            h('div', { class: 'du-panel du-panel--examples' },
              h('h3', { class: 'du-label' }, this.c.labels.examples || 'Try an example'),
              intro.hint ? h('p', {}, inline(intro.hint)) : null,
              exampleList),
            how.length ? h('div', { class: 'du-panel du-panel--how' },
              h('h3', { class: 'du-label' }, 'How it works'),
              h('ol', { class: 'du-steps' }, how.map((s) => h('li', {}, inline(s))))) : null),
          h('section', { class: 'du-stage', id: 'stage', 'aria-label': 'Demo' },
            h('div', { class: 'du-stage__bar' }, this.titleEl, this.statusEl, this.metaEl,
              h('div', { class: 'du-stage__tools' }, this.openEl, this.modesEl)),
            this.noteEl,
            this.bodyEl)),
        h('div', { class: 'du-after' },
          h('section', { class: 'du-panel du-happened' }, h('h3', { class: 'du-label' }, 'What just happened'), this.happenedEl),
          artifacts.length ? h('section', { class: 'du-panel' }, h('h3', { class: 'du-label' }, 'For engineers'),
            h('div', { class: 'du-artifacts' }, artifacts.map((a) => {
              const ext = isExternal(a.href);
              return h('a', { href: a.href, target: ext ? '_blank' : null, rel: ext ? 'noopener' : null }, a.label, a.note ? h('span', {}, a.note) : null);
            }))) : null),
        h('footer', { class: 'du-foot' },
          h('span', {}, 'Built by ', link('Harsh Keshruwala', portfolio), links.source ? [' · ', link('source on GitHub', links.source)] : null),
          h('span', {}, inline(this.c.footer))))]);
    this.bodyEl.append(this.wakeEl);
    this.setHappened(null);

    for (const m of this.c.modes.available) {
      const name = this.c.modes[m]?.name || MODE_NAME[m];
      this.modesEl.append(h('button', { type: 'button', 'data-mode': m, 'aria-pressed': 'false', onclick: () => this.start(m, { user: true }) }, name));
    }
    if (this.c.modes.available.length < 2) this.modesEl.hidden = true;
  }

  setHappened(ex) {
    const lines = (ex && ex.explain && ex.explain.length ? ex.explain : this.c.happened);
    this.happenedEl.replaceChildren(...(lines.length ? lines : ['Pick an example on the left to see the demo work.']).map((s) => h('li', {}, inline(s))));
  }

  note(text, tone, action) {
    if (!text) { this.noteEl.replaceChildren(); return; }
    const msg = h('div', { class: `du-msg${tone === 'warn' ? ' du-msg--warn' : ''}` }, h('span', {}, inline(text)));
    if (action) msg.append(h('button', { class: 'du-btn du-btn--small', type: 'button', onclick: action.fn }, action.label));
    this.noteEl.replaceChildren(msg);
  }

  status(kind, text) {
    this.statusEl.className = `du-status du-status--${kind}`;
    this.statusEl.textContent = text;
  }

  ctx(mode) {
    return {
      config: this.c,
      mode,
      resolve: (path) => resolve(this.c, path),
      note: (t, tone, action) => this.note(t, tone, action),
      clearNote: () => this.note(''),
      ended: (ex) => this.setHappened(ex || this.example),
      fallback: (reason, ex) => this.fallback(reason, ex),
      setStatus: (kind, text) => this.status(kind, text),
      example: () => this.example,
    };
  }

  // ---------- modes ----------
  async start(mode, opts = {}) {
    const token = ++this.token;
    this.stage?.destroy?.();
    this.stage = null;
    this.player = null;
    this.pending = null;
    this.mode = mode;
    for (const b of this.modesEl.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.dataset.mode === mode));
    for (const [id, btn] of this.exampleEls) {
      const ex = this.c.examples.find((e) => e.id === id);
      let action = mode === 'live' ? ACTION[this.c.modes.live.stage] : ACTION[mode];
      if (mode === 'live' && this.c.modes.live.stage === 'embed' && !ex.prompt) action = 'Show me how';
      const usable = mode !== 'replay' || ex.recording;
      btn.querySelector('.du-ex__action').textContent = usable ? action : 'Live only';
      btn.disabled = !usable;
    }
    for (const node of [...this.bodyEl.children]) if (node !== this.wakeEl) node.remove();
    this.wakeEl.hidden = true;
    this.openEl.replaceChildren();
    this.metaEl.textContent = '';
    if (!opts.keepNote) this.note('');

    try {
      if (mode === 'live') await this.startLive(token);
      else if (mode === 'replay') await this.startReplay(token, opts.example || this.example);
      else if (mode === 'sim') await this.startSim(token);
    } catch (err) {
      if (token !== this.token) return;
      console.error(err);
      if (mode === 'live') this.fallback("The live demo couldn't start", opts.example);
      else this.note(`${err.message}`, 'warn');
    }
    if (opts.example && mode !== 'replay' && token === this.token) this.stage?.onExample(opts.example);
  }

  async startLive(token) {
    const live = this.c.modes.live;
    this.titleEl.textContent = live.title || (live.stage === 'embed' ? 'Live demo' : 'Ask the live demo');
    this.status('live', live.badge || 'Live · no sign-in');
    if (live.limits) this.metaEl.textContent = live.limits;
    if (live.stage === 'embed' && live.openInNewTab !== false) this.openEl.append(h('a', { class: 'du-btn du-btn--small', href: live.url, target: '_blank', rel: 'noopener' }, 'Open in a new tab ↗'));

    // Mount first so a sleeping host starts waking while we check on it.
    const ctx = this.ctx('live');
    this.stage = live.stage === 'embed' ? embed(this.bodyEl, ctx) : live.stage === 'api' ? api(this.bodyEl, ctx) : await custom(this.bodyEl, ctx, live.module);
    if (token !== this.token) return;

    const startedAt = Date.now();
    let first = await probe(live);
    if (token !== this.token) return;
    if (first.state === 'up') return;
    if (first.state === 'down') { this.fallback(live.downText || "The live demo isn't answering right now"); return; }

    // Waking: show progress, poll, and give up after wakeMs.
    const time = h('span', { class: 'du-wake__time' }, '0 s');
    const canReplay = this.c.modes.available.includes('replay');
    this.wakeEl.replaceChildren();
    append(this.wakeEl, [h('span', { class: 'du-spinner' }), h('h4', {}, 'Waking up the live demo'),
      h('p', {}, live.wakeText || 'It sleeps when nobody is using it, so the first visit takes a little longer. It is starting now.'), time,
      canReplay ? h('button', { class: 'du-btn du-btn--small', type: 'button', onclick: () => this.start('replay', { user: true }) }, 'Watch a recorded run instead') : null]);
    this.wakeEl.hidden = false;
    this.status('wait', 'Starting');
    while (token === this.token) {
      await new Promise((r) => setTimeout(r, 3000));
      if (token !== this.token) return;
      const elapsed = Date.now() - startedAt;
      time.textContent = seconds(elapsed);
      const next = await probe(live);
      if (token !== this.token) return;
      if (next.state === 'up') {
        this.wakeEl.hidden = true;
        this.status('live', live.badge || 'Live · no sign-in');
        if (this.pending) { const ex = this.pending; this.pending = null; this.note(''); this.stage?.onExample(ex); }
        return;
      }
      if (next.state === 'down' || elapsed > live.wakeMs) { this.fallback(`The live demo didn't wake up within ${seconds(live.wakeMs)}`); return; }
    }
  }

  async startReplay(token, preferred) {
    const ex = (preferred && preferred.recording) ? preferred : this.c.examples.find((e) => e.recording);
    const path = ex ? ex.recording : this.c.modes.replay?.recordings?.[0];
    this.titleEl.textContent = this.c.modes.replay?.title || 'Recorded run';
    this.status('rec', 'Recorded run');
    const host = h('div');
    this.bodyEl.append(host);
    const output = this.c.modes.replay?.output || this.c.modes.live?.output;
    this.player = new Player(host, { output, speed: this.c.modes.replay?.speed, autoplay: this.c.modes.replay?.autoplay !== false, onEnd: () => this.setHappened(ex) });
    this.stage = this.player;
    const rec = await this.player.load(resolve(this.c, path));
    if (token !== this.token) return;
    this.status('rec', recordingLabel(rec));
    if (ex) this.mark(ex);
  }

  async startSim(token) {
    const sim = this.c.modes.sim;
    this.titleEl.textContent = sim.title || 'Simulation';
    this.status('sim', sim.label || 'Simulation · runs in your browser');
    this.stage = await custom(this.bodyEl, this.ctx('sim'), sim.module);
    if (token !== this.token) this.stage.destroy();
  }

  fallback(reason, ex) {
    const avail = this.c.modes.available;
    const retry = avail.includes('live') ? { label: 'Try live again', fn: () => this.start('live', { user: true }) } : null;
    if (avail.includes('replay')) {
      const target = (ex && ex.recording) ? ex : null;
      this.start('replay', { example: target, keepNote: true }).then(() => {
        const date = this.player?.rec?.recorded_at;
        this.note(`${reason}, so this is a recorded run${date ? ` from ${date}` : ''}.`, 'warn', retry);
      });
    } else if (avail.includes('sim')) {
      this.start('sim', { keepNote: true }).then(() => this.note(`${reason}, so this is the in-browser simulation.`, 'warn', retry));
    } else {
      const live = this.c.modes.live;
      this.stage?.destroy?.();
      this.stage = null;
      this.status('wait', 'Unavailable');
      this.note('');
      this.wakeEl.replaceChildren();
      append(this.wakeEl, [h('h4', {}, `${reason}.`),
        h('p', {}, 'It may be restarting or over its daily limit. The source code and README explain how it works in the meantime.'),
        h('div', { class: 'du-form__row', style: 'justify-content:center' },
          retry ? h('button', { class: 'du-btn du-btn--small', type: 'button', onclick: retry.fn }, retry.label) : null,
          live?.url && live.stage === 'embed' ? h('a', { class: 'du-btn du-btn--small', href: live.url, target: '_blank', rel: 'noopener' }, 'Open it directly ↗') : null)]);
      this.wakeEl.hidden = false;
    }
  }

  mark(ex) {
    this.example = ex;
    for (const [id, btn] of this.exampleEls) btn.setAttribute('aria-pressed', String(id === ex.id));
  }

  pick(ex) {
    this.mark(ex);
    this.setHappened(ex);
    const stageTop = document.getElementById('stage').getBoundingClientRect().top;
    if (stageTop > window.innerHeight * 0.6 || stageTop < -200) document.getElementById('stage').scrollIntoView({ behavior: 'smooth', block: 'start' });
    if (this.mode === 'replay') { if (ex.recording) this.start('replay', { example: ex, user: true }); return; }
    if (this.mode === 'live' && !this.wakeEl.hidden) {
      this.pending = ex;
      this.note(`"${ex.label}" will run as soon as the live demo is awake.`);
      return;
    }
    this.stage?.onExample(ex);
  }
}

function applyLook(config) {
  const q = new URLSearchParams(location.search);
  const look = ['bw', 'mono'].includes(q.get('look')) ? q.get('look') : config.look;
  const appearance = ['dark', 'light', 'auto'].includes(q.get('appearance')) ? q.get('appearance') : config.appearance;
  const html = document.documentElement;
  html.dataset.look = look;
  const media = matchMedia('(prefers-color-scheme: light)');
  const set = () => { html.dataset.scheme = appearance === 'auto' ? (media.matches ? 'light' : 'dark') : appearance; };
  set();
  if (appearance === 'auto') media.addEventListener('change', set);
}

export async function mount(root = document.getElementById('demo')) {
  document.body.classList.add('du');
  if (!root) { root = h('div', { id: 'demo' }); document.body.append(root); }
  root.replaceChildren(h('div', { class: 'du-boot' }, 'Loading the demo…'));
  let loaded;
  try { loaded = await loadConfig(); } catch (err) {
    root.replaceChildren(h('div', { class: 'du-wrap du-boot' }, h('div', { class: 'du-msg du-msg--warn' }, `This demo's config couldn't be read: ${err.message}`)));
    throw err;
  }
  const { config, errors } = normalize(loaded.config, loaded.base);
  const secrets = findSecrets(loaded.config);
  if (secrets.length) {
    console.error('demo-ui: these config fields look like credentials; live mode is off:', secrets);
    config.modes.available = config.modes.available.filter((m) => m !== 'live');
    if (config.modes.first === 'live') config.modes.first = config.modes.available[0];
  }
  for (const e of errors) console.warn(`demo-ui config: ${e}`);
  applyLook(config);
  const q = new URLSearchParams(location.search);
  const debug = q.get('debug') === '1' || ['localhost', '127.0.0.1', ''].includes(location.hostname);
  const page = new DemoPage(root, config, debug ? errors : [], secrets);
  page.build();
  const forced = q.get('mode');
  const first = forced && config.modes.available.includes(forced) ? forced : config.modes.first;
  if (first) page.start(first);
  else page.note('Nothing to show yet: this demo has no live backend, recording or simulation configured.', 'warn');
  window.demoUI = page; // handy in the console
  return page;
}

// Starts by itself unless the page sets window.DEMO_UI_MANUAL = true and calls mount() later.
if (!window.DEMO_UI_MANUAL) {
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => mount());
  else mount();
}
