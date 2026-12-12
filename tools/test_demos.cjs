'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const file = path.join(__dirname, '../ai-receptionist-demos/demos.js');
const settle = async () => { for (let i = 0; i < 15; i++) await Promise.resolve(); };

function fixture(options = {}) {
  class Element {
    constructor(tag = 'div') { this.tagName = tag; this.attrs = {}; this.children = []; this.hidden = false; this.listeners = {}; this.textContent = ''; }
    setAttribute(k, v) { this.attrs[k] = String(v); }
    getAttribute(k) { return this.attrs[k] ?? null; }
    addEventListener(k, cb) { this.listeners[k] = cb; }
    click() { return this.listeners.click?.({preventDefault() {}}); }
    replaceChildren(...nodes) { this.children = nodes; }
    appendChild(n) { this.children.push(n); return n; }
    remove() { this.removed = true; }
    scrollIntoView() {}
  }
  const ids = {}, opens = [], retries = [], scripts = [], fetches = [];
  for (const key of ['donna', 'becky', 'sean', 'santa']) {
    for (const suffix of ['panel', 'mount', 'status']) ids[key + '-' + suffix] = new Element();
    const open = new Element('button'); open.setAttribute('data-demo-open', key); opens.push(open);
    const retry = new Element('button'); retry.setAttribute('data-demo-retry', key); retries.push(retry);
  }
  const registered = new Map();
  const config = {terms_text: 'Keep the original consent', terms_html: '<p>Keep the original consent</p>', terms_key: 'consent-v1', disable_banner: false, language: 'en'};
  const timers = new Map(); let nextTimer = 0;
  const context = {
    AbortController, Promise, Object, Error, encodeURIComponent,
    document: {
      getElementById: key => ids[key],
      querySelectorAll: selector => selector === '[data-demo-open]' ? opens : retries,
      querySelector: selector => {
        const m = selector.match(/\[data-demo-(open|retry)="(\w+)"\]/);
        return m ? (m[1] === 'open' ? opens : retries).find(el => el.getAttribute('data-demo-' + m[1]) === m[2]) : null;
      },
      createElement: tag => new Element(tag),
      head: {appendChild(script) {
        scripts.push(script);
        if (options.holdScript) return;
        queueMicrotask(() => {
          if (options.failScript?.(scripts.length)) script.onerror();
          else { registered.set('elevenlabs-convai', function Widget() {}); script.onload(); }
        });
      }}
    },
    fetch: async (url, settings) => {
      fetches.push({url, settings});
      if (options.fetch) return options.fetch(url, settings, fetches.length);
      const id = url.match(/agents\/([^/]+)\/widget/)[1];
      return {ok: true, json: async () => ({agent_id: id, widget_config: {...config}})};
    },
    customElements: {get: key => registered.get(key)},
    setTimeout: cb => { timers.set(++nextTimer, cb); return nextTimer; },
    clearTimeout: n => timers.delete(n),
    matchMedia: () => ({matches: true})
  };
  context.window = context;
  vm.runInNewContext(fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '', context);
  return {ids, opens, retries, scripts, fetches, config, timers, context};
}

test('click lazily mounts Donna with original terms, no banner, and one shared SDK', async () => {
  const f = fixture();
  assert.equal(f.scripts.length, 0);
  assert.equal(f.fetches.length, 0);
  f.opens[0].click(); f.opens[0].click();
  await settle();
  assert.equal(f.ids['donna-mount'].children.length, 1, 'Donna controls must mount after clicking');
  const widget = f.ids['donna-mount'].children[0];
  assert.equal(widget.getAttribute('agent-id'), 'agent_4901m9k74qeffe3bhb62ftvp7ckf');
  const cfg = JSON.parse(widget.getAttribute('override-config'));
  assert.equal(cfg.disable_banner, true);
  assert.equal(cfg.terms_text, f.config.terms_text);
  assert.equal(cfg.terms_key, f.config.terms_key);
  assert.equal(f.config.disable_banner, false, 'Original config must not be mutated');
  assert.equal(f.fetches.length, 1, 'Duplicate clicks must not duplicate loads');
  f.opens[1].click(); await settle();
  assert.equal(f.ids['becky-mount'].children[0].getAttribute('agent-id'), 'agent_6601m9faeda0f3pvz6qsg13z9xwa');
  assert.equal(f.scripts.length, 1, 'Both agents share the pinned SDK');
  assert.match(f.scripts[0].src, /@0\.32\.0/);
  assert.equal(f.timers.size, 0);
});

test('CDN failure gives visible retry and a subsequent click mounts controls', async () => {
  const f = fixture({failScript: count => count === 1});
  f.opens[0].click(); await settle();
  assert.equal(f.ids['donna-mount'].children.length, 0);
  assert.equal(f.retries[0].hidden, false);
  assert.match(f.ids['donna-status'].textContent, /could not load/);
  assert.equal(f.scripts[0].removed, true);
  f.retries[0].click(); await settle();
  assert.equal(f.ids['donna-mount'].children.length, 1);
  assert.equal(f.scripts.length, 2);
  assert.equal(f.retries[0].hidden, true);
  assert.equal(f.timers.size, 0);
});

