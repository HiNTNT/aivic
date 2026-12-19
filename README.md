# AiVic Static Site

Static deploy source for https://aivic.ca/.

## cPanel Git Version Control setup

1. Create/connect this repository in cPanel **Git Version Control**.
2. Repository path should be outside the live document root when possible, e.g.:
   `/home/hwvucjaext/repositories/aivic-static-site`
3. Branch: `main`.
4. Deployment uses `.cpanel.yml` to copy files into:
   `/home/hwvucjaext/aivic.ca/`
5. After pulling in cPanel, click **Deploy HEAD Commit**.
6. Verify:
   - https://aivic.ca/
   - https://aivic.ca/ai-tools/
   - https://aivic.ca/sitemap.xml

## Local source

This repo contains only deployable static files, not the full SeanOS folder.

## AI receptionist demo selection

- Route: `/ai-receptionist-demos/`, prominently linked from the homepage receptionist section and shared Explore navigation.
- Real agents: Donna (HVAC, Westshore HVAC demo), `agent_4901m9k74qeffe3bhb62ftvp7ckf`; Becky (general business, AiVic), `agent_6601m9faeda0f3pvz6qsg13z9xwa`; Sean (A.i. Vic Receptionist), `agent_8701m9mak8fxfr6rw82b03gzzghb`; Santa’s North Pole Hotline (seasonal), `agent_5601m9mbwx92fb4v4f8c3z8p8wv0`. Each has an independent card and retry controls. The selected public widget runs inside a disposable iframe; switching demos destroys the previous browsing context, including an in-progress connection. The same pinned SDK is loaded lazily inside each selected frame and can be reused by the browser cache.
- Holiday gallery order: Santa, Alex, Riley, Donna, Tidelane, Beaconline, Harbour Current, South Inlet, Canopy & Coast, Bedrock, Becky, Sean. The homepage carousel is independent.
- Additional interactive demos (agent reference, not display order):
  1. Harbour Current Electrical — `agent_6401m9vyqayxfssvaef3czxavdya`.
  2. Canopy & Coast Tree Service — `agent_2301m9vyrw3rfbfsm372cdj4152k`.
  3. Bedrock Excavation & Emergency Snow — `agent_0901m9vysbrbey4symgn14txf9dk`.
  4. Beaconline Property Management — `agent_0301m9vzc5dqekbs8s24fpgb905f`.
  5. Tidelane Water Restoration — `agent_2401m9vzcxdxfqwa8hadcrd5r1hj`.
  6. South Inlet Commercial Refrigeration — `agent_9301m9vzdm24f29tbkatz9s7x0g8`.
  7. Mount Washington Alpine Resort — Riley — `agent_2501m9vznhrzeedvm64v55z9e760`.
  8. Cactus Club Cafe — Victoria Receptionist (Alex) — `agent_4801m9w0wdr2enwaaq7bhak5qr6c`. Independent aivic.ca demo; reservation requests remain unconfirmed until the restaurant or its official booking system confirms them. Secondary phone link: `tel:+17785611181`.
- The guide now includes five steps: Pick a receptionist → Allow your microphone → Have a conversation → Call AiVic → Phone agent LIVE in 24hrs. Call AiVic links to the authoritative AiVic business number, not the Cactus demo number.
- Trade cards explicitly state that they cannot book or dispatch a real crew. Riley is an independent demo, not affiliated with Mount Washington Alpine Resort; the sample line is visible before opening each player.
- Santa's current public greeting is Buddy the elf asking for a parent or guardian. The card states that accurately, asks for adult supervision and fictional details, and preserves the agent's recording/third-party processing consent. Do not remove consent terms while disabling promotional attribution.
- `ai-receptionist-demos/demos.js` maps the agents. Add a matching accessible card in the page when adding a genuinely provisioned agent; do not advertise nonexistent demos.
- The page must reference `./demos.js?v=<first 12 hex characters of the script's SHA-256>`. Update that query value whenever the script changes: hosting caches JavaScript for seven days, and an unversioned URL can leave a new agent card without a click handler for returning visitors. `test_demo_script_url_tracks_its_content_hash` enforces a matching version. Do not verify deployments only with the browser cache disabled; also test a normal cached visit.
- The pinned widget SDK loads only after a visitor opens a demo. Its public configuration is fetched on demand; all existing terms are retained and the supported embed-local `disable_banner: true` setting removes provider attribution. No API keys or remote agent settings are changed.
- A card opens the voice controls; the visitor starts the conversation separately. Only one player can be open at once; opening a different card closes the previous player. This is a simulation, not real appointment scheduling or emergency dispatch.
- Offline checks: `python3 -m unittest discover -s tools -p 'test_*.py' -v` and `node --test tools/test_demos.cjs`. Node tests simulate the DOM and remote load failures; they do not prove voice conversation quality.
- Regenerate chrome with `python3 tools/build_chrome.py`, run it again to verify idempotence, then `git diff --check`. Browser-check desktop and mobile, including rendered shadow-root attribution and blocked-CDN retry. Opening controls does not start a billed conversation; obtain approval for an actual call test.
- Local preview: `python3 -m http.server 8766 --bind 127.0.0.1`. The demos folder is included in `.cpanel.yml` and sitemap, but local changes are not a deployment. GitHub push requires approval, followed by cPanel Update from Remote and Deploy HEAD Commit.

