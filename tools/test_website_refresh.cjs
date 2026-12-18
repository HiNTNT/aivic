'use strict';
// Runs the page's real estimator script against a simulated DOM. Nothing is sent.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const html = fs.readFileSync(path.join(__dirname, '../website-refresh/index.html'), 'utf8');
const source = html.match(/<script id="website-refresh-estimator">([\s\S]*?)<\/script>/)?.[1] || '';

// Elements exist only for ids in the markup, seeded from their real attributes.
function fixture() {
  const elements = new Map();
  function getElementById(id) {
    if (elements.has(id)) return elements.get(id);
    const tag = html.match(new RegExp(`<\\w+\\b[^>]*\\bid="${id}"[^>]*>`))?.[0];
    if (!tag) return null;
    const element = {
      value: tag.match(/\bvalue="([^"]*)"/)?.[1] ?? '',
      checked: /\schecked[\s>]/.test(tag),
      hidden: /\shidden[\s>]/.test(tag),
      textContent: '', attrs: {}, listeners: {},
      addEventListener(name, fn) { this.listeners[name] = fn; },
      setAttribute(name, value) { this.attrs[name] = String(value); },
    };
    elements.set(id, element);
    return element;
  }
  vm.runInNewContext(source, {document: {getElementById}, encodeURIComponent});
  const el = getElementById;
  return {
    el,
    choose(value) {
      el('project-refresh').checked = value === 'refresh';
      el('project-new').checked = value === 'new';
      el(`project-${value}`).listeners.change();
    },
    pages(value) { el('extra-pages').value = value; el('extra-pages').listeners.input(); },
    enquiry() {
      const url = new URL(el('quote-link').attrs.href);
      assert.equal(url.protocol, 'mailto:');
      assert.equal(url.pathname, 'sean@aivic.ca');
      return {subject: url.searchParams.get('subject'), body: url.searchParams.get('body')};
    },
  };
}

test('defaults to a refresh with no additional pages and reveals the estimator', () => {
  const f = fixture();
  assert.equal(f.el('estimator').hidden, false);
  assert.equal(f.el('totals').hidden, false);
  assert.equal(f.el('one-time-total').textContent, '$599');
  assert.equal(f.el('monthly-total').textContent, '$30/month');
  assert.equal(f.el('extra-error').hidden, true);
  assert.match(f.enquiry().body, /Selection: Website refresh/);
  assert.match(f.enquiry().body, /Additional pages: 0 /);
});

test('both bases with zero and two extra pages, switching either way', () => {
  const f = fixture();
  const cases = [['refresh', '0', '$599'], ['new', '0', '$999'], ['new', '2', '$1,197'],
    ['refresh', '2', '$797'], ['new', '2', '$1,197'], ['refresh', '0', '$599']];
  for (const [project, count, total] of cases) {
    f.choose(project);
    f.pages(count);
    assert.equal(f.el('one-time-total').textContent, total, `${project} + ${count}`);
    assert.equal(f.el('monthly-total').textContent, '$30/month');
  }
});

test('decoded enquiry carries selection, pages, separate totals and blank prompts', () => {
  const f = fixture();
  f.choose('new');
  f.pages('2');
  const {subject, body} = f.enquiry();
  assert.equal(subject, 'Website quote request: New five-page website');
  for (const line of [
    'Selection: New five-page website ($999 CAD + GST one-time)',
    'Additional pages: 2 ($198 CAD + GST one-time)',
    'One-time total: $1,197 CAD + GST',
    'Monthly hosting and minor updates: $30/month CAD + GST',
  ]) assert.ok(body.split('\r\n').includes(line), line);
  assert.match(body, /Current website URL:\r\n\r\nWhat I want the website to do:\r\n$/);
});

test('every base and extra-page draft keeps totals and monthly fee separate', () => {
  const f = fixture();
  for (const [project, count, total] of [['refresh', '0', '$599'], ['refresh', '2', '$797'], ['new', '0', '$999'], ['new', '2', '$1,197']]) {
    f.choose(project);
    f.pages(count);
    const lines = f.enquiry().body.split('\r\n');
    assert.ok(lines.includes(`One-time total: ${total} CAD + GST`), total);
    assert.ok(lines.includes('Monthly hosting and minor updates: $30/month CAD + GST'));
    assert.doesNotMatch(f.enquiry().body, /payment|deposit|invoice|guarantee|deliver|revision/i);
  }
});

test('invalid counts show an error, withhold totals and recover', () => {
  const f = fixture();
  for (const bad of ['', '-1', '1.5', 'two', '1e3', '99999999999999999999']) {
    f.pages(bad);
    assert.equal(f.el('extra-pages').attrs['aria-invalid'], 'true', JSON.stringify(bad));
    assert.equal(f.el('extra-error').hidden, false);
    assert.equal(f.el('one-time-total').textContent, 'Check page count');
    assert.equal(f.el('one-time-unit').hidden, true);
    assert.equal(f.el('monthly-total').textContent, '$30/month');
    assert.match(f.enquiry().body, /Additional pages: please confirm\r\nOne-time total: please confirm/);
  }
  f.pages('2');
  assert.equal(f.el('extra-pages').attrs['aria-invalid'], 'false');
  assert.equal(f.el('extra-error').hidden, true);
  assert.equal(f.el('one-time-unit').hidden, false);
  assert.equal(f.el('one-time-total').textContent, '$797');
});
