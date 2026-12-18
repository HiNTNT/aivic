// Offline browser acceptance: SCRATCH=/abs/existing/dir node tools/check_website_refresh.mjs (Node 26, installed Chrome).
// Serves this repository on loopback only; every other request and DNS lookup is blocked.
import {spawn} from 'node:child_process';
import {createServer} from 'node:http';
import {accessSync, constants, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {extname, isAbsolute, join, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {setTimeout as delay} from 'node:timers/promises';
import assert from 'node:assert/strict';

const ROOT = resolve(fileURLToPath(new URL('..', import.meta.url)));
const REPO = realpathSync(ROOT);
// SCRATCH must be an existing, writable absolute directory outside the repository (symlinks resolved).
// Nothing is created until this passes.
function scratchDirectory(raw) {
  if (raw === undefined || raw.trim() === '') throw Error('SCRATCH is required: set it to an existing, writable directory outside this repository, e.g. SCRATCH=/tmp/website-refresh-check');
  if (!isAbsolute(raw)) throw Error('SCRATCH must be an absolute path: ' + raw);
  let real;
  try { real = realpathSync(raw); } catch { throw Error('SCRATCH does not exist (create it first; this check does not create it): ' + raw); }
  if (!statSync(real).isDirectory()) throw Error('SCRATCH is not a directory: ' + raw);
  try { accessSync(real, constants.W_OK); } catch { throw Error('SCRATCH is not writable: ' + raw); }
  if (real === REPO || real.startsWith(REPO + sep)) throw Error('SCRATCH must be outside the repository: ' + raw + ' resolves to ' + real);
  return real;
}
let SCRATCH;
try { SCRATCH = scratchDirectory(process.env.SCRATCH); } catch (error) { console.error('FAIL:', error.message); process.exit(1); }
const SHOTS = join(SCRATCH, 'shots');
const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const WIDTHS = [320, 390, 768, 1024, 1180, 1181, 1440];
const PAGE = 'website-refresh/';
const TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ico': 'image/x-icon',
  '.webmanifest': 'application/manifest+json', '.json': 'application/json', '.mp3': 'audio/mpeg', '.mp4': 'video/mp4'};

assert(existsSync(CHROME), 'Chrome not found: ' + CHROME);
mkdirSync(SHOTS, {recursive: true});
let profile = '';
const missing = [], errors = [], blocked = new Set();
let browser, ws, server, base = '';
// Removes only this run's own unique profile directory.
const removeProfile = () => {
  if (!profile) return;
  try { rmSync(profile, {recursive: true, force: true, maxRetries: 5}); }
  catch (error) { console.error('WARN: could not remove temporary profile ' + profile + ': ' + error.message); process.exitCode = 1; }
  profile = '';
};

const watchdog = setTimeout(() => { console.error('FAIL: watchdog timeout'); browser?.kill('SIGKILL'); removeProfile(); process.exit(1); }, 240000);
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => { browser?.kill('SIGKILL'); removeProfile(); process.exit(1); });

async function until(test, message) {
  for (let i = 0; i < 100; i++) { if (await test()) return; await delay(50); }
  throw Error('Timed out: ' + message);
}

