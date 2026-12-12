(function () {
  'use strict';

  // Add real, provisioned agents here and matching accessible cards in index.html.
  const DEMOS = {
    donna: {name: 'Donna', label: 'HVAC receptionist', agentId: 'agent_4901m9k74qeffe3bhb62ftvp7ckf'},
    becky: {name: 'Becky', label: 'AiVic receptionist', agentId: 'agent_6601m9faeda0f3pvz6qsg13z9xwa'},
    sean: {name: 'Sean', label: 'A.i. Vic Receptionist', agentId: 'agent_8701m9mak8fxfr6rw82b03gzzghb'},
    santa: {name: 'Santa', label: 'North Pole Hotline', agentId: 'agent_5601m9mbwx92fb4v4f8c3z8p8wv0'}
  };
  const WIDGET_SRC = 'https://unpkg.com/@elevenlabs/convai-widget-embed@0.32.0/dist/index.js';
  const TIMEOUT_MS = 15000;
  let sdkPromise = null;

  function loadSdk() {
    if (window.customElements.get('elevenlabs-convai')) return Promise.resolve();
    if (sdkPromise) return sdkPromise;
    const pending = new Promise(function (resolve, reject) {
      const script = document.createElement('script');
      let finished = false;
      const timer = window.setTimeout(function () { finish(new Error('Voice controls timed out')); }, TIMEOUT_MS);
      function finish(error) {
        if (finished) return;
        finished = true;
        window.clearTimeout(timer);
        script.onload = script.onerror = null;
        if (error) { script.remove(); reject(error); }
        else resolve();
      }
      script.src = WIDGET_SRC;
      script.async = true;
      script.onload = function () {
        finish(window.customElements.get('elevenlabs-convai') ? null : new Error('Voice controls unavailable'));
      };
      script.onerror = function () { finish(new Error('Voice controls could not load')); };
      document.head.appendChild(script);
    });
    sdkPromise = pending.catch(function (error) { sdkPromise = null; throw error; });
    return sdkPromise;
  }

  document.querySelectorAll('[data-demo-open]').forEach(function (trigger) {
    const key = trigger.getAttribute('data-demo-open');
    const demo = DEMOS[key];
    const panel = document.getElementById(key + '-panel');
    const mount = document.getElementById(key + '-mount');
    const status = document.getElementById(key + '-status');
    const retry = document.querySelector('[data-demo-retry="' + key + '"]');
    if (!demo || !panel || !mount || !status || !retry) return;
    let loading = false;
    let ready = false;

    async function loadDemo() {
      if (loading || ready) return;
      loading = true;
      retry.hidden = true;
      status.textContent = 'Loading ' + demo.name + '’s voice demo…';
      let timer;
      try {
        if (!window.customElements || !window.AbortController) throw new Error('Browser unsupported');
        const controller = new AbortController();
        timer = window.setTimeout(function () { controller.abort(); }, TIMEOUT_MS);
        const response = await fetch('https://api.us.elevenlabs.io/v1/convai/agents/' + encodeURIComponent(demo.agentId) + '/widget', {signal: controller.signal});
        if (!response.ok) throw new Error('Demo configuration unavailable');
        const data = await response.json();
        if (controller.signal.aborted || data.agent_id !== demo.agentId || !data.widget_config || typeof data.widget_config !== 'object' || Array.isArray(data.widget_config)) {
          throw new Error('Invalid demo configuration');
        }
        window.clearTimeout(timer);
        await loadSdk();
        // Preserve each agent's public configuration, especially consent/terms.
        // disable_banner is the widget's supported embed-local attribution setting.
        const config = Object.assign({}, data.widget_config, {disable_banner: true});
        const widget = document.createElement('elevenlabs-convai');
        widget.setAttribute('agent-id', demo.agentId);
        widget.setAttribute('override-config', JSON.stringify(config));
        widget.setAttribute('variant', 'full');
        widget.setAttribute('layout', 'page');
        widget.setAttribute('mobile-fullscreen', 'false');
        widget.setAttribute('dismissible', 'false');
        widget.setAttribute('text-contents', JSON.stringify({
          main_label: demo.name + ' · ' + demo.label,
          start_call: 'Start voice demo',
          end_call: 'End voice demo',
          start_chat: 'Type instead'
        }));
        widget.setAttribute('avatar-orb-color-1', '#0e7c6f');
        widget.setAttribute('avatar-orb-color-2', '#f2a65a');
        mount.replaceChildren(widget);
        ready = true;
        status.textContent = 'Ready. Tap the phone icon below to start. Allow microphone access when asked, and use End voice demo when you’re finished.';
      } catch (error) {
        mount.replaceChildren();
        status.textContent = 'This demo could not load. Please retry, or contact AiVic using the link below.';
        retry.hidden = false;
      } finally {
        window.clearTimeout(timer);
        loading = false;
      }
    }

    trigger.addEventListener('click', function () {
      panel.hidden = false;
      trigger.setAttribute('aria-expanded', 'true');
      loadDemo();
      panel.scrollIntoView({behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'nearest'});
    });
    retry.addEventListener('click', loadDemo);
  });
})();
