'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const industryDemos = require('./industry_demo_fixtures.json');

const file = path.join(__dirname, '../ai-receptionist-demos/demos.js');
const PIN = 'https://unpkg.com/@elevenlabs/convai-widget-embed@0.32.0/dist/index.js';
const agents = [
  {key: 'donna', name: 'Donna', agent_id: 'agent_4901m9k74qeffe3bhb62ftvp7ckf'},
  {key: 'becky', name: 'Becky', agent_id: 'agent_6601m9faeda0f3pvz6qsg13z9xwa'},
  {key: 'sean', name: 'Sean', agent_id: 'agent_8701m9mak8fxfr6rw82b03gzzghb'},
  {key: 'santa', name: 'Santa', agent_id: 'agent_5601m9mbwx92fb4v4f8c3z8p8wv0'},
  ...industryDemos
];
const settle = async () => { for (let i = 0; i < 30; i++) await Promise.resolve(); };

// Execute the actual inline srcdoc code in a separate VM global. Only the remote
// SDK/network is simulated; there are deliberately no start/endSession methods.
function fixture(options = {}) {
  const ids = {}, opens = [], retries = [], scripts = [], fetches = [], frames = [], messages = [];
  const timers = new Map(); let nextTimer = 0;
  function setTimer(cb, owner) { timers.set(++nextTimer, {cb, owner}); return nextTimer; }
  class Element {
    constructor(tag = 'div') { this.tagName = tag; this.attrs = {}; this.children = []; this.hidden = false; this.listeners = {}; this.textContent = ''; this.style = {}; }
    setAttribute(k, v) { this.attrs[k] = String(v); }
    getAttribute(k) { return this.attrs[k] ?? null; }
    addEventListener(k, cb) { this.listeners[k] = cb; }
    click() { return this.listeners.click?.({preventDefault() {}}); }
    replaceChildren(...nodes) { for (const n of [...this.children]) n.remove(); for (const n of nodes) this.appendChild(n); }
    appendChild(n) {
      n.parentNode = this; this.children.push(n);
      if (n.tagName === 'iframe') {
        frames.push(n); n.contentWindow = {}; n.childTimers = [];
        if (!options.holdBootstrap) startFrame(n);
      }
      return n;
    }
    remove() {
      this.removed = true;
      if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(n => n !== this);
      if (this.tagName === 'iframe') for (const [id, timer] of timers) if (timer.owner === this) timers.delete(id);
    }
    scrollIntoView() {}
  }
  for (const {key} of agents) {
    for (const suffix of ['panel', 'mount', 'status']) ids[key + '-' + suffix] = new Element();
    const open = new Element('button'); open.setAttribute('data-demo-open', key); opens.push(open);
    const retry = new Element('button'); retry.setAttribute('data-demo-retry', key); retries.push(retry);
  }
  const config = {terms_text: 'Keep the original consent', terms_html: '<p>Keep the original consent</p>', terms_key: 'consent-v1', disable_banner: false, language: 'en', nested: {consent: true}};
  const listeners = {};
  const context = {
    AbortController, Promise, Object, Error, encodeURIComponent,
    location: {origin: 'https://aivic.ca'},
    addEventListener: (type, cb) => { listeners[type] = cb; },
    document: {
      getElementById: key => ids[key],
      querySelectorAll: selector => selector === '[data-demo-open]' ? opens : retries,
      querySelector: selector => {
        const m = selector.match(/\[data-demo-(open|retry)="(\w+)"\]/);
        return m ? (m[1] === 'open' ? opens : retries).find(el => el.getAttribute('data-demo-' + m[1]) === m[2]) : null;
      },
      createElement: tag => new Element(tag),
      head: {appendChild(script) { scripts.push(script); throw new Error('SDK must not run in parent'); }}
    },
    fetch: async (url, settings) => {
      fetches.push({url, settings});
      if (options.fetch) return options.fetch(url, settings, fetches.length);
      const id = url.match(/agents\/([^/]+)\/widget/)[1];
      return {ok: true, json: async () => ({agent_id: id, widget_config: options.config || config})};
    },
    customElements: {get: () => undefined},
    setTimeout: cb => setTimer(cb, null),
    clearTimeout: n => timers.delete(n),
    matchMedia: () => ({matches: true})
  };
  function send(frame, data, overrides = {}) {
    listeners.message?.({source: frame.contentWindow, origin: context.location.origin, data, ...overrides});
  }
  function startFrame(frame) {
    const tags = [...frame.srcdoc.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script\s*>/gi)];
    const payload = tags.find(([, attrs]) => /application\/json/.test(attrs));
    assert.ok(payload, 'srcdoc must contain a non-executable JSON payload');
    frame.payload = JSON.parse(payload[2]);
    const body = new Element('body'), registered = new Map();
    frame.body = body;
    const child = {
      document: {
        body,
        getElementById: key => key === 'demo-payload' ? {textContent: payload[2]} : null,
        createElement: tag => new Element(tag),
        head: {appendChild(script) {
          script.frame = frame; scripts.push(script);
          if (options.holdScript) return;
          const count = scripts.length;
          queueMicrotask(() => {
            if (frame.removed) return;
            if (options.failScript?.(count)) script.onerror?.();
            else { registered.set('elevenlabs-convai', function Widget() {}); script.onload?.(); }
          });
        }}
      },
      parent: {postMessage(data, targetOrigin) {
        assert.equal(targetOrigin, context.location.origin, 'No wildcard target origins');
        messages.push({frame, data, targetOrigin});
        queueMicrotask(() => { if (!frame.removed) send(frame, data); });
      }},
      location: context.location,
      customElements: {get: key => registered.get(key)},
      setTimeout: cb => setTimer(cb, frame),
      clearTimeout: n => timers.delete(n)
    };
    Object.assign(frame.contentWindow, child); frame.contentWindow.window = frame.contentWindow;
    vm.createContext(frame.contentWindow);
    for (const [, attrs, source] of tags) if (!/application\/json/.test(attrs)) {
      assert.doesNotMatch(attrs, /\bsrc\s*=/, 'SDK must be created by the real bootstrap');
      vm.runInContext(source, frame.contentWindow);
    }
  }
  context.window = context;
  vm.runInNewContext(fs.readFileSync(file, 'utf8'), context);
  const frameFor = key => ids[key + '-mount'].children[0];
  const widgetFor = key => frameFor(key)?.body.children.find(el => el.tagName === 'elevenlabs-convai');
  const activeFrames = () => Object.entries(ids).filter(([id]) => id.endsWith('-mount')).flatMap(([, el]) => el.children);
  const expire = owner => { for (const [id, t] of [...timers]) if (owner === undefined || t.owner === owner) { timers.delete(id); t.cb(); } };
  return {ids, opens, retries, scripts, fetches, config, timers, context, frames, messages, send, frameFor, widgetFor, activeFrames, expire};
}

