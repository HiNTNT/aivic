(function () {
  'use strict';

  // Add real, provisioned agents here and matching accessible cards in index.html.
  const DEMOS = {
    mila: {name: 'Mila', label: 'Executive Office Receptionist', signed: true, agentId: 'agent_9001m9yd48ynee3r8q6035t8jaa2'},
    donna: {name: 'Donna', label: 'HVAC receptionist', agentId: 'agent_4901m9k74qeffe3bhb62ftvp7ckf'},
    becky: {name: 'Becky', label: 'AiVic receptionist', agentId: 'agent_6601m9faeda0f3pvz6qsg13z9xwa'},
    sean: {name: 'Sean', label: 'A.i. Vic Receptionist', agentId: 'agent_8701m9mak8fxfr6rw82b03gzzghb'},
    santa: {name: 'Santa', label: 'North Pole Hotline', agentId: 'agent_5601m9mbwx92fb4v4f8c3z8p8wv0'},
    harbour: {name: 'Harbour Current Electrical', label: 'Electrical demo', agentId: 'agent_6401m9vyqayxfssvaef3czxavdya'},
    canopy: {name: 'Canopy & Coast Tree Service', label: 'Tree service demo', agentId: 'agent_2301m9vyrw3rfbfsm372cdj4152k'},
    bedrock: {name: 'Bedrock Excavation & Emergency Snow', label: 'Excavation & emergency snow demo', agentId: 'agent_0901m9vysbrbey4symgn14txf9dk'},
    beaconline: {name: 'Beaconline Property Management', label: 'Property management demo', agentId: 'agent_0301m9vzc5dqekbs8s24fpgb905f'},
    tidelane: {name: 'Tidelane Water Restoration', label: 'Water restoration demo', agentId: 'agent_2401m9vzcxdxfqwa8hadcrd5r1hj'},
    southinlet: {name: 'South Inlet Commercial Refrigeration', label: 'Commercial refrigeration demo', agentId: 'agent_9301m9vzdm24f29tbkatz9s7x0g8'},
    riley: {name: 'Mount Washington Alpine Resort — Riley', label: 'Independent resort receptionist demo', agentId: 'agent_2501m9vznhrzeedvm64v55z9e760'},
    alex: {name: 'Alex', label: 'Victoria restaurant receptionist demo', agentId: 'agent_4801m9w0wdr2enwaaq7bhak5qr6c'}
  };
  const WIDGET_SRC = 'https://unpkg.com/@elevenlabs/convai-widget-embed@0.32.0/dist/index.js';
  const TIMEOUT_MS = 15000;
  let generation = 0;
  let current = null;

  // This function runs ONLY inside a disposable browsing context. Keep its
  // source self-contained: srcdoc embeds this exact function, not a second copy.
  function bootstrapPlayer() {
    'use strict';
    const payload = JSON.parse(document.getElementById('demo-payload').textContent);
    const script = document.createElement('script');
    let finished = false;
    const timer = window.setTimeout(function () { finish('timeout'); }, payload.timeout);
    function finish(error) {
      if (finished) return;
      finished = true;
      window.clearTimeout(timer);
      script.onload = script.onerror = null;
      if (error) script.remove();
      window.parent.postMessage({
        type: error ? 'aivic-demo-error' : 'aivic-demo-ready',
        agentId: payload.demo.agentId,
        generation: payload.generation,
        error: error || null
      }, payload.parentOrigin);
    }
    document.body.style.margin = '0';
    script.src = payload.widgetSrc;
    script.async = true;
    script.onload = function () {
      if (finished) return;
      if (!window.customElements || !window.customElements.get('elevenlabs-convai')) { finish('unavailable'); return; }
      const widget = document.createElement('elevenlabs-convai');
      widget.setAttribute('agent-id', payload.demo.agentId);
      widget.setAttribute('override-config', JSON.stringify(payload.config));
      widget.setAttribute('variant', 'full');
      widget.setAttribute('layout', 'page');
      widget.setAttribute('mobile-fullscreen', 'false');
      widget.setAttribute('dismissible', 'false');
      widget.setAttribute('text-contents', JSON.stringify({
        main_label: payload.demo.name + ' · ' + payload.demo.label,
        start_call: 'Start voice demo',
        end_call: 'End voice demo',
        start_chat: 'Type instead'
      }));
      widget.setAttribute('avatar-orb-color-1', '#0e7c6f');
      widget.setAttribute('avatar-orb-color-2', '#f2a65a');
      Object.assign(widget.style, {display: 'block', position: 'relative', inset: 'auto', zIndex: '1', width: '100%', maxWidth: '100%', height: '480px', pointerEvents: 'auto'});
      document.body.appendChild(widget);
      finish();
    };
    script.onerror = function () { finish('load'); };
    document.head.appendChild(script);
  }

  // Only Mila uses authenticated WebSocket sessions. No transcript, audio,
  // or signed URL is written to storage, HTML, analytics or the console.
  async function startMila(selection, controller) {
    const view = selection.view;
    const end = document.getElementById('mila-end');
    const active = () => current === selection && !controller.signal.aborted;
    const finish = (failed) => {
      if (!active()) return;
      selection.phase = 'error';
      dispose(selection);
      view.status.textContent = failed ? 'Mila is unavailable. Check microphone access and try again.' : 'Voice demo ended.';
      view.retry.hidden = !failed;
    };
    end.hidden = false;
    end.onclick = () => finish(false);
    selection.timer = window.setTimeout(() => finish(true), 45000);
    try {
      if (!window.ElevenLabsClient) await new Promise((resolve, reject) => {
        const sdk = document.createElement('script');
        sdk.src = 'https://unpkg.com/@elevenlabs/client@1.42.1/dist/lib.iife.js';
        sdk.crossOrigin = 'anonymous';
        sdk.integrity = 'sha384-Q2MaOXm7xCOwWlsycFhhtExJqObJcf5IeLjx5PeOa4wyiEprK0kcey4p4S7NpEG/';
        sdk.onload = resolve;
        sdk.onerror = reject;
        document.head.appendChild(sdk);
      });
      if (!active()) return;
      const response = await fetch('/mila-session/', {method: 'POST', headers: {'X-Mila-Demo': 'voice'},
        cache: 'no-store', redirect: 'error', signal: controller.signal});
      if (!response.ok) throw new Error();
      const data = await response.json();
      const url = new URL(data.signed_url);
      if (data.agent_id !== view.demo.agentId || url.protocol !== 'wss:' ||
          !['api.us.elevenlabs.io','api.elevenlabs.io'].includes(url.host) ||
          url.pathname !== '/v1/convai/conversation' || !url.search) throw new Error();
      if (!active()) return;
      view.status.textContent = 'Allow microphone access to speak with Mila.';
      const call = await window.ElevenLabsClient.Conversation.startSession({
        signedUrl: data.signed_url, connectionType: 'websocket',
        onDisconnect: () => finish(false), onError: () => finish(true),
        onModeChange: ({mode}) => {
          if (active()) view.status.textContent = mode === 'speaking' ? 'Mila is speaking…' : 'Mila is listening…';
        }
      });
      if (!active()) { await call.endSession(); return; }
      selection.call = call;
      selection.phase = 'ready';
      window.clearTimeout(selection.timer);
      view.status.textContent = 'Connected to Mila. This demo is recorded.';
    } catch (_) { finish(true); }
  }

  window.addEventListener('pagehide', function () {
    if (current && current.view.demo.signed) { dispose(current); current = null; }
  });

  function dispose(selection) {
    if (selection.view.demo.signed) {
      const end = document.getElementById('mila-end');
      end.hidden = true;
      end.onclick = null;
      selection.controller.abort();
      if (selection.call) {
        const call = selection.call;
        selection.call = null;
        call.endSession().catch(() => {});
      }
    }
    window.clearTimeout(selection.timer);
    if (selection.controller) selection.controller.abort();
    // Removing the whole context tears down media AND unresolved SDK starts.
    // The public custom element has no supported startSession/endSession API.
    if (selection.frame) selection.frame.remove();
    selection.view.mount.replaceChildren();
  }

  function fail(selection, reason) {
    if (current !== selection || selection.phase !== 'loading') return;
    dispose(selection);
    selection.phase = 'error';
    selection.view.status.textContent = 'This demo could not load. ' + reason + '. Please retry, or contact AiVic using the link below.';
    selection.view.retry.hidden = false;
  }

  window.addEventListener('message', function (event) {
    const selection = current;
    if (!selection || !selection.frame || selection.phase !== 'loading' || event.source !== selection.frame.contentWindow || event.origin !== window.location.origin) return;
    const data = event.data;
    if (!data || typeof data !== 'object' || Array.isArray(data) || data.agentId !== selection.view.demo.agentId || data.generation !== selection.generation || (data.type !== 'aivic-demo-ready' && data.type !== 'aivic-demo-error')) return;
    if (data.type === 'aivic-demo-error') {
      const reasons = {timeout: 'Voice controls timed out', load: 'Voice controls could not load', unavailable: 'Voice controls unavailable'};
      fail(selection, reasons[data.error] || 'Voice controls unavailable');
    } else {
      window.clearTimeout(selection.timer);
      selection.phase = 'ready';
      selection.view.status.textContent = 'Ready. Tap the phone icon below to start. Allow microphone access when asked, and use End voice demo when you’re finished.';
    }
  });

  async function select(view) {
    if (current && current.view === view && current.phase !== 'error') return;
    if (current) {
      dispose(current);
      current.view.panel.hidden = true;
      current.view.trigger.setAttribute('aria-expanded', 'false');
      current.view.retry.hidden = true;
    }
    const selection = {view: view, generation: ++generation, phase: 'loading', controller: null, frame: null, timer: null};
    current = selection;
    view.panel.hidden = false;
    view.trigger.setAttribute('aria-expanded', 'true');
    view.retry.hidden = true;
    view.status.textContent = 'Loading ' + view.demo.name + '’s voice demo…';
    try {
      if (!window.customElements || !window.AbortController) throw new Error('Browser unsupported');
      const controller = new AbortController();
      selection.controller = controller;
      if (view.demo.signed) return startMila(selection, controller);
      selection.timer = window.setTimeout(function () { fail(selection, 'Demo configuration timed out'); }, TIMEOUT_MS);
      const response = await fetch('https://api.us.elevenlabs.io/v1/convai/agents/' + encodeURIComponent(view.demo.agentId) + '/widget', {signal: controller.signal});
      if (current !== selection || selection.phase !== 'loading' || controller.signal.aborted) return;
      if (!response.ok) throw new Error('Demo configuration unavailable (HTTP ' + response.status + ')');
      const data = await response.json();
      if (current !== selection || selection.phase !== 'loading' || controller.signal.aborted) return;
      if (controller.signal.aborted || !data || data.agent_id !== view.demo.agentId || !data.widget_config || typeof data.widget_config !== 'object' || Array.isArray(data.widget_config)) throw new Error('Invalid demo configuration');
      window.clearTimeout(selection.timer);
      // Preserve all public terms/configuration. Only attribution is overridden.
      const payload = {demo: view.demo, config: Object.assign({}, data.widget_config, {disable_banner: true}), generation: selection.generation, parentOrigin: window.location.origin, widgetSrc: WIDGET_SRC, timeout: TIMEOUT_MS};
      const frame = document.createElement('iframe');
      frame.title = view.demo.name + ' voice demo';
      frame.allow = 'microphone; autoplay';
      Object.assign(frame.style, {display: 'block', width: '100%', height: '480px', border: '0'});
      frame.srcdoc = '<!doctype html><html lang="en"><head><meta charset="utf-8"></head><body>' +
        '<script type="application/json" id="demo-payload">' + JSON.stringify(payload).replace(/</g, '\\u003c') + '</script>' +
        '<script>(' + bootstrapPlayer.toString() + ')();</script></body></html>';
      selection.frame = frame;
      selection.timer = window.setTimeout(function () { fail(selection, 'Voice controls timed out'); }, TIMEOUT_MS + 1000);
      view.mount.replaceChildren(frame);
    } catch (error) {
      const message = error && typeof error.message === 'string' ? error.message : '';
      const reason = /^(Browser unsupported|Invalid demo configuration|Demo configuration unavailable \(HTTP [0-9]{3}\))$/.test(message) ? message : 'Network or configuration error';
      fail(selection, reason);
    }
  }

  document.querySelectorAll('[data-demo-open]').forEach(function (trigger) {
    const key = trigger.getAttribute('data-demo-open');
    const demo = DEMOS[key];
    const panel = document.getElementById(key + '-panel');
    const mount = document.getElementById(key + '-mount');
    const status = document.getElementById(key + '-status');
    const retry = document.querySelector('[data-demo-retry="' + key + '"]');
    if (!demo || !panel || !mount || !status || !retry) return;
    const view = {demo: demo, trigger: trigger, panel: panel, mount: mount, status: status, retry: retry};
    trigger.addEventListener('click', function () {
      select(view);
      panel.scrollIntoView({behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'nearest'});
    });
    retry.addEventListener('click', function () { select(view); });
  });
})();
