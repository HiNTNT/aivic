// Shared by the homepage and receptionist gallery. Use Victoria-local dates with
// explicit UTC offsets. No promotion is armed until both start and terms are set.
(() => {
  const campaign = { start: null, end: null, terms: '' };
  const start = Date.parse(campaign.start);
  const end = campaign.end ? Date.parse(campaign.end) : Infinity;
  if (!Number.isFinite(start) || !(end > start) || !campaign.terms.trim()) return;

  const $ = selector => document.querySelector(selector);
  const hero = $('#christmas-demo-title');
  const art = '/ai-receptionist-demos/boxing-phone.webp';
  const targets = hero ? ['#christmas-demo-title', '.email-extra'] : ['.phone-title', '.phone-title + .lead', '.phone-title ~ .hero-actions .btn-ghost', '#rx-title', '.rx-copy p'];
  const originals = targets.map(selector => [$(selector), $(selector).innerHTML]);
  const originalPhoto = $(hero ? '.dinner-photo' : '.rx-desk').src;
  const originalLabel = $('.rx-offer-label').textContent;
  const originalPrice = $('.rx-price').getAttribute('aria-label');
  const originalLink = hero ? null : $('.phone-title ~ .hero-actions .btn-ghost').href;
  let timer, previous = 'christmas';
  function update() {
    clearTimeout(timer);
    const now = Date.now();
    const state = now < start ? 'christmas' : now < end ? 'boxing' : 'default';
    const next = now < start ? start : end;
    if (next > now && Number.isFinite(next)) timer = setTimeout(update, Math.min(next - now, 2147483647));
    if (previous === state) return;
    for (const [element, markup] of originals) element.innerHTML = markup;
    if (!hero) $('.phone-title ~ .hero-actions .btn-ghost').href = originalLink;
    if (state === 'christmas') {
      delete document.documentElement.dataset.receptionist;
      $(hero ? '.dinner-photo' : '.rx-desk').src = originalPhoto;
      $('.rx-offer-label').textContent = originalLabel;
      $('.rx-price').setAttribute('aria-label', originalPrice);
      previous = state;
      return;
    }
    previous = state;
    const active = state === 'boxing';
    document.documentElement.dataset.receptionist = state;
    $('.rx-offer-label').textContent = active ? 'Boxing Day special' : 'AI receptionist plans';
    $('.rx-price').setAttribute('aria-label', 'AI phone receptionist pricing');
    if (hero) {
      if (!active) hero.textContent = hero.dataset.defaultTitle;
      else {
        const headline = document.createElement('span');
        headline.textContent = 'Calls covered.';
        hero.replaceChildren(headline, ' Inbox included.');
      }
      $('.dinner-photo').src = art;
      if (active) {
        const link = $('.email-extra');
        const free = document.createElement('b');
        free.textContent = 'FREE';
        const more = document.createElement('span');
        more.textContent = 'Ask about the Boxing Day offer →';
        link.replaceChildren('Intuitive email management included ', free, '. ' + campaign.terms, more);
      }
    } else {
      if (active) {
        $('.phone-title').innerHTML = 'Boxing Day<br><span>special.</span>';
        $('.phone-title + .lead').textContent = 'Get FREE email management with your AiVic phone receptionist. ' + campaign.terms;
        $('.phone-title ~ .hero-actions .btn-ghost').href = '#receptionist';
        $('.phone-title ~ .hero-actions .btn-ghost').textContent = 'See the offer ↓';
      }
      $('#rx-title').innerHTML = active ? 'Calls covered. <span>Inbox included.</span>' : 'Your AI <span>receptionist.</span>';
      $('.rx-copy p').textContent = active ? 'Intuitive email management is FREE with your AI receptionist. ' + campaign.terms : 'Answer calls, take messages and follow up while you’re away.';
      $('.rx-desk').src = art;
    }
  }
  window.addEventListener('pageshow', update);
  document.addEventListener('visibilitychange', update);
  update();
})();
