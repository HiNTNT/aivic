"""Offline site checks. Run: python3 -m unittest discover -s tools -p 'test_*.py'."""
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Elements(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.nodes = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class ReceptionistDemos(unittest.TestCase):
    def test_mila_private_voice(self):
        card = (ROOT / 'ai-receptionist-demos/index.html').read_text().split('id="mila"', 1)[1].split('</article>', 1)[0]
        self.assertLess(card.replace('<strong>', '').replace('</strong>', '').index('This demo is recorded. Please use fictional details and avoid sharing confidential information.'), card.index('Talk to Mila'))
        self.assertEqual(card.count('?”') + card.count('.”'), 3)
        self.assertNotIn('tel:', card)
        self.assertIn('Try Mila', (ROOT / 'index.html').read_text().split('#mila"')[1].split('</a>')[0])
        for path in ['ai-receptionist-demos/demos.js', 'tools/mila/passenger_wsgi.py']:
            self.assertIn('agent_9001m9yd48ynee3r8q6035t8jaa2', (ROOT / path).read_text())

    def test_each_demo_shares_its_portrait_with_the_homepage(self):
        import re
        home = (ROOT / 'index.html').read_text()
        page = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        cards = re.findall(r'<article class="demo-card[^>]*id="([^"]+)"[^>]*>(.*?)</article>', page, re.S)
        self.assertEqual(len(cards), 13)
        for key, card in cards:
            with self.subTest(demo=key):
                path = f'/ai-receptionist-demos/portraits/{key}.webp'
                self.assertTrue((ROOT / path[1:]).is_file())
                self.assertEqual(card.count(f'src="{path}"'), 1)
                link = home.split(f'href="/ai-receptionist-demos/#{key}"', 1)[1].split('</a>', 1)[0]
                self.assertEqual(link.count(f'src="{path}"'), 1)

    def test_holiday_offer_and_gallery_links(self):
        home = (ROOT / 'index.html').read_text()
        offer = home.split('id="receptionist"', 1)[1].split('</section>', 1)[0]
        for text in ('Give the gift <span>of time.', '<s>$499</s>', '$199', 'Save $300', '$399', '$259',
                     'Save $140', '600 minutes', 'Add 5 hours for $90', 'CAD + GST', 'data-becky-open'):
            self.assertTrue(text in offer, text)
        self.assertNotIn('$400', offer)
        demo = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        cards = [a['id'] for tag, a in Elements(demo).nodes if tag == 'article' and 'demo-card' in a.get('class', '').split()]
        targets = [a['href'].split('#')[1] for tag, a in Elements(offer).nodes
                   if tag == 'a' and a.get('href', '').startswith('/ai-receptionist-demos/#')]
        self.assertCountEqual(cards, targets)
        self.assertTrue('id="rx-pause"' in offer and 'data-demo-open' not in offer)

    def test_homepage_receptionist_links_to_demo_selection(self):
        home = (ROOT / 'index.html').read_text()
        section = home.split('id="receptionist"', 1)[1].split('</section>', 1)[0]
        links = [a for tag, a in Elements(section).nodes if tag == 'a']
        self.assertTrue(any(a.get('href') == '/ai-receptionist-demos/' for a in links),
                        'Receptionist section needs a prominent link to the demo page')
        self.assertTrue((ROOT / 'ai-receptionist-demos/index.html').is_file(),
                        'Demo destination must exist')


    def test_demo_page_is_registered_for_chrome_and_deployment(self):
        import runpy
        import xml.etree.ElementTree as ET
        chrome = runpy.run_path(str(ROOT / 'tools/build_chrome.py'))
        self.assertIn('ai-receptionist-demos/index.html', chrome['PAGES'])
        self.assertIn(('/ai-receptionist-demos/', 'Receptionist demos'), chrome['EXPLORE'])
        self.assertIn('ai-receptionist-demos', (ROOT / '.cpanel.yml').read_text())
        sitemap = ET.parse(ROOT / 'sitemap.xml')
        locations = [n.text for n in sitemap.findall('.//{*}loc')]
        self.assertIn('https://aivic.ca/ai-receptionist-demos/', locations)


    def test_homepage_second_row_promise_links_match_requested_copy(self):
        import html
        import re
        import runpy
        chrome = runpy.run_path(str(ROOT / 'tools/build_chrome.py'))
        markup = chrome['build_chrome']('data:image/png;base64,AA==', 'home', None, None)
        cells = re.findall(r'<a class="hub-subtab hub-promise" href="([^"]+)">(.*?)</a>', markup, re.S)
        actual = [(href, ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', cell)).split()))
                  for href, cell in cells]
        self.assertEqual(actual, [
            ('/#how', '01 - Fast: ready to deploy in 24hrs or less'),
            ('/#how', '02 - Easy: We do the work, you see the results.'),
            ('/#island', '03 - Local: Island owned & operated'),
            ('/#receptionist', '04 - Affordable: AI receptionist: save $300 on setup'),
        ])
        homepage = (ROOT / 'index.html').read_text()
        ids = {attrs.get('id') for tag, attrs in Elements(homepage).nodes}
        for href, _ in actual:
            self.assertIn(href.split('#')[1], ids)

    def test_shared_brand_assets(self):
        import runpy
        chrome = runpy.run_path(str(ROOT / 'tools/build_chrome.py'))
        for rel in chrome['PAGES']:
            page = (ROOT / rel).read_text()
            self.assertFalse('data:image/png;base64,' in page, rel)
            self.assertEqual(page.count('src="/aivic-icon.png?v='), 1 if rel.startswith('santa-hotline/') else 2, rel)
            for name in ('favicon.ico', 'favicon-16x16.png', 'favicon-32x32.png', 'apple-touch-icon.png', 'site.webmanifest'):
                self.assertTrue(f'href="/{name}?v=' in page, rel)
        self.assertTrue('aivic-icon.png' in (ROOT / '.cpanel.yml').read_text())

    def test_generated_chrome_is_current_and_idempotent(self):
        import runpy
        chrome = runpy.run_path(str(ROOT / 'tools/build_chrome.py'))
        for rel in chrome['PAGES']:
            with self.subTest(page=rel):
                current = (ROOT / rel).read_text()
                regenerated, _ = chrome['transform'](rel, current)
                self.assertEqual(current, regenerated)
                second, _ = chrome['transform'](rel, regenerated)
                self.assertEqual(regenerated, second)


    def test_homepage_primary_call_buttons_use_phone_not_booking_wiring(self):
        import runpy
        chrome = runpy.run_path(str(ROOT / 'tools/build_chrome.py'))
        home = (ROOT / 'index.html').read_text()
        call_links = [attrs for tag, attrs in Elements(home).nodes
                      if tag == 'a' and 'call-link' in attrs.get('class', '').split()]
        self.assertEqual(len(call_links), 2)
        self.assertEqual(home.count('Give us a call <span'), 2)
        self.assertNotIn('Request a Founding Client Assessment <span', home)
        for attrs in call_links:
            self.assertEqual(attrs.get('href'), 'tel:' + chrome['PHONE_TEL'])
            self.assertNotIn('book-link', attrs.get('class', '').split())


    def test_gallery_includes_sean_without_replacing_existing_demos(self):
        page = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        nodes = Elements(page).nodes
        triggers = [attrs for tag, attrs in nodes if tag == 'button' and 'data-demo-open' in attrs]
        self.assertTrue({'donna', 'becky', 'sean'}.issubset({a['data-demo-open'] for a in triggers}))
        ids = [attrs['id'] for tag, attrs in nodes if 'id' in attrs]
        self.assertEqual(len(ids), len(set(ids)), 'Every card must have unique accessible IDs')
        for attrs in triggers:
            self.assertIn(attrs['aria-controls'], ids)
        self.assertIn('Talk to Sean', page)
        self.assertIn('A.i. Vic Receptionist', page)
        self.assertIn("agent_8701m9mak8fxfr6rw82b03gzzghb", (ROOT / 'ai-receptionist-demos/demos.js').read_text())


    def test_gallery_includes_santa_and_preserves_existing_cards(self):
        page = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        nodes = Elements(page).nodes
        triggers = [attrs for tag, attrs in nodes if tag == 'button' and 'data-demo-open' in attrs]
        self.assertEqual([attrs['data-demo-open'] for attrs in triggers][:3], ['santa', 'alex', 'riley'])
        ids = [attrs['id'] for tag, attrs in nodes if 'id' in attrs]
        self.assertEqual(len(ids), len(set(ids)))
        for attrs in triggers:
            self.assertIn(attrs['aria-controls'], ids)
        self.assertIn('Santa’s North Pole Hotline', page)
        self.assertIn('Buddy the elf', page)
        self.assertIn('parent or guardian', page)
        self.assertIn('agent_5601m9mbwx92fb4v4f8c3z8p8wv0', (ROOT / 'ai-receptionist-demos/demos.js').read_text())

    def test_industry_demos_are_ordered_unique_and_have_visible_samples(self):
        import json
        import re
        from html import unescape
        cases = json.loads((ROOT / 'tools/industry_demo_fixtures.json').read_text())
        page = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        script = (ROOT / 'ai-receptionist-demos/demos.js').read_text()
        triggers = [a['data-demo-open'] for tag, a in Elements(page).nodes
                    if tag == 'button' and 'data-demo-open' in a]
        self.assertCountEqual(triggers, ['donna', 'becky', 'sean', 'santa', 'mila'] + [x['key'] for x in cases])
        self.assertEqual(triggers, ['santa', 'alex', 'riley', 'mila', 'donna', 'tidelane', 'beaconline', 'harbour', 'southinlet', 'canopy', 'bedrock', 'becky', 'sean'])
        agent_ids = re.findall(r"agentId:\s*'([^']+)'", script)
        self.assertEqual(len(agent_ids), len(set(agent_ids)), 'Agent IDs must not be duplicated')
        cards = re.findall(r'<article\b[^>]*>.*?</article>', page, re.S)
        for case in cases:
            with self.subTest(agent=case['name']):
                card = next((c for c in cards if 'data-demo-open="' + case['key'] + '"' in c), '')
                self.assertTrue(bool(card), 'Missing industry demo card')
                text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', card)).split())
                self.assertIn(case['name'], text)
                self.assertIn(case['description'], text)
                self.assertIn(case['scenario'], text)
                self.assertLess(card.index('class="scenario"'), card.index('data-demo-open='))
                self.assertIn(case['agent_id'], agent_ids)
                self.assertIn('Interactive demo', text)
                if case['key'] == 'riley':
                    self.assertIn('not affiliated with Mount Washington Alpine Resort', text)
                elif case['key'] == 'alex':
                    self.assertIn('Independent aivic.ca demo', text)
                    self.assertIn('Reservation requests are unconfirmed until the restaurant or its official booking system confirms them.', text)
                    for sample in case['scenarios']:
                        self.assertIn(sample, text)
                else:
                    self.assertIn('cannot book or dispatch a real crew', text)
        self.assertNotIn('elevenlabs.io/app/', page)

    def test_demo_page_has_festive_contact_hero_above_gallery(self):
        import re
        import runpy
        from html import unescape
        page = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        hero = re.search(r'<section class="christmas-demo-hero".*?</section>', page, re.S)
        if hero is None:
            self.fail('Add the Santa-styled Christmas contact hero above the demos')
            return
        text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', hero.group(0))).split())
        self.assertIn('You handle the turkey, let AiVic handle the calls.', text)
        self.assertIn('data-default-title="Localized Ai Receptionist fine-tuned for your small business."', hero.group(0))
        self.assertTrue('receptionist-season.js' in page)
        self.assertIn('Intuitive email management', text)
        self.assertIn('$99/month', text)
        self.assertNotIn('#demo-selection', hero.group(0))
        home = (ROOT / 'index.html').read_text()
        for pattern in (r'<aside class="rx-price".*?</aside>', r'<ul class="rx-perks">.*?</ul>'):
            blocks = re.findall(pattern, home, re.S)
            self.assertEqual(len(blocks), 1)
            self.assertTrue(blocks[0] in page)
        self.assertLess(page.index('<ul class="rx-perks">'), page.index('href="#demo-selection"'))
        self.assertTrue((ROOT / 'ai-receptionist-demos/christmas-dinner.webp').is_file())
        self.assertLess(hero.start(), page.index('class="demo-grid"'))
        self.assertEqual(len(re.findall(r'<h1\b', page)), 1)
        chrome = runpy.run_path(str(ROOT / 'tools/build_chrome.py'))
        nodes = Elements(hero.group(0)).nodes
        calls = [a for tag, a in nodes if tag == 'a' and 'rx-call' in a.get('class', '').split()]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].get('href'), 'tel:' + chrome['PHONE_TEL'])
        self.assertIn(chrome['PHONE_DISPLAY'], text)
        self.assertTrue(any(tag == 'a' and a.get('href') == '/contact/' for tag, a in nodes))
        page_ids = {a['id'] for tag, a in Elements(page).nodes if 'id' in a}
        self.assertIn('demo-selection', page_ids, 'The explore link needs a real gallery target')
        updated = home.replace('$199', '$TEST').replace('Let callers choose', 'TEST FEATURE')
        regenerated = chrome['sync_receptionist_offer'](page, updated)
        self.assertTrue('$TEST' in regenerated and 'TEST FEATURE' in regenerated)
        self.assertTrue(any(tag == 'label' and a.get('for') == 'pause-demo-hero-snow' for tag, a in nodes))
        self.assertIn('@keyframes holiday-demo-fall', page)
        self.assertIn('.holiday-demo-snow{display:none}', page)
        self.assertNotIn('data-demo-open', hero.group(0))
        self.assertNotIn('<script', hero.group(0))

    def test_demo_guide_has_five_requested_steps_and_business_call_link(self):
        import re
        import runpy
        from html import unescape
        page = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        guide = re.search(r'<div class="how-to"[^>]*>(.*?)</div>', page, re.S)
        self.assertIsNotNone(guide)
        if guide is None:
            return
        steps = re.findall(r'<span>(.*?)</span>', guide.group(1), re.S)
        actual = [' '.join(unescape(re.sub(r'<[^>]+>', ' ', s)).split()) for s in steps]
        self.assertEqual(actual, ['1 Pick a receptionist', '2 Allow your microphone',
                                  '3 Have a conversation', '4 Call AiVic', '5 Go live in as little as 24 hours'])
        chrome = runpy.run_path(str(ROOT / 'tools/build_chrome.py'))
        links = [a for tag, a in Elements(guide.group(0)).nodes if tag == 'a']
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].get('href'), 'tel:' + chrome['PHONE_TEL'])

    def test_cactus_club_card_has_alex_agent_and_demo_phone(self):
        import json
        import re
        from html import unescape
        page = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        card = re.search(r'<article class="demo-card industry alex".*?</article>', page, re.S)
        if card is None:
            self.fail('Add the independent Cactus Club Cafe card')
            return
        nodes = Elements(card.group(0)).nodes
        buttons = [a for tag, a in nodes if tag == 'button' and a.get('data-demo-open') == 'alex']
        self.assertEqual(len(buttons), 1)
        self.assertIn('Talk to Alex', card.group(0))
        links = [a for tag, a in nodes if tag == 'a']
        self.assertEqual([a.get('href') for a in links], ['tel:+17785611181'])
        text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', card.group(0))).split())
        self.assertIn('Restaurants & Hospitality', text)
        self.assertIn('Independent aivic.ca demo', text)
        script = (ROOT / 'ai-receptionist-demos/demos.js').read_text()
        self.assertEqual(script.count("'agent_4801m9w0wdr2enwaaq7bhak5qr6c'"), 1)
        fixtures = json.loads((ROOT / 'tools/industry_demo_fixtures.json').read_text())
        self.assertEqual([x['key'] for x in fixtures][:7], ['harbour', 'canopy', 'bedrock', 'beaconline', 'tidelane', 'southinlet', 'riley'])

    def test_demo_script_url_tracks_its_content_hash(self):
        import hashlib
        script = ROOT / 'ai-receptionist-demos/demos.js'
        page = (ROOT / 'ai-receptionist-demos/index.html').read_text()
        expected = './demos.js?v=' + hashlib.sha256(script.read_bytes()).hexdigest()[:12]
        sources = [attrs['src'] for tag, attrs in Elements(page).nodes
                   if tag == 'script' and attrs.get('src', '').startswith('./demos.js')]
        self.assertEqual(sources, [expected],
                         'Use a content-versioned URL so returning visitors do not load a stale agent registry')


if __name__ == '__main__':
    unittest.main()
