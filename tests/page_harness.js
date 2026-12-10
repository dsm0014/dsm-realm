// A fake browser for web/js/main.js under Node (specs 04, 05): fake DOM, a no-op canvas, a scripted fetch and EventSource.
// loadPage({ search, fixtures }) imports the real main.js once and returns the page's hooks. Used by tests/test_map_page.py.
const path = require('path'), url = require('url');
const WEB = path.join(__dirname, '..', 'web');

class El {
  constructor(tag, id) {
    this.tag = tag; this.id = id || ''; this.children = []; this.attrs = {}; this.listeners = {}; this.hidden = false; this.disabled = false;
    this.className = ''; this.title = ''; this._text = ''; this.value = ''; this.selected = false; this.style = {}; this.scrollTop = 0; this.clientWidth = 1000;
    this.width = 1000; this.height = 700; this.onclick = null; this.onchange = null;
    this.classList = { toggle: () => false, add() {}, remove() {} };
  }
  setAttribute(k, v) {
    this.attrs[k] = v;
    if (k === 'disabled') this.disabled = true; else if (k === 'id') this.id = v; else if (k === 'title') this.title = v; else if (k === 'value') this.value = v;
  }
  getAttribute(k) { return this.attrs[k]; }
  appendChild(c) { this.children.push(c); if (this.tag === 'select' && c.selected) this.value = c.value; return c; }
  addEventListener(t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent || '').join(''); }
  contains(n) { return n === this || this.children.some((c) => c.contains && c.contains(n)); }
  focus() {}
  matches() { return false; }
  getContext() { return CTX; }
  all(out = []) { out.push(this); this.children.forEach((c) => c.all && c.all(out)); return out; }
  find(id) { return this.all().find((n) => n.id === id); }
}

const TEXTS = [];                                         // every string drawn on the canvas, in order
const CTX = new Proxy({}, {
  get(t, k) {
    if (k === 'fillText' || k === 'strokeText') return (t_) => { TEXTS.push(String(t_)); };
    if (k === 'measureText') return () => ({ width: 10 });
    if (k === 'createLinearGradient' || k === 'createRadialGradient') return () => ({ addColorStop() {} });
    if (k in t) return t[k];
    if (k === 'getTransform') return undefined;           // terrain.js then draws directly (it has no offscreen bitmap in Node)
    return () => {};
  },
  set(t, k, v) { t[k] = v; return true; }
});

async function loadPage(opts = {}) {
  const els = {}, calls = { fetch: [], sources: [], timers: [] };
  const byId = (id) => (els[id] = els[id] || new El('div', id));
  els['panel-body'] = new El('div', 'panel-body');
  const doc = { hidden: false, title: '', activeElement: null, body: new El('body'), getElementById: byId, createElement: (t) => new El(t), createTextNode: (t) => ({ textContent: String(t) }), addEventListener() {} };
  class ES {
    constructor(u) { this.url = u; this.handlers = {}; calls.sources.push(this); }
    addEventListener(t, f) { this.handlers[t] = f; }
    close() {}
  }
  const page = { net: { world: opts.world || null, session: { commands_enabled: true }, fail: false }, calls, els, ES };
  globalThis.document = doc;
  globalThis.window = { location: { search: opts.search || '' }, devicePixelRatio: 1, addEventListener() {}, requestAnimationFrame: () => 1, cancelAnimationFrame() {}, console, confirm: () => true };
  if (!opts.noES) { globalThis.window.EventSource = ES; globalThis.EventSource = ES; }
  globalThis.performance = { now: () => 0 };
  globalThis.requestAnimationFrame = () => 1;
  globalThis.Image = class { set src(v) { if (this.onerror) setTimeout(() => this.onerror(), 0); } };
  const realSet = globalThis.setInterval;
  globalThis.setInterval = (f, ms) => { calls.timers.push({ f, ms, on: true }); return calls.timers.length; };
  globalThis.clearInterval = (id) => { if (calls.timers[id - 1]) calls.timers[id - 1].on = false; };
  globalThis.fetch = async (u, o) => {
    calls.fetch.push(u);
    const ok = (j) => ({ ok: true, status: 200, json: async () => j });
    if (u.indexOf('/api/world') === 0 && !page.net.fail) return ok(page.net.world);
    if (u.indexOf('/api/session') === 0) return ok(page.net.session);
    if (u.indexOf('/api/runs') === 0) return ok({ runs: [] });
    return { ok: false, status: 404, json: async () => ({}) };
  };
  await import(url.pathToFileURL(path.join(WEB, 'js', 'main.js')).href);
  await new Promise((r) => setTimeout(r, 20));
  page.realm = globalThis.window.__realm;
  page.settle = () => new Promise((r) => setTimeout(r, 10));
  page.polls = () => calls.timers.filter((t) => t.on && t.ms === 3000).length;
  page.El = El;
  page.texts = () => { const t = TEXTS.slice(); TEXTS.length = 0; page.realm.paint(0); const out = TEXTS.slice(); TEXTS.length = 0; return out; };   // what one fresh paint draws
  return page;
}
module.exports = { loadPage, El, WEB };