test('configuration HTTP failure does not load SDK and can retry', async () => {
  const f = fixture({fetch: async (url, settings, count) => ({
    ok: count !== 1,
    json: async () => ({agent_id: url.match(/agents\/([^/]+)\/widget/)[1], widget_config: {terms_key: 'keep'}})
  })});
  f.opens[0].click(); await settle();
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.scripts.length, 0);
  f.retries[0].click(); await settle();
  assert.equal(f.ids['donna-mount'].children.length, 1);
  assert.equal(f.fetches.length, 2);
  assert.equal(f.timers.size, 0);
});

test('wrong agent identity fails closed before rendering an attributed or wrong demo', async () => {
  const f = fixture({fetch: async () => ({ok: true, json: async () => ({agent_id: 'wrong', widget_config: {disable_banner: false}})})});
  f.opens[0].click(); await settle();
  assert.equal(f.ids['donna-mount'].children.length, 0);
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.scripts.length, 0);
});

test('concurrent agent opens share the SDK and repeated ready clicks preserve widgets', async () => {
  const f = fixture();
  f.opens[0].click(); f.opens[1].click(); await settle();
  const widget = f.ids['donna-mount'].children[0];
  assert.equal(f.scripts.length, 1);
  assert.equal(f.fetches.length, 2);
  f.opens[0].click(); f.retries[0].click(); await settle();
  assert.equal(f.ids['donna-mount'].children[0], widget, 'Never replace a ready, potentially active call');
  assert.equal(f.fetches.length, 2);
});

test('configuration timeout aborts pending request and exposes retry', async () => {
  const f = fixture({fetch: (url, {signal}) => new Promise((resolve, reject) => signal.addEventListener('abort', () => reject(new Error('aborted'))))});
  f.opens[0].click(); await settle();
  for (const cb of [...f.timers.values()]) cb();
  await settle();
  assert.equal(f.fetches[0].settings.signal.aborted, true);
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.ids['donna-mount'].children.length, 0);
  assert.equal(f.timers.size, 0);
});

test('SDK timeout cleans up failed script and permits a clean retry', async () => {
  const options = {holdScript: true};
  const f = fixture(options);
  f.opens[0].click(); await settle();
  for (const cb of [...f.timers.values()]) cb();
  await settle();
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.scripts[0].onload, null, 'Timed-out attempt must not handle late onload');
  assert.equal(f.scripts[0].removed, true);
  options.holdScript = false;
  f.retries[0].click(); await settle();
  assert.equal(f.ids['donna-mount'].children.length, 1);
  assert.equal(f.scripts.length, 2);
  assert.equal(f.timers.size, 0);
});

test('Sean mounts lazily with his exact ID and shares the SDK with both existing agents', async () => {
  const f = fixture();
  assert.equal(f.fetches.length, 0);
  assert.equal(f.scripts.length, 0);
  f.opens[2].click(); f.opens[2].click();
  await settle();
  assert.equal(f.ids['sean-mount'].children.length, 1, 'Sean must mount without replacing the existing agents');
  const widget = f.ids['sean-mount'].children[0];
  assert.equal(widget.getAttribute('agent-id'), 'agent_8701m9mak8fxfr6rw82b03gzzghb');
  const cfg = JSON.parse(widget.getAttribute('override-config'));
  assert.equal(cfg.disable_banner, true);
  assert.equal(cfg.terms_text, f.config.terms_text);
  assert.equal(cfg.terms_key, f.config.terms_key);
  assert.match(JSON.parse(widget.getAttribute('text-contents')).main_label, /^Sean/);
  f.opens[0].click(); f.opens[1].click(); await settle();
  assert.equal(f.fetches.length, 3);
  assert.equal(f.scripts.length, 1);
  assert.equal(f.ids['sean-mount'].children[0], widget);
  assert.equal(f.timers.size, 0);
});

test('Santa mounts lazily, preserves consent, and shares the SDK with all existing demos', async () => {
  const f = fixture();
  assert.equal(f.fetches.length, 0);
  assert.equal(f.scripts.length, 0);
  f.opens[3].click(); f.opens[3].click(); await settle();
  assert.equal(f.ids['santa-mount'].children.length, 1, 'Santa must have a working independent loader');
  const widget = f.ids['santa-mount'].children[0];
  assert.equal(widget.getAttribute('agent-id'), 'agent_5601m9mbwx92fb4v4f8c3z8p8wv0');
  const cfg = JSON.parse(widget.getAttribute('override-config'));
  assert.equal(cfg.disable_banner, true);
  for (const key of ['terms_text', 'terms_html', 'terms_key', 'language']) assert.equal(cfg[key], f.config[key]);
  assert.match(JSON.parse(widget.getAttribute('text-contents')).main_label, /^Santa/);
  for (const open of f.opens.slice(0, 3)) open.click();
  await settle();
  assert.equal(f.fetches.length, 4);
  assert.equal(f.scripts.length, 1);
  assert.equal(f.ids['santa-mount'].children[0], widget);
  assert.equal(f.timers.size, 0);
});

test('unsupported browser fails clearly without SDK or configuration request', async () => {
  const f = fixture(); delete f.context.AbortController;
  f.opens[0].click(); await settle();
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.fetches.length, 0);
  assert.equal(f.scripts.length, 0);
});