for (const [index, agent] of agents.entries()) test(agent.key + ' mounts lazily in one disposable frame preserving public config and consent', async () => {
  const f = fixture();
  assert.equal(f.scripts.length, 0); assert.equal(f.fetches.length, 0);
  f.opens[index].click(); f.opens[index].click(); await settle();
  const frame = f.frameFor(agent.key), widget = f.widgetFor(agent.key);
  assert.equal(frame.tagName, 'iframe');
  assert.equal(f.activeFrames().length, 1);
  assert.equal(widget.getAttribute('agent-id'), agent.agent_id);
  assert.deepEqual(JSON.parse(widget.getAttribute('override-config')), {...f.config, disable_banner: true});
  assert.equal(f.config.disable_banner, false, 'Original public config is not mutated');
  assert.ok(JSON.parse(widget.getAttribute('text-contents')).main_label.startsWith(agent.player_name || agent.name));
  assert.deepEqual(JSON.parse(widget.getAttribute('text-contents')), {
    main_label: frame.payload.demo.name + ' · ' + frame.payload.demo.label,
    start_call: 'Start voice demo', end_call: 'End voice demo', start_chat: 'Type instead'
  });
  for (const [attr, value] of Object.entries({variant: 'full', layout: 'page', 'mobile-fullscreen': 'false', dismissible: 'false', 'avatar-orb-color-1': '#0e7c6f', 'avatar-orb-color-2': '#f2a65a'})) assert.equal(widget.getAttribute(attr), value);
  assert.match(frame.title || frame.getAttribute('title'), /voice demo/i);
  assert.match(frame.allow || frame.getAttribute('allow'), /microphone/);
  assert.match(frame.allow || frame.getAttribute('allow'), /autoplay/);
  assert.equal(frame.style.height, '480px');
  assert.equal(f.fetches.length, 1);
  assert.equal(f.scripts.length, 1); assert.equal(f.scripts[0].src, PIN);
  assert.equal(f.scripts[0].frame, frame);
  f.opens[index].click(); f.retries[index].click(); await settle();
  assert.equal(f.frameFor(agent.key), frame, 'Ready clicks must not replace a potentially active player');
  assert.equal(f.fetches.length, 1);
  assert.equal(f.timers.size, 0);
  assert.match(f.ids[agent.key + '-status'].textContent, /^Ready/);
});

