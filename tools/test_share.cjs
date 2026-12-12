'use strict';
// Simulated platform/clipboard tests. No messages, posts, or clipboard writes.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const URL_TO_SHARE = 'https://aivic.ca/santa-hotline/';
const html = fs.readFileSync(path.join(__dirname, '../santa-hotline/index.html'), 'utf8');
const source = html.match(/<script id="north-pole-share">([\s\S]*?)<\/script>/)?.[1] || '';

function fixture(options = {}) {
  class Element {
    constructor() { this.hidden = true; this.attrs = {}; this.listeners = {}; this.textContent = ''; this.value = ''; }
    addEventListener(name, fn) { this.listeners[name] = fn; }
    setAttribute(name, value) { this.attrs[name] = String(value); }
    getAttribute(name) { return this.attrs[name] ?? null; }
    click() { return this.listeners.click?.({preventDefault() {}}); }
    focus() { this.focused = true; }
    select() { this.selected = true; }
  }
  const ids = Object.fromEntries(['share-magic', 'share-magic-button', 'share-options', 'share-copy', 'share-url', 'share-status', 'share-sms', 'share-whatsapp', 'share-facebook'].map(id => [id, new Element()]));
  const calls = [], copies = [];
  const navigator = {userAgent: options.ios ? 'iPhone' : 'Chrome', platform: options.ios ? 'iPhone' : 'MacIntel', maxTouchPoints: 0};
  if (options.native) navigator.share = async data => { calls.push(data); return options.native(data); };
  if (!options.noClipboard) navigator.clipboard = {writeText: async value => { if (options.copyFails) throw new Error('denied'); copies.push(value); }};
  const context = {navigator, document: {getElementById: id => ids[id], querySelector: () => ({href: URL_TO_SHARE})}, encodeURIComponent, Error};
  vm.runInNewContext(source, context);
  return {ids, calls, copies, button: ids['share-magic-button'], panel: ids['share-options']};
}

test('native sharing happens only on a click and uses the production page', async () => {
  const f = fixture({native: async () => {}});
  assert.equal(f.calls.length, 0);
  await f.button.click();
  assert.equal(f.calls.length, 1, 'Share control must invoke the native share API');
  assert.equal(f.calls[0].url, URL_TO_SHARE);
  assert.equal(f.calls[0].title, 'Santa’s North Pole Hotline');
  assert.equal(f.panel.hidden, true);
  assert.equal(f.button.disabled, false);
});

test('fallback offers text and social composers without sending anything', async () => {
  const f = fixture(); await f.button.click();
  assert.equal(f.panel.hidden, false);
  assert.equal(f.button.getAttribute('aria-expanded'), 'true');
  assert.equal(f.calls.length, 0);
  assert.match(f.ids['share-sms'].getAttribute('href'), /^sms:\?body=/);
  assert.match(decodeURIComponent(f.ids['share-sms'].getAttribute('href')), /https:\/\/aivic.ca\/santa-hotline\//);
  assert.equal(new URL(f.ids['share-facebook'].getAttribute('href')).searchParams.get('u'), URL_TO_SHARE);
  assert.match(f.ids['share-whatsapp'].getAttribute('href'), /^https:\/\/wa.me\//);
});

test('iOS text composer uses the appropriate body separator', async () => {
  const f = fixture({ios: true}); await f.button.click();
  assert.match(f.ids['share-sms'].getAttribute('href'), /^sms:&body=/);
});

test('copy success copies only the canonical page URL', async () => {
  const f = fixture(); await f.button.click(); await f.ids['share-copy'].click();
  assert.deepEqual(f.copies, [URL_TO_SHARE]);
  assert.match(f.ids['share-status'].textContent, /copied/i);
});

test('unavailable or denied clipboard offers a selected manual-copy link', async () => {
  for (const options of [{noClipboard: true}, {copyFails: true}]) {
    const f = fixture(options); await f.button.click(); await f.ids['share-copy'].click();
    assert.equal(f.ids['share-url'].hidden, false);
    assert.equal(f.ids['share-url'].value, URL_TO_SHARE);
    assert.equal(f.ids['share-url'].selected, true);
    assert.equal(f.copies.length, 0);
  }
});

test('native cancellation is not an error and does not force fallback open', async () => {
  const f = fixture({native: async () => { const e = new Error('cancelled'); e.name = 'AbortError'; throw e; }});
  await f.button.click();
  assert.equal(f.panel.hidden, true);
  assert.equal(f.button.disabled, false);
  assert.equal(f.ids['share-status'].textContent, '');
});

test('native failure exposes another sharing method', async () => {
  const f = fixture({native: async () => { throw new Error('unsupported'); }});
  await f.button.click();
  assert.equal(f.panel.hidden, false);
  assert.match(f.ids['share-status'].textContent, /another way/i);
});

test('duplicate native clicks do not open duplicate share sheets', async () => {
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  const f = fixture({native: () => pending});
  const first = f.button.click(); await f.button.click();
  assert.equal(f.calls.length, 1);
  release(); await first;
  assert.equal(f.button.disabled, false);
});

test('Escape closes fallback and returns focus to the share button', async () => {
  const f = fixture(); await f.button.click();
  f.ids['share-magic'].listeners.keydown?.({key: 'Escape', preventDefault() {}});
  assert.equal(f.panel.hidden, true);
  assert.equal(f.button.focused, true);
  assert.equal(f.button.getAttribute('aria-expanded'), 'false');
});
