#!/usr/bin/env python3
"""AiVic site chrome builder — single source of truth for the shared header,
Explore menu, hub strip, mobile menu and typography layer on every page.

Each page is a self-contained HTML file, so shared chrome is injected between
markers instead of living in an include. Edit the data/CSS/JS in THIS file and
re-run; do not hand-edit anything between AIVIC-CHROME markers in the pages.

    python3 tools/build_chrome.py          # apply to all pages (idempotent)
    python3 tools/build_chrome.py --check  # report only, write nothing

Not deployed: .cpanel.yml copies an explicit file list and tools/ is not in it.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHONE_DISPLAY = "778-403-5597"
PHONE_TEL = "+17784035597"
PHONE_SCHEMA = "+1-778-403-5597"
EMAIL = "sean@aivic.ca"

FONT_LINK = ('<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400..800'
             '&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">')

CHEVRON = ('<svg class="sh-chev" viewBox="0 0 10 6" aria-hidden="true" focusable="false">'
           '<path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>')

ARROW = ('<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">'
         '<path d="M4 12 12 4M5.5 4H12v6.5" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>')

# ---------------------------------------------------------------- navigation data
TOP_NAV = [
    ("/#receptionist", "AI Receptionist"),
    ("/#offer", "Assessment"),
    ("/ai-tools/", "AI Tools"),
    ("/local-ai-guides/", "Local Guides"),
    ("/contact/", "Contact"),
]

EXPLORE = [
    ("/#receptionist", "AI Receptionist"),
    ("/ai-receptionist-demos/", "Receptionist demos"),
    ("/email-admin-assistant/", "Email &amp; Admin Assistant"),
    ("/accountability-coach/", "Accountability Coach"),
    ("/website-refresh/", "Website Refresh"),
    ("/automated-marketing-campaigns/", "Automated Campaigns"),
    ("/packages/", "Packages"),
    ("/missed-call-text-back/", "Missed Call Text Back"),
    ("/ai-website-chat/", "AI Website Chat"),
    ("/google-review-automation/", "Google Review Automation"),
    ("/#how", "How it works"),
    ("/#offer", "The Assessment"),
    ("/ai-tools/", "AI Tools"),
    ("/local-ai-guides/", "Local AI Guides"),
    ("/the-lead-leak/", "The Lead Leak"),
    ("/the-busy-tax/", "The Busy Tax"),
    ("/ai-consultant-victoria-bc/", "AI consulting"),
    ("/ai-implementation-vancouver-island/", "Implementation"),
    ("/#island", "Why AiVic"),
    ("/contact/", "Contact"),
]

MOBILE_NAV = [("/", "Home")] + EXPLORE

# Eight destinations led in the Services group (desktop) and tile grid (phone).
# EXPLORE stays the canonical list (labels defined once, in its order). FEATURED
# picks these hrefs out of EXPLORE; everything else goes to "More from AiVic".
FEATURED_HREFS = (
    "/#receptionist",
    "/email-admin-assistant/",
    "/website-refresh/",
    "/automated-marketing-campaigns/",
    "/packages/",
    "/missed-call-text-back/",
    "/ai-website-chat/",
    "/google-review-automation/",
)
_EXPLORE_BY_HREF = {href: (href, label) for href, label in EXPLORE}
if len(_EXPLORE_BY_HREF) != len(EXPLORE):
    raise RuntimeError("EXPLORE has a duplicate href")
FEATURED = [_EXPLORE_BY_HREF[href] for href in FEATURED_HREFS]  # KeyError if a featured href is missing
MORE_NAV = [item for item in EXPLORE if item[0] not in FEATURED_HREFS]
MOBILE_MORE = [item for item in MOBILE_NAV if item[0] not in FEATURED_HREFS]

HUBS = [
    ("home", "/", "Overview"),
    ("guides", "/ai-tools/", "Guides"),
    ("local", "/local-ai-guides/", "Local"),
    ("services", "/ai-consultant-victoria-bc/", "Services"),
]

SUBS = {
    "guides": [
        ("/ai-tools/", "AI Tools"),
        ("/the-lead-leak/", "The Lead Leak"),
        ("/the-busy-tax/", "The Busy Tax"),
    ],
    "local": [
        ("/local-ai-guides/", "All local guides"),
        ("/ai-automation-victoria-small-business/", "Victoria"),
        ("/ai-for-langford-westshore-businesses/", "Langford & Westshore"),
        ("/ai-readiness-saanich-businesses/", "Saanich"),
        ("/ai-automation-oak-bay-esquimalt-businesses/", "Oak Bay & Esquimalt"),
        ("/ai-tools-sidney-saanich-peninsula-businesses/", "Sidney & Peninsula"),
    ],
    "services": [
        ("/ai-receptionist-demos/", "Receptionist demos"),
        ("/email-admin-assistant/", "Email &amp; Admin Assistant"),
        ("/accountability-coach/", "Accountability Coach"),
        ("/website-refresh/", "Website Refresh"),
        ("/automated-marketing-campaigns/", "Automated Campaigns"),
        ("/packages/", "Packages"),
        ("/missed-call-text-back/", "Missed Call Text Back"),
        ("/ai-website-chat/", "AI Website Chat"),
        ("/google-review-automation/", "Google Review Automation"),
        ("/#offer", "The Assessment"),
        ("/ai-consultant-victoria-bc/", "AI consulting"),
        ("/ai-implementation-vancouver-island/", "Implementation"),
        ("/contact/", "Contact"),
    ],
}

# Homepage second row: Sean-supplied promise copy. Pricing/delivery changes here
# do not automatically change the service cards or commercial terms elsewhere.
PROMISES = [
    ("/#how", "Fast", "ready to deploy in 24hrs or less"),
    ("/#how", "Easy", "We do the work, you see the results."),
    ("/#island", "Local", "Island owned &amp; operated"),
    ("/#receptionist", "Affordable", "AI receptionist: save $300 on setup"),
]

# page -> (hub key, active sub href, active top-nav href)
PAGES = {
    "index.html": ("home", None, None),
    "ai-receptionist-demos/index.html": ("services", "/ai-receptionist-demos/", None),
    "santa-hotline/index.html": ("seasonal", None, None),
    "ai-tools/index.html": ("guides", "/ai-tools/", "/ai-tools/"),
    "the-lead-leak/index.html": ("guides", "/the-lead-leak/", None),
    "the-busy-tax/index.html": ("guides", "/the-busy-tax/", None),
    "local-ai-guides/index.html": ("local", "/local-ai-guides/", "/local-ai-guides/"),
    "ai-automation-victoria-small-business/index.html":
        ("local", "/ai-automation-victoria-small-business/", "/local-ai-guides/"),
    "ai-for-langford-westshore-businesses/index.html":
        ("local", "/ai-for-langford-westshore-businesses/", "/local-ai-guides/"),
    "ai-readiness-saanich-businesses/index.html":
        ("local", "/ai-readiness-saanich-businesses/", "/local-ai-guides/"),
    "ai-automation-oak-bay-esquimalt-businesses/index.html":
        ("local", "/ai-automation-oak-bay-esquimalt-businesses/", "/local-ai-guides/"),
    "ai-tools-sidney-saanich-peninsula-businesses/index.html":
        ("local", "/ai-tools-sidney-saanich-peninsula-businesses/", "/local-ai-guides/"),
    "ai-consultant-victoria-bc/index.html": ("services", "/ai-consultant-victoria-bc/", None),
    "email-admin-assistant/index.html": ("services", "/email-admin-assistant/", None),
    "accountability-coach/index.html": ("services", "/accountability-coach/", None),
    "website-refresh/index.html": ("services", "/website-refresh/", None),
    "automated-marketing-campaigns/index.html": ("services", "/automated-marketing-campaigns/", None),
    "packages/index.html": ("services", "/packages/", None),
    "missed-call-text-back/index.html": ("services", "/missed-call-text-back/", None),
    "ai-website-chat/index.html": ("services", "/ai-website-chat/", None),
    "google-review-automation/index.html": ("services", "/google-review-automation/", None),
    "ai-implementation-vancouver-island/index.html":
        ("services", "/ai-implementation-vancouver-island/", None),
    "contact/index.html": ("services", "/contact/", "/contact/"),
}

# ---------------------------------------------------------------- CSS
CSS = r"""
/* ===== AiVic shared chrome + type layer (generated by tools/build_chrome.py) ===== */
:root{--c-sans:'Manrope',system-ui,-apple-system,'Segoe UI',sans-serif;--c-mono:'Space Mono','Courier New',monospace;--c-night:#071f1d;--c-pine:#123f39;--c-coral-ink:#b83f22}
html{scroll-padding-top:96px}
html.sh-lock{overflow:hidden}
body{font-family:var(--c-sans)}

/* type: Manrope headings, Space Mono labels */
h1,h2,h3{font-family:var(--c-sans);font-weight:760;letter-spacing:-.04em;line-height:1.06}
h3{font-weight:740;letter-spacing:-.022em;line-height:1.2}
.hero h1{font-size:clamp(2rem,4.2vw,3.3rem);max-width:21ch}
.tools-hero .hero h1{max-width:24ch}
.article-hero h1{font-size:clamp(1.9rem,3.9vw,3.05rem);max-width:24ch}
.contact-hero h1{font-size:clamp(2rem,4.2vw,3.2rem)}
h2.title{font-size:clamp(1.7rem,2.95vw,2.5rem)}
.final h2,.cta h2{font-size:clamp(1.8rem,3.3vw,2.7rem)}
.final h2{max-width:20ch}
.prob-card h3,.step h3{font-size:1.08rem}
.rung h3{font-size:1.18rem}
.card h3{font-size:1.2rem}
.guarantee h3{font-size:1.28rem}
.contact-card h3{font-size:1.1rem}
.tool-card h3{font-size:clamp(1.25rem,1.9vw,1.6rem)}
.ps-text{font-size:1.1rem;line-height:1.18;letter-spacing:-.02em}
.winner strong{font-size:1.12rem;line-height:1.18;letter-spacing:-.02em}
.price-tag .amt{letter-spacing:-.05em;font-weight:760}
.island .stat .n{font-size:1.9rem;letter-spacing:-.04em;font-weight:760}
.stat-card .n{font-size:2.2rem;letter-spacing:-.04em;font-weight:760}
.rung .price{font-size:1rem;letter-spacing:-.01em}
.eyebrow,.hero-kicker,.rung .tag,.tool-category,.ps-label,.step .tm{font-family:var(--c-mono);letter-spacing:.1em}
.eyebrow{font-size:.7rem;font-weight:700}
.hero-kicker{font-size:.7rem;font-weight:700;text-transform:uppercase}
.step .tm{font-size:.68rem;letter-spacing:.04em}
.step .num,.tool-rank{font-family:var(--c-mono)}
.tool-rank{font-size:1.05rem}

/* the header no longer overlays the hero, so heroes need less top padding */
.hero{min-height:clamp(480px,70vh,760px)}
.hero-content{padding-top:52px;padding-bottom:72px}
.hero .lead{font-size:clamp(1.02rem,1.35vw,1.16rem);max-width:56ch;margin:1.3rem 0 1.8rem}
.hero-badge{margin-bottom:1.3rem}
/* .hero-content sits on the same element as .wrap and used to zero its side padding,
   leaving hero text flush against the screen edge below ~1170px */
.hero-content.wrap{padding-left:24px;padding-right:24px}
.article-hero{min-height:clamp(420px,58vh,680px)}
.article-hero .hero-content{padding-top:80px;padding-bottom:70px}
.contact-hero{padding:88px 0 80px}

/* homepage "Local AI help" cards (classes existed in markup with no styles) */
.problem-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:1.4rem}
.p-card{display:flex;flex-direction:column;border:1px solid var(--line,#e6ddcd);border-radius:var(--radius,22px);padding:1.9rem;box-shadow:var(--shadow-sm)}
.p-card h3{font-size:1.18rem;margin-bottom:.6rem}
.p-card p{font-size:.98rem;flex:1}
.p-card a{display:inline-block;margin-top:1.1rem}
@media(max-width:820px){.problem-grid{grid-template-columns:1fr}}

/* ---- header ---- */
.site-header{position:sticky;top:0;z-index:60;background:rgba(248,244,236,.95);-webkit-backdrop-filter:saturate(1.2) blur(10px);backdrop-filter:saturate(1.2) blur(10px);border-bottom:1px solid rgba(18,33,29,.14);color:var(--ink,#12211d);font-family:var(--c-sans)}
.sh-inner{position:relative;max-width:1120px;margin:0 auto;padding:0 24px;height:78px;display:flex;align-items:center;gap:1.1rem}
.sh-brand{display:flex;align-items:center;gap:.7rem;font-weight:800;font-size:1.22rem;letter-spacing:-.03em;color:var(--ink,#12211d)}
.sh-tile{display:flex;align-items:center;height:46px}
.sh-tile img{display:block;width:58px;height:auto}
footer .foot-brand img{display:block;width:64px;height:auto;box-sizing:border-box;padding:5px;background:#fff;border-radius:8px}
.sh-nav{display:flex;align-items:stretch;gap:1.1rem;margin-left:auto;height:100%}
.sh-nav>a,.sh-explore>button{position:relative;display:flex;align-items:center;gap:.35rem;height:100%;font:650 .875rem/1 var(--c-sans);color:var(--ink,#12211d);background:none;border:0;padding:0;cursor:pointer;white-space:nowrap}
.sh-nav>a::after,.sh-explore>button::after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:3px;background:var(--coral,#ec6a4b);transform:scaleX(0);transform-origin:left;transition:transform .2s ease}
.sh-nav>a:hover::after,.sh-nav>a.is-active::after,.sh-explore>button:hover::after,.sh-explore>button[aria-expanded="true"]::after{transform:scaleX(1)}
.sh-nav>a.is-active,.sh-explore>button[aria-expanded="true"]{color:var(--c-coral-ink)}
.sh-explore{display:flex;height:100%}
.sh-chev{width:10px;height:6px;color:var(--c-coral-ink);transition:transform .2s ease}
.sh-explore>button[aria-expanded="true"] .sh-chev{transform:rotate(180deg)}
.sh-actions{display:flex;align-items:center;gap:.6rem}
.sh-call,.sh-book{display:inline-flex;align-items:center;gap:.55rem;height:46px;padding:0 .8rem;border-radius:8px;border:1.5px solid var(--deep,#0b2f2c);font:800 .86rem/1 var(--c-sans);white-space:nowrap;transition:background .18s ease,color .18s ease,border-color .18s ease}
.sh-call{color:var(--deep,#0b2f2c)}
.sh-call:hover{background:var(--deep,#0b2f2c);color:#fff}
.sh-book{background:var(--deep,#0b2f2c);color:#fff}
.sh-book svg{width:13px;height:13px;color:var(--amber,#f2a65a)}
.sh-book:hover{background:var(--c-coral-ink);border-color:var(--c-coral-ink)}
.sh-book:hover svg{color:#fff}
.site-header a:focus-visible,.site-header button:focus-visible,.hub a:focus-visible{outline:2px solid var(--coral,#ec6a4b);outline-offset:3px}
.hub a:focus-visible{outline-color:var(--amber,#f2a65a);outline-offset:-3px}

/* ---- explore mega menu ---- */
.sh-mega{max-height:calc(100vh - 90px);max-height:calc(100dvh - 90px);overflow:auto;position:absolute;top:100%;right:24px;width:min(940px,calc(100vw - 48px));display:grid;grid-template-columns:.78fr 1.6fr;gap:26px;padding:26px;background:var(--c-night);color:#fff;border-top:3px solid var(--coral,#ec6a4b);border-radius:0 0 14px 14px;box-shadow:0 30px 60px -24px rgba(4,20,18,.65)}
.sh-mega[hidden],.sh-mobile[hidden]{display:none}
.sh-mega-intro small{display:block;font:700 .64rem/1.5 var(--c-mono);letter-spacing:.14em;text-transform:uppercase;color:var(--amber,#f2a65a)}
.sh-mega-intro strong{display:block;margin:.9rem 0 .7rem;font:760 1.55rem/1.08 var(--c-sans);letter-spacing:-.035em}
.sh-mega-intro p{font-size:.92rem;line-height:1.55;color:rgba(255,255,255,.72)}
.sh-mega-grid{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.1);align-self:start}
.sh-mega-grid a{display:grid;grid-template-columns:1fr auto;grid-template-areas:"n n" "t a";gap:.6rem .8rem;padding:1rem 1.1rem 1.05rem;background:#0b2a27;transition:background .15s ease}
.sh-mega-grid a:hover{background:var(--c-pine)}
.sh-mega-grid small{grid-area:n;font:700 .62rem/1 var(--c-mono);letter-spacing:.08em;color:var(--amber,#f2a65a)}
.sh-mega-grid span{grid-area:t;font:740 .96rem/1.2 var(--c-sans);letter-spacing:-.01em}
.sh-mega-grid svg{grid-area:a;width:14px;height:14px;align-self:center;color:var(--coral,#ec6a4b)}
.sh-mega-groups{display:grid;gap:22px;align-content:start;min-width:0}
.sh-mega-group h2{margin:0 0 .6rem;font:700 .72rem/1.4 var(--c-mono);letter-spacing:.14em;text-transform:uppercase;color:var(--amber,#f2a65a)}
.sh-mega-group:first-child h2{color:var(--coral,#ec6a4b)}
.sh-mega-featured a{grid-template-areas:"t a"}
/* More from AiVic: compact text list, subordinate to the Services tiles */
.sh-mega-more{background:none;border:0;gap:0 22px}
.sh-mega-more a{display:flex;align-items:center;min-height:44px;padding:0 .3rem;background:none;border-bottom:1px solid rgba(255,255,255,.08);color:rgba(255,255,255,.74)}
.sh-mega-more a:hover{color:#fff}
.sh-mega-more span{font:520 .84rem/1.25 var(--c-sans);letter-spacing:-.005em}

/* ---- mobile menu ---- */
.sh-burger{display:none;margin-left:auto;align-items:center;gap:.7rem;height:46px;padding:0 .95rem;border:0;border-radius:8px;background:var(--deep,#0b2f2c);color:#fff;font:800 .82rem/1 var(--c-sans);cursor:pointer}
.sh-burger i{display:block;width:20px;height:2px;margin-top:-6px;background:var(--amber,#f2a65a);box-shadow:0 6px 0 var(--amber,#f2a65a)}
.sh-mobile{position:absolute;top:100%;left:0;right:0;max-height:calc(100vh - 78px);max-height:calc(100dvh - 78px);overflow:auto;padding:18px 24px 30px;background:var(--c-night);color:#fff;border-top:3px solid var(--coral,#ec6a4b)}
.shm-top{display:flex;justify-content:space-between;font:700 .62rem/1 var(--c-mono);letter-spacing:.14em;text-transform:uppercase;color:var(--amber,#f2a65a);padding:.3rem 0 1rem}
.shm-actions{display:grid;gap:10px;margin-bottom:12px}
.shm-actions a{display:flex;align-items:center;justify-content:space-between;gap:1rem;min-height:66px;padding:.8rem 1.1rem;border-radius:10px}
.shm-actions small{display:block;margin-bottom:.3rem;font:700 .6rem/1 var(--c-mono);letter-spacing:.12em;text-transform:uppercase;opacity:.8}
.shm-actions strong{font:800 1.2rem/1.1 var(--c-sans);letter-spacing:-.02em}
.shm-actions svg{width:18px;height:18px;flex:none}
.shm-call{background:#bfe9df;color:var(--deep,#0b2f2c)}
.shm-book{background:var(--coral,#ec6a4b);color:var(--c-night)}
.shm-book small{opacity:1}
.shm-nav a{display:grid;grid-template-columns:2.3rem 1fr auto;align-items:center;min-height:56px;border-top:1px solid rgba(255,255,255,.12)}
.shm-nav small{font:700 .62rem/1 var(--c-mono);color:var(--amber,#f2a65a)}
.shm-nav span{font:740 1.12rem/1.2 var(--c-sans);letter-spacing:-.02em}
.shm-nav svg{width:15px;height:15px;color:var(--coral,#ec6a4b)}
.shm-h{margin:0 0 .5rem;font:700 .64rem/1.4 var(--c-mono);letter-spacing:.14em;text-transform:uppercase;color:var(--amber,#f2a65a)}
.shm-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:16px}
.shm-grid a{display:flex;align-items:center;min-height:52px;padding:.6rem .7rem;border:1px solid rgba(255,255,255,.14);border-radius:10px;background:rgba(255,255,255,.05);font:740 .92rem/1.2 var(--c-sans);letter-spacing:-.01em;color:#fff}
.shm-grid a:hover{background:var(--c-pine)}
.shm-grid a span{text-wrap:balance}
.shm-more{margin-top:6px}

/* ---- hub strip ---- */
.hub{position:relative;z-index:5;font-family:var(--c-sans);color:#fff}
.hub-top{background:var(--c-night)}
.hub-sub{background:var(--c-pine);border-top:1px solid rgba(255,255,255,.08)}
.hub-inner{max-width:1120px;margin:0 auto;padding:0 24px;display:flex;align-items:stretch;overflow-x:auto;scrollbar-width:none}
.hub-inner::-webkit-scrollbar{display:none}
.hub-label{flex:0 0 210px;display:flex;flex-direction:column;justify-content:center;gap:.5rem;padding:1.05rem 1.2rem 1.05rem 0}
.hub-label small{font:700 .6rem/1 var(--c-mono);letter-spacing:.14em;text-transform:uppercase;color:var(--amber,#f2a65a)}
.hub-label strong{font:740 1.02rem/1.15 var(--c-sans);letter-spacing:-.02em}
.hub-tab{flex:1 1 0;min-width:138px;display:grid;grid-template-columns:1fr auto;grid-template-areas:"n n" "t a";align-content:center;gap:.55rem;padding:1.05rem 1.1rem .9rem;border-left:1px solid rgba(255,255,255,.1);border-bottom:3px solid transparent;color:rgba(255,255,255,.72);transition:background .15s ease,color .15s ease}
.hub-tab:last-child{border-right:1px solid rgba(255,255,255,.1)}
.hub-tab small{grid-area:n;font:700 .6rem/1 var(--c-mono);letter-spacing:.06em;color:var(--amber,#f2a65a)}
.hub-tab span{grid-area:t;font:720 .98rem/1.15 var(--c-sans);letter-spacing:-.015em}
.hub-tab svg{grid-area:a;width:14px;height:14px;align-self:center;color:var(--amber,#f2a65a)}
.hub-tab:hover{background:rgba(255,255,255,.05);color:#fff}
.hub-tab.is-active{background:rgba(255,255,255,.08);color:#fff;border-bottom-color:var(--amber,#f2a65a)}
.hub-subtab{flex:1 1 0;min-width:132px;display:flex;flex-direction:column;justify-content:center;gap:.45rem;padding:.85rem 1rem .9rem;border-left:1px solid rgba(255,255,255,.09);color:rgba(255,255,255,.8);transition:background .15s ease,color .15s ease}
.hub-subtab:last-child{border-right:1px solid rgba(255,255,255,.09)}
.hub-subtab small{font:700 .58rem/1 var(--c-mono);letter-spacing:.08em;text-transform:uppercase;color:#a6ddd2}
.hub-subtab span{font:700 .84rem/1.3 var(--c-sans)}
.hub-subtab:hover{background:rgba(255,255,255,.06);color:#fff}
.hub-subtab.is-active{background:rgba(255,255,255,.11);color:#fff}
.hub-promise{flex:1 1 0;min-width:0}
.hub-promise small{text-transform:none}
.hub-promise span{font-weight:600;color:rgba(255,255,255,.9);white-space:normal}
/* services hub only: overflow cue sits below the scrolling row, never over a link */
.hub-cue{display:none;max-width:1120px;margin:0 auto;padding:0 24px 9px;font:700 .6rem/1.3 var(--c-mono);letter-spacing:.08em;text-transform:uppercase;color:#a6ddd2;text-align:right}

/* desktop: every subtab fits the strip, never narrower than its longest word */
@media(min-width:1181px){
  .hub-subtab:not(.hub-promise){min-width:auto;padding-left:.6rem;padding-right:.6rem}
  /* services hub: 13 pages wrap as 7 + 6, no horizontal scroll. Each item grows to fill
     its row, so the second row leaves no empty cell. */
  .hub-inner-services{display:flex;flex-wrap:wrap;overflow:visible}
  .hub-inner-services .hub-subtab{flex:1 1 14%;box-sizing:border-box;min-width:0;min-height:52px;padding-top:.55rem;padding-bottom:.6rem;border-top:1px solid rgba(255,255,255,.09)}
  .hub-inner-services .hub-subtab small{display:none}
  .hub-inner-services .hub-subtab.is-active{box-shadow:inset 0 -3px 0 var(--amber,#f2a65a)}
}
@media(max-width:1180px){
  .sh-nav,.sh-actions{display:none}
  .sh-burger{display:flex}
  .hub-label{flex-basis:168px}
  .hub-cue{display:block}
}
@media(max-width:640px){
  .sh-inner{height:68px;padding:0 18px}
  .sh-tile{height:42px}
  .sh-tile img{width:46px}
  .sh-mobile{max-height:calc(100vh - 68px);max-height:calc(100dvh - 68px);padding:16px 18px 28px}
  .hub-inner{padding:0 18px}
  .hub-label{flex-basis:138px;padding-right:.9rem}
  .hub-label strong{font-size:.92rem}
  .hub-tab{min-width:128px;padding:1rem .9rem .9rem}
  .hub-subtab{min-width:150px}
  .hub-cue{padding-left:18px;padding-right:18px}
  .shm-actions{gap:8px;margin-bottom:10px}
  .shm-actions a{min-height:54px;padding:.55rem .9rem}
  .shm-actions strong{font-size:1.05rem}
  .hub-promise{flex:0 0 220px;min-width:220px}
  .hero-content,.article-hero .hero-content{padding-top:56px;padding-bottom:64px}
  .contact-hero{padding:60px 0 56px}
}
@media(prefers-reduced-motion:reduce){
  .site-header *,.hub *{transition:none!important}
}

/* Winter campaign: photos cropped from AiVic's own creative, never rasterized copy. */
:is(section.hero,section.article-hero,section.contact-hero){
  --photo:url('/ai-consultant-victoria-bc/break.webp');
  background:#032620;position:relative;isolation:isolate;overflow:hidden;color:#fff8ec
}
section.hero:before{display:none}
section.hero:has(.consult-title,.phone-title){min-height:clamp(460px,42vw,620px)}
section.hero:has(.call-link),section.contact-hero,section.hero:has(.consult-title){--photo:url('/ai-consultant-victoria-bc/line.webp')}
:is(section.hero,section.article-hero,section.contact-hero)::after{
  content:"";position:absolute;inset:0 0 0 auto;width:min(57%,940px);z-index:-1;pointer-events:none;
  background:linear-gradient(90deg,#032620,transparent 36%),var(--photo) right bottom/100% auto no-repeat;
}
:is(section.hero,section.article-hero,section.contact-hero)>.wrap{width:100%;box-sizing:border-box;padding-right:min(45vw,510px)}
.hero .hero-actions .btn-primary,.hero>.wrap>.btn-primary{background:#ffb54f;color:#082c24;box-shadow:none;border:none}
.hero .hero-actions .btn-primary:hover,.hero>.wrap>.btn-primary:hover{background:#ffdb99;color:#032620}
.hero .hero-badge,.hero .hero-kicker{color:#ffc26c;background:none;backdrop-filter:none;border:0;padding:0;letter-spacing:.08em;text-transform:uppercase;font:700 .74rem/1.5 var(--c-mono)}
.hero .hero-trust{font-size:.83rem;gap:.4rem 1rem}
@media(max-width:800px){
  :is(section.hero,section.article-hero,section.contact-hero)>.wrap{padding:38px 22px 42vw}
  :is(section.hero,section.article-hero,section.contact-hero)::after{width:100%;background-size:100% auto,87% auto;background-image:linear-gradient(90deg,#032620 13%,transparent 32%),var(--photo);background-position:right bottom}
}
"""

# ---------------------------------------------------------------- JS
JS = r"""
(function(){
  var d=document,hdr=d.querySelector('[data-site-header]');if(!hdr)return;
  var exBtn=hdr.querySelector('[data-explore-toggle]'),mega=hdr.querySelector('[data-explore-menu]');
  var mBtn=hdr.querySelector('[data-mobile-toggle]'),mob=hdr.querySelector('[data-mobile-menu]');
  function set(btn,panel,open){if(!btn||!panel)return;btn.setAttribute('aria-expanded',open?'true':'false');panel.hidden=!open;}
  function closeAll(){set(exBtn,mega,false);set(mBtn,mob,false);if(mBtn)mBtn.setAttribute('aria-label','Open navigation menu');d.documentElement.classList.remove('sh-lock');}
  if(exBtn)exBtn.addEventListener('click',function(){var open=exBtn.getAttribute('aria-expanded')!=='true';closeAll();set(exBtn,mega,open);});
  if(mBtn)mBtn.addEventListener('click',function(){var open=mBtn.getAttribute('aria-expanded')!=='true';closeAll();set(mBtn,mob,open);mBtn.setAttribute('aria-label',open?'Close navigation menu':'Open navigation menu');d.documentElement.classList.toggle('sh-lock',open);});
  d.addEventListener('click',function(e){var t=e.target;if(!hdr.contains(t)){closeAll();return;}if(t.closest&&t.closest('.sh-mega a,.sh-mobile a'))closeAll();});
  d.addEventListener('keydown',function(e){if(e.key!=='Escape')return;var from=[exBtn,mBtn].filter(function(b){return b&&b.getAttribute('aria-expanded')==='true';})[0];closeAll();if(from)from.focus();});
  d.addEventListener('focusin',function(e){if(!hdr.contains(e.target))closeAll();});
  window.addEventListener('resize',function(){if(window.innerWidth>1180&&mBtn&&mBtn.getAttribute('aria-expanded')==='true')closeAll();});
})();
"""


# ---------------------------------------------------------------- HTML builders
def numbered(items, cls=None):
    out = []
    for i, (href, label) in enumerate(items):
        c = f' class="{cls}"' if cls else ""
        out.append(f'<a{c} href="{href}"><small>{i:02d}</small><span>{label}</span>{ARROW}</a>')
    return "\n          ".join(out)


def plain_links(items, arrow=False):
    tail = ARROW if arrow else ""
    return "\n          ".join(f'<a href="{h}"><span>{l}</span>{tail}</a>' for h, l in items)


SEASONAL_CSS = """
.np-header{position:relative;z-index:4;max-width:1240px;margin:0 auto;padding:24px 40px;display:flex;align-items:center;justify-content:space-between;gap:24px;border-bottom:1px solid rgba(238,218,169,.18)}
.np-brand{display:flex;align-items:center;gap:12px;color:#f4ead3;text-decoration:none}
.np-brand img{display:block;width:62px;height:auto;background:#fff;border-radius:8px;padding:5px}
.np-brand span{font:650 .72rem/1.5 'Manrope',sans-serif;letter-spacing:.07em}
.np-nav{display:flex;align-items:center;gap:24px;font:650 .78rem/1.4 'Manrope',sans-serif}
.np-nav a{display:inline-flex;align-items:center;min-height:44px;color:#e8d6ac;text-decoration:none}
.np-nav a:hover{color:#fff9e9;text-decoration:underline;text-underline-offset:5px}
.np-header a:focus-visible{outline:2px solid #e8c46f;outline-offset:5px}
@media(max-width:600px){.np-header{padding:16px 22px;gap:12px;flex-wrap:wrap}.np-nav{gap:20px}.np-brand img{width:48px}.np-nav a{min-height:44px}}
"""


def build_chrome(logo_src, hub, sub, top):
    if hub == "seasonal":
        return f"""<!-- AIVIC-CHROME:START — generated by tools/build_chrome.py; edit there, not here -->
<header class="np-header">
  <a class="np-brand" href="/" aria-label="AiVic home"><img src="{logo_src}" alt="AiVic"><span>A LITTLE HOLIDAY MAGIC<br>BY AIVIC</span></a>
  <nav class="np-nav" aria-label="Holiday page navigation"><a href="/ai-receptionist-demos/">All voice demos ↗</a><a href="/contact/">About AiVic</a></nav>
</header>
<!-- AIVIC-CHROME:END -->"""
    top_links = "\n      ".join(
        f'<a href="{h}"' + (' class="is-active" aria-current="page"' if h == top else "") + f'>{l}</a>'
        for h, l in TOP_NAV)

    tabs = []
    for i, (key, href, label) in enumerate(HUBS):
        active = ' is-active" aria-current="true' if key == hub else ""
        tabs.append(f'<a class="hub-tab{active}" href="{href}"><small>{i:02d}</small><span>{label}</span>{ARROW}</a>')
    tabs = "\n      ".join(tabs)

    sub_cls = " hub-inner-services" if hub == "services" else ""
    cue = ('\n    <p class="hub-cue" aria-hidden="true">More services, swipe &rarr;</p>'
           if hub == "services" else "")
    if hub == "home":
        cells = "\n      ".join(
            f'<a class="hub-subtab hub-promise" href="{h}"><small>{i + 1:02d} - {k}:</small><span>{t}</span></a>'
            for i, (h, k, t) in enumerate(PROMISES))
    else:
        cells = []
        for i, (h, l) in enumerate(SUBS[hub]):
            active = ' is-active" aria-current="page' if h == sub else ""
            cells.append(f'<a class="hub-subtab{active}" href="{h}"><small>{i + 1:02d}</small><span>{l}</span></a>')
        cells = "\n      ".join(cells)

    return f"""<!-- AIVIC-CHROME:START — generated by tools/build_chrome.py; edit there, not here -->
<header class="site-header" data-site-header>
  <div class="sh-inner">
    <a class="sh-brand" href="/" aria-label="AiVic home"><span class="sh-tile"><img src="{logo_src}" alt=""></span><span>AiVic</span></a>
    <nav class="sh-nav" aria-label="Main navigation">
      {top_links}
      <div class="sh-explore">
        <button type="button" aria-expanded="false" aria-controls="sh-mega" data-explore-toggle>Services {CHEVRON}</button>
        <div class="sh-mega" id="sh-mega" data-explore-menu hidden>
          <div class="sh-mega-intro">
            <small>Fast · Easy · Local · Affordable</small>
            <strong>Start where the work piles up.</strong>
            <p>Plain-language AI help for Vancouver Island small businesses. Pick a starting point.</p>
          </div>
          <div class="sh-mega-groups">
            <div class="sh-mega-group">
              <h2 id="sh-mega-services">Services</h2>
              <nav class="sh-mega-grid sh-mega-featured" aria-labelledby="sh-mega-services">
              {plain_links(FEATURED, arrow=True)}
              </nav>
            </div>
            <div class="sh-mega-group">
              <h2 id="sh-mega-more">More from AiVic</h2>
              <nav class="sh-mega-grid sh-mega-more" aria-labelledby="sh-mega-more">
              {plain_links(MORE_NAV)}
              </nav>
            </div>
          </div>
        </div>
      </div>
    </nav>
    <div class="sh-actions">
      <a class="sh-call" href="tel:{PHONE_TEL}">Call {PHONE_DISPLAY}</a>
      <a class="sh-book" href="/#book">Request assessment {ARROW}</a>
    </div>
    <button class="sh-burger" type="button" aria-label="Open navigation menu" aria-expanded="false" aria-controls="sh-mobile" data-mobile-toggle><span>Menu</span><i aria-hidden="true"></i></button>
    <div class="sh-mobile" id="sh-mobile" data-mobile-menu hidden>
      <div class="shm-top"><span>Explore AiVic</span><span>Victoria, BC</span></div>
      <div class="shm-actions">
        <a class="shm-call" href="tel:{PHONE_TEL}"><span><small>Call us</small><strong>{PHONE_DISPLAY}</strong></span></a>
        <a class="shm-book" href="/#book"><span><small>Founding client program</small><strong>Request assessment</strong></span>{ARROW}</a>
      </div>
      <div class="shm-group">
        <h2 class="shm-h" id="shm-services">Services</h2>
        <nav class="shm-grid" aria-labelledby="shm-services">
          {plain_links(FEATURED)}
        </nav>
      </div>
      <div class="shm-more">
        <h2 class="shm-h" id="shm-more">More from AiVic</h2>
        <nav class="shm-nav" aria-labelledby="shm-more">
          {numbered(MOBILE_MORE)}
        </nav>
      </div>
    </div>
  </div>
</header>
<noscript><style>.sh-burger,.sh-explore{{display:none}}@media(max-width:1180px){{.site-header{{position:static}}.sh-inner{{height:auto;flex-wrap:wrap;padding-block:10px}}.sh-nav{{display:flex;flex-wrap:wrap;width:100%;height:auto;margin:0}}.sh-nav>a{{height:auto;min-height:44px}}}}</style></noscript>
<nav class="hub" aria-label="Explore AiVic">
  <div class="hub-top">
    <div class="hub-inner">
      <div class="hub-label"><small>Explore AiVic</small><strong>Small business AI hub</strong></div>
      {tabs}
    </div>
  </div>
  <div class="hub-sub">
    <div class="hub-inner{sub_cls}">
      {cells}
    </div>{cue}
  </div>
</nav>
<!-- AIVIC-CHROME:END -->"""


# ---------------------------------------------------------------- transforms
FONT_SWAPS = [
    ("'Barlow Condensed','IBM Plex Sans'", "'Manrope'"),
    ("'Barlow Condensed',Georgia,serif", "'Manrope',system-ui,sans-serif"),
    ("'Barlow Condensed',serif", "'Manrope',system-ui,sans-serif"),
    ("'Barlow Condensed'", "'Manrope'"),
    ("'IBM Plex Sans'", "'Manrope'"),
    # inline SVG chart labels (the-lead-leak, the-busy-tax)
    ('font-family="Barlow Condensed, serif"', 'font-family="Manrope, sans-serif"'),
    ('font-family="IBM Plex Sans, sans-serif"', 'font-family="Manrope, sans-serif"'),
    # repair of an older font find/replace that had rewritten "Inter" inside real words
    ("IBM Plex Sanscom", "Intercom"),
    ("IBM Plex Sansnal", "Internal"),
]

HEADER_RE = re.compile(
    r"<!-- AIVIC-CHROME:START.*?<!-- AIVIC-CHROME:END -->|<header class=\"nav\">.*?</header>", re.S)
STYLE_RE = re.compile(r"<style id=\"aivic-chrome\">.*?</style>\n?", re.S)
SCRIPT_RE = re.compile(r"<script id=\"aivic-chrome-js\">.*?</script>\n?", re.S)
FONT_LINK_RE = re.compile(r'<link href="https://fonts\.googleapis\.com/css2\?[^"]*" rel="stylesheet">')
BRAND_VERSION = hashlib.sha256((ROOT / 'aivic-icon.png').read_bytes()).hexdigest()[:12]
BRAND_ICON = f'/aivic-icon.png?v={BRAND_VERSION}'
BRAND_LINKS = f'''<link rel="icon" href="/favicon.ico?v={BRAND_VERSION}">
<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png?v={BRAND_VERSION}">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png?v={BRAND_VERSION}">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v={BRAND_VERSION}">
<link rel="manifest" href="/site.webmanifest?v={BRAND_VERSION}">'''
ICON_LINK_RE = re.compile(r'<link rel="(?:icon|apple-touch-icon|manifest)"[^>]*>\n?')
FOOT_MARK_RE = re.compile(r'(<div class="foot-brand"><img src=")[^"]+"')
FOOTER_RE = re.compile(r"<footer>.*?</footer>", re.S)
FOOT_CONTACT_RE = re.compile(
    r'(<a href="mailto:sean@aivic\.ca" class="email-link">sean@aivic\.ca</a>)'
    r'(?: · <a href="tel:\+\d+">[\d -]+</a>)?'
    r'(?: · <a href="/contact/">Contact</a>)?'
    r' · aivic\.ca')
LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def sync_receptionist_offer(html, home):
    """Homepage owns the complete offer. Copy at build time, not after page load."""
    for name, pattern in (
        ('price', r'<aside class="rx-price"[^>]*>.*?</aside>'),
        ('features', r'<ul class="rx-perks">.*?</ul>'),
    ):
        blocks = re.findall(pattern, home, re.S)
        if len(blocks) != 1:
            raise RuntimeError(f'Expected one homepage receptionist {name} block')
        start = f'<!-- receptionist:{name} -->'
        end = f'<!-- /receptionist:{name} -->'
        if html.count(start) != 1 or html.count(end) != 1 or html.index(start) >= html.index(end):
            raise RuntimeError(f'Invalid receptionist {name} markers on demo page')
        html = html[:html.index(start)+len(start)] + '\n' + blocks[0] + '\n' + html[html.index(end):]
    return html


def transform(rel, html):
    notes = []
    hub, sub, top = PAGES[rel]
    if rel == 'ai-receptionist-demos/index.html':
        html = sync_receptionist_offer(html, (ROOT / 'index.html').read_text(encoding='utf-8'))

    html = ICON_LINK_RE.sub('', html)
    html = html.replace('</head>', BRAND_LINKS + '\n</head>')

    # 1. fonts
    html, n = FONT_LINK_RE.subn(lambda m: FONT_LINK, html)
    if n != 1:
        raise RuntimeError(f"{rel}: expected 1 Google Fonts link, found {n}")
    for old, new in FONT_SWAPS:
        html = html.replace(old, new)
    if "Barlow" in html or "IBM Plex" in html:
        notes.append("WARN leftover old font reference")

    # 2. header + hub
    html, n = HEADER_RE.subn(lambda m: build_chrome(BRAND_ICON, hub, sub, top), html, count=1)
    if n != 1:
        raise RuntimeError(f"{rel}: header block not found")

    # 3. style layer (last stylesheet in <head> so it wins on equal specificity)
    html = STYLE_RE.sub("", html)
    if html.count("</head>") != 1:
        raise RuntimeError(f"{rel}: expected exactly one </head>")
    chrome_css = SEASONAL_CSS if hub == "seasonal" else CSS
    html = html.replace("</head>", f'<style id="aivic-chrome">{chrome_css}</style>\n</head>')

    # 4. script
    html = SCRIPT_RE.sub("", html)
    if html.count("</body>") != 1:
        raise RuntimeError(f"{rel}: expected exactly one </body>")
    if hub != "seasonal":
        html = html.replace("</body>", f'<script id="aivic-chrome-js">{JS}</script>\n</body>')

    # 5. footer: phone + contact link on every page
    foot = FOOTER_RE.search(html)
    if not foot:
        raise RuntimeError(f"{rel}: footer not found")
    new_foot, n = FOOT_CONTACT_RE.subn(
        lambda m: (f'{m.group(1)} · <a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a>'
                   f' · <a href="/contact/">Contact</a> · aivic.ca'), foot.group(0))
    if n != 1:
        raise RuntimeError(f"{rel}: footer contact line matched {n} times")
    new_foot, marks = FOOT_MARK_RE.subn(lambda m: m.group(1) + BRAND_ICON + '"', new_foot)
    if marks != (0 if hub == 'seasonal' else 1):
        raise RuntimeError(f'{rel}: unexpected footer logo count: {marks}')
    html = html[:foot.start()] + new_foot + html[foot.end():]

    # 6. structured data: add telephone next to the business email
    if '"telephone"' not in html:
        html, n = re.subn(r'("email"\s*:\s*"sean@aivic\.ca")',
                          lambda m: f'{m.group(1)},\n      "telephone": "{PHONE_SCHEMA}"', html)
        if n:
            notes.append(f"schema telephone x{n}")
    for block in LD_RE.findall(html):
        json.loads(block)  # raises if we broke the JSON-LD

    return html, notes


def main():
    check = "--check" in sys.argv
    found = {str(p.relative_to(ROOT)) for p in ROOT.glob("*/index.html")
             if p.parent.name not in ("tools",)} | {"index.html"}
    missing = found - set(PAGES)
    if missing:
        raise SystemExit(f"Pages not in PAGES map (add them): {sorted(missing)}")
    stale = []
    for rel in PAGES:
        path = ROOT / rel
        before = path.read_text(encoding="utf-8")
        after, notes = transform(rel, before)
        changed = after != before
        if check and changed:
            stale.append(rel)
        if changed and not check:
            path.write_text(after, encoding="utf-8")
        print(f"{'CHANGED ' if changed else 'same    '}{rel}  {' | '.join(notes)}")


    if stale:
        raise SystemExit(f'Run python3 tools/build_chrome.py to update {stale}')


if __name__ == "__main__":
    main()