test('switching demos removes previous controls and leaves only the selected player', async () => {
  const f = fixture();
  f.opens[0].click(); await settle();
  const first = f.frameFor('donna'); assert.ok(first, f.ids['donna-status'].textContent);
  f.opens[4].click();
  assert.equal(first.removed, true, 'Destroy the old browsing context before fetching the next config');
  assert.equal(f.activeFrames().length, 0);
  await settle();
  assert.equal(f.ids['donna-mount'].children.length, 0);
  assert.equal(f.ids['donna-panel'].hidden, true);
  assert.equal(f.opens[0].getAttribute('aria-expanded'), 'false');
  assert.equal(f.widgetFor('harbour').getAttribute('agent-id'), industryDemos[0].agent_id);
  assert.equal(f.activeFrames().length, 1);
  assert.equal(f.scripts.length, 2, 'Each disposable frame owns its pinned SDK');
  assert.notEqual(f.frameFor('harbour').contentWindow, first.contentWindow);
});

test('CDN failure gives visible retry and a subsequent click mounts fresh controls', async () => {
  const f = fixture({failScript: count => count === 1});
  f.opens[0].click(); await settle();
  assert.equal(f.activeFrames().length, 0);
  assert.equal(f.retries[0].hidden, false);
  assert.match(f.ids['donna-status'].textContent, /could not load/);
  assert.equal(f.scripts[0].removed, true);
  assert.equal(f.frames[0].removed, true);
  f.retries[0].click(); await settle();
  assert.ok(f.widgetFor('donna'));
  assert.equal(f.scripts.length, 2);
  assert.equal(f.retries[0].hidden, true);
  assert.equal(f.timers.size, 0);
});

test('configuration HTTP failure does not load SDK and can retry', async () => {
  const f = fixture({fetch: async (url, settings, count) => ({
    ok: count !== 1, status: 503,
    json: async () => ({agent_id: url.match(/agents\/([^/]+)\/widget/)[1], widget_config: {terms_key: 'keep'}})
  })});
  f.opens[0].click(); await settle();
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.scripts.length, 0);
  assert.match(f.ids['donna-status'].textContent, /HTTP 503/, 'Report the exact public configuration HTTP issue');
  f.retries[0].click(); await settle();
  assert.ok(f.widgetFor('donna'));
  assert.equal(f.fetches.length, 2);
  assert.equal(f.timers.size, 0);
});

test('wrong agent identity fails closed before mounting a frame or requesting SDK', async () => {
  const f = fixture({fetch: async () => ({ok: true, json: async () => ({agent_id: 'wrong', widget_config: {disable_banner: false}})})});
  f.opens[0].click(); await settle();
  assert.equal(f.activeFrames().length, 0);
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.scripts.length, 0);
});

test('configuration timeout aborts pending request and exposes retry', async () => {
  const f = fixture({fetch: (url, {signal}) => new Promise((resolve, reject) => signal.addEventListener('abort', () => reject(new Error('aborted'))))});
  f.opens[0].click(); await settle(); f.expire(); await settle();
  assert.equal(f.fetches[0].settings.signal.aborted, true);
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.activeFrames().length, 0);
  assert.equal(f.timers.size, 0);
});

