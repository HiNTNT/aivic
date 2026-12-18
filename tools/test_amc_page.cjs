'use strict';
// Runs the page's real demo script against a simulated DOM. Nothing is sent.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const html = fs.readFileSync(path.join(__dirname, '../automated-marketing-campaigns/index.html'), 'utf8');
const source = html.match(/<script id="amc-demo">([\s\S]*?)<\/script>/)?.[1] || '';
const STEPS = [0, 1, 2, 3];
const REASONS = {reply: 'the customer replied', book: 'the customer booked', optout: 'the customer opted out'};

// Elements exist only for ids in the markup, seeded from their real attributes.
function fixture() {
  assert.ok(source, 'demo script exists');
  const elements = new Map();
  function getElementById(id) {
    if (elements.has(id)) return elements.get(id);
    const tag = html.match(new RegExp(`<\\w+\\b[^>]*\\sid="${id}"[^>]*>`))?.[0];
    if (!tag) return null;
    const element = {
      hidden: /\shidden[\s>]/.test(tag),
      textContent: html.slice(html.indexOf(tag) + tag.length).split('<')[0],
      attrs: Object.fromEntries([...tag.matchAll(/([\w-]+)="([^"]*)"/g)].map(m => [m[1], m[2]])),
      listeners: {},
      addEventListener(name, fn) { this.listeners[name] = fn; },
      setAttribute(name, value) { this.attrs[name] = String(value); },
    };
    elements.set(id, element);
    return element;
  }
  vm.runInNewContext(source, {document: {getElementById}});
  const el = getElementById;
  return {
    el,
    click: id => el(id).listeners.click(),
    states: () => STEPS.map(i => el(`amc-step-${i}`).attrs['data-state']),
    badges: () => STEPS.map(i => el(`amc-badge-${i}`).textContent),
    shown: () => STEPS.filter(i => !el(`amc-mail-${i}`).hidden),
    pressed: () => STEPS.filter(i => el(`amc-pick-${i}`).attrs['aria-pressed'] === 'true'),
    stopsEnabled: () => Object.keys(REASONS).every(k => !('disabled' in el(`amc-${k}`).attrs)),
    status: () => el('amc-status').textContent,
    note: () => !el('amc-preview-note').hidden,
    noteText: () => el('amc-preview-note').textContent,
  };
}

const INITIAL = ['sent', 'scheduled', 'scheduled', 'scheduled'];
const STOPPED = ['sent', 'skipped-stopped', 'skipped-stopped', 'skipped-stopped'];

function assertInitial(f) {
  assert.deepEqual(f.states(), INITIAL);
  assert.deepEqual(f.badges(), ['Sent', 'Scheduled', 'Scheduled', 'Scheduled']);
  assert.deepEqual(f.shown(), [0]);
  assert.match(f.status(), /^Sequence active/);
  assert.equal(f.el('amc-controls').hidden, false);
  for (const key of Object.keys(REASONS)) assert.equal(f.el(`amc-${key}`).attrs['aria-pressed'], 'false');
  assert.equal(f.note(), false);
  for (const i of STEPS) {
    assert.equal(f.el(`amc-pick-${i}`).hidden, false);
    assert.equal(f.el(`amc-pick-${i}`).attrs['aria-pressed'], String(i === 0));
  }
}

function assertStopped(f, key) {
  assert.deepEqual(f.states(), STOPPED);
  for (const k of Object.keys(REASONS)) assert.equal(f.el(`amc-${k}`).attrs['aria-pressed'], String(k === key));
  assert.equal(f.note(), f.shown().length === 1 && f.states()[f.shown()[0]] === 'skipped-stopped');
  assert.deepEqual(f.badges(), ['Sent', ...Array(3).fill('Skipped — stopped')]);
  assert.equal(f.status(), `Stopped: ${REASONS[key]}. Cancelled: +1 day, +3 days, +7 days.`);
}

test('initializes with one sent step and the controls revealed', () => {
  assertInitial(fixture());
});

test('selecting a preview never changes the sequence', () => {
  const f = fixture();
  const status = f.status();
  for (const i of [2, 1, 3, 0]) {
    f.click(`amc-pick-${i}`);
    assert.deepEqual(f.shown(), [i]);
    assert.equal(f.shown().length, 1);
    assert.deepEqual(f.pressed(), [i]);
    assert.equal(f.el(`amc-pick-${i}`).attrs['aria-pressed'], 'true');
    assert.deepEqual(f.states(), INITIAL);
    assert.equal(f.status(), status);
  }
});

for (const key of Object.keys(REASONS)) {
  test(`${key}: stops, keeps the first reason and resets`, () => {
    const f = fixture();
    f.click('amc-pick-2');
    const previewed = f.shown();
    f.click(`amc-${key}`);
    assertStopped(f, key);
    assert.deepEqual(f.shown(), previewed);
    assert.deepEqual(f.pressed(), [2]);
    assert.ok(f.stopsEnabled());
    for (const other of [key, ...Object.keys(REASONS)]) {
      f.click(`amc-${other}`);
      assertStopped(f, key);
      assert.ok(f.stopsEnabled());
    }
    f.click('amc-pick-2');
    assert.deepEqual(f.shown(), [2]);
    assertStopped(f, key);
    f.click('amc-reset');
    assertInitial(f);
    const next = key === 'reply' ? 'book' : 'reply';
    f.click(`amc-${next}`);
    assertStopped(f, next);
  });
}

test('preview note shows only when the previewed step was skipped', () => {
  const f = fixture();
  assert.equal(f.note(), false);
  f.click('amc-pick-1');
  assert.equal(f.note(), false);
  f.click('amc-optout');
  assert.equal(f.note(), true);
  assert.equal(f.noteText(), 'Not sent. This is the message that would have gone out.');
  f.click('amc-pick-0');
  assert.equal(f.note(), false);
  f.click('amc-pick-3');
  assert.equal(f.note(), true);
  f.click('amc-reset');
  assert.equal(f.note(), false);
  f.click('amc-pick-2');
  assert.equal(f.note(), false);
});

test('stop buttons show the first chosen reason as pressed until reset', () => {
  const f = fixture();
  f.click('amc-book');
  assert.equal(f.el('amc-book').attrs['aria-pressed'], 'true');
  assert.equal(f.el('amc-reply').attrs['aria-pressed'], 'false');
  f.click('amc-reply');
  assert.equal(f.el('amc-reply').attrs['aria-pressed'], 'false');
  assert.equal(f.el('amc-book').attrs['aria-pressed'], 'true');
  f.click('amc-reset');
  for (const key of Object.keys(REASONS)) assert.equal(f.el(`amc-${key}`).attrs['aria-pressed'], 'false');
});