try {
  server = createServer((req, res) => {
    let file = resolve(ROOT, '.' + decodeURIComponent(new URL(req.url, 'http://127.0.0.1').pathname));
    const inside = file === ROOT || file.startsWith(ROOT + sep);
    if (inside && existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
    if (!inside || !existsSync(file)) { missing.push(req.url); res.writeHead(404).end(); return; }
    res.writeHead(200, {'Content-Type': TYPES[extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store'});
    res.end(readFileSync(file));
  });
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  base = `http://127.0.0.1:${server.address().port}/`;

  profile = mkdtempSync(join(SCRATCH, 'profile-'));
  browser = spawn(CHROME, ['--headless', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
    '--disable-background-networking', '--disable-component-update', '--disable-sync', '--disable-default-apps',
    '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
    '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], {stdio: ['ignore', 'ignore', 'pipe']});
  let launchError = null, stderrTail = '';
  browser.on('error', error => { launchError = error; errors.push(String(error)); });
  browser.stderr.on('data', chunk => { stderrTail = (stderrTail + chunk).slice(-2000); });
  // Startup gets 20 seconds in total; launch failures and early exits are reported as soon as they happen.
  const startupDeadline = Date.now() + 20000;
  const failStart = detail => new Error(`${detail}. CHROME=${CHROME}. Last Chrome stderr: ${stderrTail.trim().slice(-800) || '(none)'}. Check that CHROME is an installed, runnable Chrome executable.`);
  const checkChrome = () => {
    if (launchError) throw failStart('Chrome failed to launch: ' + launchError.message);
    if (browser.exitCode !== null || browser.signalCode !== null) throw failStart(`Chrome exited before DevTools was ready (exit code ${browser.exitCode}, signal ${browser.signalCode})`);
  };
  const portFile = join(profile, 'DevToolsActivePort');
  while (!(existsSync(portFile) && readFileSync(portFile, 'utf8').includes('\n'))) {
    checkChrome();
    if (Date.now() > startupDeadline) throw failStart('Chrome did not open DevTools within 20 seconds');
    await delay(50);
  }
  const port = readFileSync(portFile, 'utf8').split('\n')[0];
  let target;
  while (!(target = await fetch(`http://127.0.0.1:${port}/json/list`).then(r => r.json()).then(list => list.find(t => t.type === 'page')).catch(() => undefined))) {
    checkChrome();
    if (Date.now() > startupDeadline) throw failStart('Chrome did not expose a page target within 20 seconds');
    await delay(50);
  }
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((done, fail) => { ws.onopen = done; ws.onerror = fail; });

  const pending = new Map();
  let serial = 0;
  const send = (method, params = {}) => new Promise((done, fail) => {
    const id = ++serial;
    const timer = setTimeout(() => fail(Error('CDP timeout: ' + method)), 15000);
    pending.set(id, message => { clearTimeout(timer); message.error ? fail(Error(method + ': ' + message.error.message)) : done(message.result); });
    ws.send(JSON.stringify({id, method, params}));
  });
  const local = url => url.startsWith(base) || url.startsWith('data:') || url.startsWith('about:') || url.startsWith('blob:');
  ws.onmessage = ({data}) => {
    const {id, method, params, ...rest} = JSON.parse(data);
    if (id) { pending.get(id)?.({...rest}); pending.delete(id); return; }
    if (method === 'Fetch.requestPaused') {
      const url = params.request.url, ok = local(url);
      if (!ok) blocked.add(url);
      send(ok ? 'Fetch.continueRequest' : 'Fetch.failRequest',
        ok ? {requestId: params.requestId} : {requestId: params.requestId, errorReason: 'BlockedByClient'}).catch(() => {});
    }
    if (method === 'Runtime.exceptionThrown') errors.push(params.exceptionDetails.exception?.description || params.exceptionDetails.text);
    if (method === 'Runtime.consoleAPICalled' && params.type === 'error') errors.push('console: ' + params.args.map(a => a.value ?? a.description).join(' '));
    if (method === 'Log.entryAdded' && params.entry.level === 'error' && (params.entry.source !== 'network' || params.entry.url?.startsWith(base))) errors.push('log: ' + params.entry.text + ' ' + (params.entry.url || ''));
  };

  for (const domain of ['Runtime', 'Page', 'Log']) await send(domain + '.enable');
  await send('Fetch.enable', {patterns: [{urlPattern: '*'}]});
  // Belt and braces: mail and phone links can never be activated.
  await send('Page.addScriptToEvaluateOnNewDocument', {source:
    `addEventListener('click',e=>{if(e.target.closest?.('a[href^="mailto:"],a[href^="tel:"]'))e.preventDefault()},true)`});

  const js = async expression => {
    const r = await send('Runtime.evaluate', {expression, returnByValue: true});
    if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  const wait = expression => until(() => js(expression).catch(() => false), expression);
  let width = 1440;
  const size = async w => {
    width = w;
    await send('Emulation.setDeviceMetricsOverride', {width: w, height: w < 768 ? 844 : 900, deviceScaleFactor: 1, mobile: w < 768});
    await delay(80);
  };
  const arrived = path => wait(`location.href===${JSON.stringify(base + path)}&&document.readyState==='complete'`);
  const nav = async path => {
    await send('Page.navigate', {url: 'about:blank'}); await wait(`location.href==='about:blank'`);
    await send('Page.navigate', {url: base + path}); await arrived(path);
  };
  const q = selector => `document.querySelector(${JSON.stringify(selector)})`;
  const visible = selector => js(`(()=>{const e=${q(selector)};return !!e&&e.getClientRects().length>0&&getComputedStyle(e).visibility!=='hidden'})()`);
  // Real pointer click that also proves nothing covers the control.
  const click = async selector => {
    await wait(`!!${q(selector)}&&${q(selector)}.getClientRects().length>0`);
    await js(`${q(selector)}.scrollIntoView({block:'center',inline:'center',behavior:'instant'})`);
    await delay(80);
    const p = await js(`(()=>{const e=${q(selector)},r=e.getClientRects()[0],x=r.left+Math.min(r.width/2,40),y=r.top+r.height/2,h=document.elementFromPoint(x,y);return {x,y,hit:!!h&&(e===h||e.contains(h)||!!e.closest('label')?.contains(h))}})()`);
    assert(p.hit, `${selector} is covered or off screen at ${width}px`);
    for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', {type, x: p.x, y: p.y, button: 'left', clickCount: 1});
    await delay(60);
  };
  const KEYS = {Tab: 9, Enter: 13, Escape: 27, Backspace: 8, ArrowDown: 40};
  const key = async name => {
    const common = {key: name, code: name, windowsVirtualKeyCode: KEYS[name]};
    await send('Input.dispatchKeyEvent', {type: 'keyDown', ...common, ...(name === 'Enter' ? {text: '\r'} : {})});
    await send('Input.dispatchKeyEvent', {type: 'keyUp', ...common});
    await delay(40);
  };
  const shot = async (name, full = false) => {
    await delay(150);
    const params = {format: 'png'};
    if (full) {
      const {cssContentSize: c} = await send('Page.getLayoutMetrics');
      Object.assign(params, {captureBeyondViewport: true, clip: {x: 0, y: 0, width, height: Math.ceil(c.height), scale: 1}});
    }
    writeFileSync(join(SHOTS, name + '.png'), Buffer.from((await send('Page.captureScreenshot', params)).data, 'base64'));
  };
  const CONTROLS = '.wr-price,.wr-amount,.wr-monthly,.wr-option,.wr-phone,.wr-new,.wr-old,.wr-art,.wr-fake,.wr-fake-call,.wr-ledger,.wr-button,.wr-choice,#extra-pages,.wr-spot li,.wr-spot-link,.sh-burger,.sh-actions a,.sh-nav>a';
  const fit = async label => {
    const problems = await js(`(()=>{const w=${width},out=[],root=document.documentElement;
      if(root.scrollWidth>w)out.push('page scrolls sideways: '+root.scrollWidth);
      for(const e of document.querySelectorAll(${JSON.stringify(CONTROLS)})){
        if(!e.getClientRects().length)continue;const r=e.getBoundingClientRect(),n=e.className.baseVal??e.className;
        if(r.left<-1||r.right>w+1)out.push('off screen '+e.tagName+' '+n);
        if(e.matches('.wr-price,.wr-phone,.wr-ledger,.wr-button,.wr-choice')&&(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1))out.push('clipped '+n)}
      const h=document.querySelector('.sh-inner');if(h&&h.scrollWidth>h.clientWidth+1)out.push('header overflow');
      const strip=document.querySelector('.hub-sub .hub-inner');
      if(w>1180&&strip){const s=strip.getBoundingClientRect();
        if(strip.scrollWidth>strip.clientWidth+1)out.push('subnav overflow '+strip.scrollWidth);
        for(const tab of strip.querySelectorAll('.hub-subtab')){const t=tab.getBoundingClientRect();
          if(t.left<s.left-1||t.right>s.right+1)out.push('subnav clipped '+tab.textContent);
          for(const label of tab.querySelectorAll('small,span')){const range=document.createRange();range.selectNodeContents(label);
            if([...range.getClientRects()].some(r=>r.left<t.left-1||r.right>t.right+1||r.top<t.top-1||r.bottom>t.bottom+1))out.push('label spills '+label.textContent)}}}
      return out})()`);
    assert.deepEqual(problems, [], `${label} at ${width}px`);
  };
  const openMenu = async () => {
    const toggle = width > 1180 ? '[data-explore-toggle]' : '[data-mobile-toggle]';
    await click(toggle);
    await wait(`${q(toggle)}.getAttribute('aria-expanded')==='true'`);
    return width > 1180 ? '#sh-mega' : '#sh-mobile';
  };

  // Layout and header breakpoint on every target width.
  for (const w of WIDTHS) {
    await size(w);
    for (const path of ['', PAGE, 'contact/', 'ai-consultant-victoria-bc/']) {
      await nav(path); await fit('/' + path);
      assert.equal(await visible('[data-mobile-toggle]'), w <= 1180, 'burger at ' + w);
      assert.equal(await visible('.sh-nav'), w > 1180, 'desktop nav at ' + w);
      if (path === PAGE) await shot('refresh-' + w, true);
      if (path === '') { await js(`document.querySelector('.wr-spot').scrollIntoView({behavior:'instant'})`); await fit('homepage feature'); await shot('home-feature-' + w); }
    }
  }
  console.log('PASS: layout, clipping and header breakpoint at ' + WIDTHS.join(', '));

  // Real navigation from each entry point, plus on-page anchors.
  for (const w of [1440, 1181, 1180, 390, 320]) {
    await size(w);
    await nav(''); await click('.wr-spot-link'); await arrived(PAGE);
    await nav(''); let menu = await openMenu(); await fit('open menu'); if (w === 1440 || w === 390) await shot('menu-' + w);
    await click(`${menu} a[href="/${PAGE}"]`); await arrived(PAGE);
    await nav('contact/'); await click(`main a[href="/${PAGE}"], body > section a[href="/${PAGE}"], p > a[href="/${PAGE}"]`); await arrived(PAGE);
    await nav('ai-consultant-victoria-bc/'); await click(`.hub-subtab[href="/${PAGE}"]`); await arrived(PAGE);
    menu = await openMenu(); await click(`${menu} a[href="/contact/"]`); await arrived('contact/');
    for (const id of ['estimate', 'compare']) {
      await nav(PAGE); await click(`main a[href="#${id}"]`);
      await wait(`location.hash==='#${id}'&&(()=>{const t=document.getElementById('${id}').getBoundingClientRect().top;return t>-2&&t<140})()`);
    }
  }
  console.log('PASS: homepage, menus, Contact, Services and anchor navigation');

  // Keyboard: skip link, visible focus on every tab stop, Escape restores focus.
  for (const w of [1440, 390]) {
    await size(w); await nav(PAGE); await key('Tab');
    assert(await js(`document.activeElement.matches('.skip')&&document.activeElement.getBoundingClientRect().top>=0`), 'skip link first and visible');
    await shot('skip-' + w);
    await key('Enter'); await wait(`document.activeElement.id==='main'`);
    await nav(PAGE);
    let stops = 0;
    for (; stops < 90; stops++) {
      await key('Tab');
      const state = await js(`(()=>{const e=document.activeElement;if(!e||e===document.body||e.dataset.seen)return null;e.dataset.seen='1';const s=getComputedStyle(e),r=e.getBoundingClientRect();
        return {name:e.tagName+' '+(e.id||e.getAttribute('href')||e.className),ring:s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>0,seen:r.width>0&&r.bottom>0&&r.top<innerHeight}})()`);
      if (!state) break;
      assert(state.ring && state.seen, `focus not visible at ${w}px: ${state.name}`);
    }
    assert(stops > 10 && stops < 90, 'unexpected tab stop count ' + stops);

    await nav(PAGE);
    const toggle = w > 1180 ? '[data-explore-toggle]' : '[data-mobile-toggle]';
    const panel = w > 1180 ? '#sh-mega' : '#sh-mobile';
    await js(`${q(toggle)}.focus()`); await key('Enter'); await wait(`!${q(panel)}.hidden`);
    await key('Tab'); assert(await js(`${q(panel)}.contains(document.activeElement)`), 'Tab enters menu');
    await key('Escape');
    assert(await js(`${q(panel)}.hidden&&document.activeElement===${q(toggle)}`), 'Escape closes menu and restores focus');
  }
  await size(390); await nav(PAGE); await openMenu(); await size(1440);
  await wait(`document.querySelector('#sh-mobile').hidden&&!document.documentElement.classList.contains('sh-lock')`);
  console.log('PASS: skip link, focus visibility, Escape restoration, resize');

  // Estimator, drafts, invalid input and recovery.
  const result = () => js(`(()=>{const u=new URL(document.getElementById('quote-link').href);return {
    total:document.getElementById('one-time-total').textContent,monthly:document.getElementById('monthly-total').textContent,
    body:u.searchParams.get('body'),to:u.protocol+u.pathname}})()`);
  const enter = async value => {
    await click('#extra-pages'); await js(`document.getElementById('extra-pages').select()`); await key('Backspace');
    if (value) await send('Input.insertText', {text: value});
    await delay(60);
  };
  for (const w of [1440, 320]) {
    await size(w); await nav(PAGE);
    for (const [project, extra, total] of [['refresh', '0', '$599'], ['refresh', '2', '$797'], ['new', '2', '$1,197'], ['new', '0', '$999']]) {
      await click('#project-' + project); await enter(extra);
      const r = await result();
      assert.deepEqual([r.total, r.monthly, r.to], [total, '$30/month', 'mailto:sean@aivic.ca']);
      for (const text of [`Additional pages: ${extra} (`, `One-time total: ${total} CAD + GST`, '$30/month CAD + GST', 'Current website URL:', 'What I want the website to do:']) assert(r.body.includes(text), text);
      await fit(`estimator ${project}+${extra}`);
    }
    for (const bad of ['-1', '1.5', '']) {
      await enter(bad);
      assert(await visible('#extra-error'), 'error for ' + JSON.stringify(bad));
      assert.equal(await js(`document.getElementById('extra-pages').getAttribute('aria-invalid')`), 'true');
      assert.equal((await result()).total, 'Check page count');
      await fit('invalid input');
    }
    await shot('estimator-error-' + w);
    await enter('2');
    assert(!await visible('#extra-error'));
    assert.equal((await result()).total, '$1,197');
    await shot('estimator-' + w);
  }
  await click('#project-refresh'); await js(`document.getElementById('project-refresh').focus()`); await key('ArrowDown');
  assert.equal((await result()).total, '$1,197', 'keyboard selects the new website option');
  console.log('PASS: estimator totals, drafts, errors, recovery, keyboard choice');

  // Destinations are inspected, never activated. Mockups are inert.
  assert.deepEqual(await js(`[...new Set([...document.querySelectorAll('a[href^="tel:"]')].map(a=>a.getAttribute('href')))]`), ['tel:+17784035597']);
  assert(await js(`[...document.querySelectorAll('a[href^="mailto:"]')].every(a=>new URL(a.href).pathname==='sean@aivic.ca')`));
  assert.equal(await js(`document.querySelectorAll('.wr-phones :is(a,button,input,[tabindex],[onclick])').length`), 0);
  await click('.wr-fake-call'); assert.equal(await js('location.pathname'), '/' + PAGE);
  console.log('PASS: email and telephone destinations; inert fictional mockups');

  // No JavaScript: prices, enquiry link and navigation stay usable.
  await send('Emulation.setScriptExecutionDisabled', {value: true});
  for (const w of [320, 390, 1024, 1440]) {
    await size(w); await nav(PAGE); await fit('no-JS');
    for (const hidden of ['#estimator', '#totals', '[data-mobile-toggle]', '[data-explore-toggle]']) assert(!await visible(hidden), 'no-JS should hide ' + hidden);
    for (const shown of ['#quote-link', 'noscript p', '.sh-nav a[href="/contact/"]', `.hub-subtab[href="/${PAGE}"]`]) assert(await visible(shown), 'no-JS should show ' + shown);
    await shot('nojs-' + w, true);
    await click('.sh-nav a[href="/contact/"]'); await arrived('contact/');
  }
  await send('Emulation.setScriptExecutionDisabled', {value: false});
  console.log('PASS: no-JavaScript fallback');

  assert.deepEqual(errors, [], 'runtime errors');
  assert.deepEqual(missing.filter(u => !u.startsWith('/favicon')), [], 'missing local files');
  console.log(`PASS: no runtime errors. Blocked external requests: ${blocked.size}. Screenshots: ${SHOTS}`);
} catch (error) {
  console.error('FAIL:', error.message);
  if (errors.length) console.error('Page errors:', errors);
  process.exitCode = 1;
} finally {
  clearTimeout(watchdog);
  ws?.close();
  if (browser && browser.exitCode === null && browser.signalCode === null) {
    const exited = new Promise(done => browser.once('exit', done));
    browser.kill();
    const force = setTimeout(() => browser.kill('SIGKILL'), 3000);
    let stop;
    const bound = new Promise(done => { stop = setTimeout(done, 8000); });
    await Promise.race([exited, bound]);
    clearTimeout(force); clearTimeout(stop);
    if (browser.exitCode === null && browser.signalCode === null) console.error('WARN: Chrome did not report exit within 8 seconds; its profile may remain.');
  }
  server?.closeAllConnections(); server?.close();
  removeProfile();
}