test('SDK timeout cleans up failed script and permits a fresh frame on retry', async () => {
  const options = {holdScript: true}; const f = fixture(options);
  f.opens[0].click(); await settle();
  f.expire(f.frameFor('donna')); await settle();
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.scripts[0].onload, null);
  assert.equal(f.scripts[0].removed, true);
  assert.equal(f.frames[0].removed, true);
  options.holdScript = false;
  f.retries[0].click(); await settle();
  assert.ok(f.widgetFor('donna'));
  assert.equal(f.scripts.length, 2);
  assert.equal(f.timers.size, 0);
});

test('stale A completion cannot clear a newer A player after A to B to A', async () => {
  let resolveFirst;
  const response = url => ({ok: true, json: async () => ({agent_id: url.match(/agents\/([^/]+)\/widget/)[1], widget_config: {terms_key: 'keep'}})});
  const f = fixture({fetch: (url, settings, count) => count === 1 ? new Promise(resolve => { resolveFirst = () => resolve(response(url)); }) : Promise.resolve(response(url))});
  f.opens[0].click(); await settle();
  f.opens[4].click(); await settle();
  f.opens[0].click(); await settle();
  const newest = f.frameFor('donna'); assert.ok(newest);
  resolveFirst(); await settle();
  assert.equal(f.frameFor('donna'), newest, 'Stale completion must not destroy the newer same-card frame');
  assert.match(f.ids['donna-status'].textContent, /^Ready/);
  assert.equal(f.retries[0].hidden, true);
  assert.equal(f.activeFrames().length, 1);
});

test('player messages require the current window, origin, agent and generation', async () => {
  for (const variant of ['origin', 'agent', 'generation', 'window']) {
    const f = fixture({holdScript: true});
    f.opens[0].click(); await settle();
    const frame = f.frameFor('donna');
    const data = {type: 'aivic-demo-ready', agentId: frame.payload.demo.agentId, generation: frame.payload.generation};
    const overrides = {};
    if (variant === 'origin') overrides.origin = 'https://untrusted.example';
    if (variant === 'agent') data.agentId = 'agent_wrong';
    if (variant === 'generation') data.generation++;
    if (variant === 'window') overrides.source = {};
    f.send(frame, data, overrides);
    assert.match(f.ids['donna-status'].textContent, /^Loading/, variant + ' must be ignored');
    assert.equal(f.frameFor('donna') === frame, true);
  }
});

test('public terms survive script-closing payloads without creating executable tags', async () => {
  const hostile = '</ScRiPt ><script>globalThis.injected=true</script><p>Original terms</p>';
  const f = fixture({config: {terms_html: hostile, terms_text: 'A < B', terms_key: 'original'}});
  f.opens[0].click(); await settle();
  const frame = f.frameFor('donna');
  assert.equal(!!frame, true, 'Hostile-looking terms must be safely serialized, not break the player');
  assert.equal(JSON.parse(f.widgetFor('donna').getAttribute('override-config')).terms_html, hostile);
  assert.equal([...frame.srcdoc.matchAll(/<script\b/gi)].length, 2, 'Only payload and trusted bootstrap scripts may exist');
  assert.equal(frame.contentWindow.injected, undefined);
});

test('a blocked frame bootstrap times out and permits retry', async () => {
  const options = {holdBootstrap: true}; const f = fixture(options);
  f.opens[0].click(); await settle();
  assert.equal(f.activeFrames().length, 1);
  f.expire(null); await settle();
  assert.equal(f.activeFrames().length, 0, 'The parent must dispose a frame that never reports ready');
  assert.equal(f.retries[0].hidden, false);
  assert.match(f.ids['donna-status'].textContent, /timed out/);
  options.holdBootstrap = false;
  f.retries[0].click(); await settle();
  assert.equal(!!f.widgetFor('donna'), true);
});

test('unexpected network errors do not expose raw diagnostics in public status', async () => {
  const f = fixture({fetch: async () => { throw new Error('private-diagnostic-marker'); }});
  f.opens[0].click(); await settle();
  assert.doesNotMatch(f.ids['donna-status'].textContent, /private-diagnostic-marker/);
  assert.match(f.ids['donna-status'].textContent, /Network or configuration error/);
});

test('unsupported browser fails clearly without SDK or configuration request', async () => {
  const f = fixture(); delete f.context.AbortController;
  f.opens[0].click(); await settle();
  assert.equal(f.retries[0].hidden, false);
  assert.equal(f.fetches.length, 0);
  assert.equal(f.scripts.length, 0);
});