## Website Refresh page

- Route: `/website-refresh/`, featured on the homepage after the Santa section (homepage order: hero → `#receptionist` → `#email-admin` → Santa → `#website-refresh` → platforms → `#automated-campaigns` → `#service-packages` → `#coach-intro` → remaining sections), and linked from Contact, Explore and the Services hub.
- Pricing (CAD + GST): refresh $599 one-time or new five-page website $999 one-time; additional pages $99 each one-time; required $30/month hosting and minor updates. Prices appear in the page, its `website-refresh-estimator` script, the page description and the homepage feature, so update all of them together with the tests.
- The estimator runs in the browser and only prepares a `mailto:` draft. Without JavaScript the page shows the prices and a generic enquiry link.
- The before/after phone screens show a fictional business, not a client or a measured result.
- The homepage and `/website-refresh/#demos` share `website-refresh/collage.css` and the full, uncropped `island-websites.webp`. The five links are positioned over that exact composition. Check both pages if you change the artwork.
- The five example businesses under `website-refresh/demos/` each have five static pages. Edit `tools/build_island_demos.py`, regenerate with `python3 tools/build_island_demos.py`, then verify with `python3 tools/build_island_demos.py --check`. Preserve the `images/` directory. The pages are marked noindex and the selectors calculate examples locally without submitting anything.
- Five other service pages share `/service-art.css`. Each links its own `service-preview.webp` to its interactive demo or package comparison. Deploy the shared stylesheet with the page folders.
- Without JavaScript the header shows its main links instead of the Explore and Menu buttons.
- Checks (after `python3 tools/build_chrome.py`): `python3 -m unittest discover -s tools -p 'test_*.py'` and `node --test tools/test_website_refresh.cjs`.
- Browser check: `mkdir -p /tmp/website-refresh-check && SCRATCH=/tmp/website-refresh-check node tools/check_website_refresh.mjs` (Node 26 and installed Chrome). `SCRATCH` is required: an existing, writable absolute directory outside the repository, where `shots/` and a temporary browser profile are written. The check does not create it. Optional `CHROME` overrides the Chrome executable. Loopback only, external requests blocked, so screenshots use fallback fonts.

## Automated Marketing Campaigns page

- Route: `/automated-marketing-campaigns/`, listed in Explore and the Services hub after Website Refresh (via `tools/build_chrome.py`).
- Quote-based: the page gives no prices.
- The demo is fictional, runs offline, and sends nothing.
- Tests: `python3 -m unittest discover -s tools -p 'test_amc_page.py'` and `node --test tools/test_amc_page.cjs`.

## Packages page

- Route: `/packages/`, listed in Explore and the Services hub after Automated Campaigns (via `tools/build_chrome.py`), and featured on the homepage in `#service-packages` after the Automated Campaigns section.
- Enquiry only (CAD + GST): Starter $149/mo + $199 setup; Front Desk $399/mo + $299 setup; Business Assistant $599/mo + $499 setup. Prices appear in the page, the homepage section and the page's Related services links, so update them together with the tests.
- Makes no performance promises. Copy is plain local text; the page's enquiry link opens a draft only.
- Integration check: `python3 -B -m unittest discover -s tools -p 'test_packages_integration.py'`, plus `python3 -B -m unittest discover -s tools -p 'test_packages*.py'` and `node --test tools/test_packages_page.cjs`.

## Dedicated Santa hotline page

- Route: `/santa-hotline/`, linked from Santa's gallery card. A Christmas/North Pole campaign layout with original snowy workshop artwork, candy-cane details, controllable CSS snowfall, and reduced-motion support.
- Santa telephone hotline supplied by Sean: **778-402-4045**, linked as `tel:+17784024045` on the dedicated Santa page. The homepage's primary red Call Santa action displays the bold number but navigates to `/santa-hotline/` first, rather than dialing directly. Browser/demo-page actions remain secondary. AiVic support remains **778-403-5597** in the footer. Telephone links are inspected without placing a test call; routing is user-reported, not independently verified by the website implementation.
- Reuses the same Santa agent and the existing content-versioned gallery loader; it does not copy the integration or add a new SDK/package. Whenever `demos.js` changes, update the matching SHA-256 version in both pages; the site tests enforce this.
- The `seasonal` variant in `tools/build_chrome.py` supplies a compact AiVic identity/back-navigation header without changing regular site chrome. Page registration, cPanel copy list and sitemap include the route. The normal site footer contact migration remains active.
- Parent/guardian guidance, truthful Buddy-first description, seasonal AI label and original live agent consent are retained. Sean requested removing the separate processing/explanation paragraph from the page; the agent's original recording/third-party processing consent terms remain unchanged. No auto-start, autoplay audio or pre-click widget load. Opening the hotline controls does not authorize a billable call test.
- Verify desktop/mobile, snow pause and reduced motion, keyboard access, cached reloads, consent preservation and failure/retry. Publish via the established assistant Git push / Sean cPanel deployment handoff.
