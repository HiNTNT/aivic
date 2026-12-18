"""Dedicated North Pole landing-page checks; no conversations or network calls."""
import hashlib
import runpy
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from test_receptionist_demos import Elements

ROOT = Path(__file__).resolve().parent.parent


class SantaHotlinePage(unittest.TestCase):
    def page(self):
        path = ROOT / 'santa-hotline/index.html'
        self.assertTrue(path.is_file(), 'Dedicated Santa hotline page must exist')
        return path.read_text()

    def test_page_is_registered_deployed_indexed_and_linked_from_gallery(self):
        page = self.page()
        chrome = runpy.run_path(str(ROOT / 'tools/build_chrome.py'))
        self.assertIn('santa-hotline/index.html', chrome['PAGES'])
        self.assertIn('santa-hotline', (ROOT / '.cpanel.yml').read_text())
        urls = [n.text for n in ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
        self.assertIn('https://aivic.ca/santa-hotline/', urls)
        gallery = Elements((ROOT / 'ai-receptionist-demos/index.html').read_text())
        self.assertTrue(any(tag == 'a' and a.get('href') == '/santa-hotline/' for tag, a in gallery.nodes))
        self.assertIn('https://aivic.ca/santa-hotline/', page)

    def test_only_santa_is_wired_to_the_existing_versioned_loader(self):
        nodes = Elements(self.page()).nodes
        opens = [a for tag, a in nodes if tag == 'button' and 'data-demo-open' in a]
        self.assertEqual([a['data-demo-open'] for a in opens], ['santa'])
        ids = [a['id'] for tag, a in nodes if 'id' in a]
        self.assertEqual(len(ids), len(set(ids)))
        for expected in ['santa-panel', 'santa-status', 'santa-mount', 'santa-panel-title', 'pause-snow']:
            self.assertIn(expected, ids)
        self.assertEqual(opens[0]['aria-controls'], 'santa-panel')
        version = hashlib.sha256((ROOT / 'ai-receptionist-demos/demos.js').read_bytes()).hexdigest()[:12]
        scripts = [a for tag, a in nodes if tag == 'script' and 'src' in a]
        self.assertEqual([a['src'] for a in scripts], ['../ai-receptionist-demos/demos.js?v=' + version])
        self.assertIn('defer', scripts[0])
        self.assertTrue(any(tag == 'button' and a.get('data-demo-retry') == 'santa' for tag, a in nodes))

    def test_christmas_campaign_keeps_identity_truth_and_privacy(self):
        page = self.page()
        self.assertIn('North Pole', page)
        self.assertIn('Buddy the elf', page)
        self.assertIn('parent or guardian', page)
        self.assertFalse('class="processing"' in page, 'The removed sidebar paragraph must stay absent')
        self.assertFalse('This is an AI voice demo, not a real North Pole telephone service.' in page,
                         'The exact user-removed sentence must stay absent')
        self.assertNotIn('<script id="aivic-chrome-js">', page)
        self.assertNotIn('<elevenlabs-convai', page)
        self.assertIn('AI voice', page)
        self.assertIn('np-header', page)
        self.assertNotIn('class="site-header"', page)
        self.assertNotIn('Request assessment', page)
        self.assertNotIn('<audio', page)

    def test_motion_can_be_paused_and_respects_user_preference(self):
        page = self.page()
        self.assertIn('prefers-reduced-motion', page)
        self.assertIn('animation-play-state:paused', page)
        self.assertIn('for="pause-snow"', page)


    def test_homepage_features_hotline_immediately_after_email_admin(self):
        import re
        home = (ROOT / 'index.html').read_text()
        promo = re.search(r'<section\b[^>]*id="north-pole-hotline"[^>]*>.*?</section>', home, re.S)
        if promo is None:
            self.fail('Homepage needs the dedicated North Pole feature section')
            return
        self.assertEqual(len(re.findall(r'id="north-pole-hotline"', home)), 1)
        before = home[:promo.start()]
        self.assertTrue(bool(re.search(r'<section\b[^>]*id="email-admin"(?:(?!<section).)*?</section>'
                                       r'(?:\s|<!--.*?-->|<svg class="wave".*?</svg>)*$', before, re.S)),
                        'Place the Santa section immediately after the Email & Admin core section')
        self.assertTrue('href="/santa-hotline/"' in promo.group(0))
        self.assertTrue('What if your children could call Santa himself?' in promo.group(0))
        self.assertFalse('<script' in promo.group(0) or 'data-demo-open' in promo.group(0),
                         'The feature links to the dedicated page rather than starting a conversation')


    def test_santa_phone_link_is_distinct_from_aivic_support_and_browser_demo(self):
        page = self.page()
        nodes = Elements(page).nodes
        phone_links = [a for tag, a in nodes if tag == 'a' and 'hotline-phone' in a.get('class', '').split()]
        self.assertEqual(len(phone_links), 1, 'Add a dedicated Santa telephone link next to the browser option')
        self.assertEqual(phone_links[0].get('href'), 'tel:+17784024045')
        self.assertFalse('data-demo-open' in phone_links[0] or 'book-link' in phone_links[0].get('class', '').split())
        self.assertTrue('Call Santa' in page and '778-402-4045' in page, 'Show the supplied Santa number visibly')
        self.assertTrue('AiVic support — not the Santa hotline:' in page)
        self.assertTrue('tel:+17784035597' in page, 'Keep the separate support number unchanged')
        self.assertTrue(any(tag == 'button' and a.get('data-demo-open') == 'santa' for tag, a in nodes))


    def test_both_santa_surfaces_prioritize_the_bold_phone_number(self):
        for rel, cls in [('index.html', 'np-promo-phone'), ('santa-hotline/index.html', 'hotline-phone')]:
            with self.subTest(page=rel):
                text = (ROOT / rel).read_text()
                links = [a for tag, a in Elements(text).nodes if tag == 'a' and cls in a.get('class', '').split()]
                self.assertEqual(len(links), 1, 'Both pages need their own primary Santa action')
                expected_href = '/santa-hotline/' if rel == 'index.html' else 'tel:+17784024045'
                self.assertEqual(links[0].get('href'), expected_href)
                self.assertTrue('<strong class="santa-number">778-402-4045</strong>' in text,
                                'The phone number must be visible and semantically bold')
                if rel == 'santa-hotline/index.html':
                    self.assertLess(text.index('<a class="hotline-phone"'), text.index('<button class="hotline-open"'))
                else:
                    promo = text.split('id="north-pole-hotline"', 1)[1].split('</section>', 1)[0]
                    self.assertEqual(promo.count('<a '), 1)
                    self.assertTrue('Experience the Christmas Magic' in promo)


    def test_christmas_letter_only_on_hotline(self):
        page = self.page()
        home = (ROOT / 'index.html').read_text()
        self.assertFalse('np-letter' in home or 'Goldstream Food Bank' in home)
        for html in (home, page):
            self.assertTrue('src="/santa-hotline/santa-calling.webp"' in html)
        self.assertTrue('Dear Santa,' in page and 'np-seal' in page)
        self.assertTrue('Sean &amp; the AiVic team' in page and 'parent or guardian' in page)
        order = ['class="north-panorama"', '<h1>', 'id="hotline"', 'class="np-letter"',
                 'class="holiday-giving"', 'id="share-magic"', 'class="business-gift"', 'class="sponsor-section"']
        positions = [page.index(marker) for marker in order]
        self.assertEqual(positions, sorted(positions))

    def test_victoria_title_intro_and_subtle_business_demo_link(self):
        import re
        page = self.page()
        heading = re.search(r'<h1>(.*?)</h1>', page, re.S)
        if heading is None:
            self.fail('Santa page needs its hero heading')
            return
        lines = re.findall(r'<(?:span|em)\b[^>]*>([^<]+)</(?:span|em)>', heading.group(1))
        self.assertEqual(lines, ['A little magic.', 'From Victoria to the', 'North Pole'])
        self.assertTrue('The snow is falling. The workshop is glowing. Buddy the friendly elf is waiting to welcome you to a little Christmas experience with Santa himself.' in page)
        nodes = Elements(page).nodes
        gifts = [a for tag, a in nodes if tag == 'a' and 'business-gift-link' in a.get('class', '').split()]
        self.assertEqual(len(gifts), 1)
        self.assertEqual(gifts[0].get('href'), '/ai-receptionist-demos/')
        self.assertTrue('Get the gift of time for Christmas' in page)
        prompt = page.index('Are you a local business owner?')
        self.assertLess(page.index('for="pause-snow"'), prompt)
        self.assertLess(prompt, page.index('<a class="business-gift-link"'))


    def test_goldstream_donation_link_is_optional_and_after_the_letter(self):
        import re
        page = self.page()
        links = [a for tag, a in Elements(page).nodes if tag == 'a' and 'holiday-giving' in a.get('class', '').split()]
        self.assertEqual(len(links), 1, 'Add one dedicated giving action after the letter')
        self.assertEqual(links[0].get('href'), 'https://goldstreamfoodbank.org/donations-canada-helps/')
        self.assertEqual(links[0].get('target'), '_blank')
        self.assertTrue({'noopener', 'noreferrer'}.issubset(set(links[0].get('rel', '').split())))
        self.assertTrue('Goldstream Food Bank' in page)
        self.assertTrue('optional Christmas donation' in page)
        giving = re.search(r'<a class="holiday-giving"[^>]*>.*?</a>', page, re.S)
        if giving is None:
            self.fail('Donation invitation must be one semantic link')
            return
        self.assertLess(page.index('</article>', page.index('class="np-letter"')), giving.start())


    def test_hotline_frame_asks_about_the_nice_list(self):
        import re
        heading = re.search(r'<h2 id="hotline-title">(.*?)</h2>', self.page())
        self.assertIsNotNone(heading)
        if heading is not None:
            self.assertEqual(heading.group(1), 'Did you make the nice list?')

    def test_share_magic_control_follows_giving(self):
        import re
        page = self.page()
        frame = re.search(r'<section class="call-cabin".*?</section>', page, re.S)
        if frame is None:
            self.fail('Call frame must exist')
            return
        self.assertFalse('id="share-magic"' in frame.group(0))
        self.assertTrue('share the magic' in page[page.index('id="share-magic"'):])
        self.assertLess(page.index('class="holiday-giving"'), page.index('id="share-magic"'))
        nodes = Elements(page).nodes
        ids = [a['id'] for tag, a in nodes if 'id' in a]
        for expected in ['share-magic-button', 'share-options', 'share-copy', 'share-url', 'share-status']:
            self.assertIn(expected, ids)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue('id="north-pole-share"' in page)


    def test_festive_sponsor_graphic_links_home_at_bottom_of_page(self):
        import re
        from html import unescape
        page = self.page()
        sponsor = re.search(r'<section class="sponsor-section".*?</section>', page, re.S)
        if sponsor is None:
            self.fail('Add the festive sponsor graphic at the bottom of the page')
            return
        self.assertTrue(bool(re.match(r'\s*</main>\s*<footer', page[sponsor.end():])),
                        'Keep the sponsor endcap immediately above the existing footer')
        link = re.search(r'<a class="sponsor-link".*?</a>', sponsor.group(0), re.S)
        self.assertIsNotNone(link)
        if link is None:
            return
        text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', link.group(0))).split())
        self.assertIn('Sponsored by AiVic.ca.', text)
        self.assertIn('Easy Ai solutions designed to give small local business super-powers.', text)
        nodes = Elements(sponsor.group(0)).nodes
        links = [a for tag, a in nodes if tag == 'a']
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].get('href'), '/')
        self.assertTrue(any(tag == 'svg' and a.get('aria-hidden') == 'true' for tag, a in nodes))
        self.assertNotIn('<script', sponsor.group(0))

    def test_sponsor_motion_has_pause_and_reduced_motion_support(self):
        page = self.page()
        nodes = Elements(page).nodes
        controls = [a for tag, a in nodes if tag == 'input' and a.get('id') == 'pause-sponsor-motion']
        self.assertEqual(len(controls), 1)
        self.assertEqual(controls[0].get('type'), 'checkbox')
        self.assertTrue(any(tag == 'label' and a.get('for') == 'pause-sponsor-motion' for tag, a in nodes))
        self.assertTrue('@keyframes sponsor-bob' in page)
        self.assertTrue('.sponsor-motion-toggle:checked~.sponsor-link' in page)
        self.assertTrue('.sponsor-art *{animation:none' in page)


    def test_sponsor_snow_reuses_the_page_snow_style_and_motion_controls(self):
        import re
        page = self.page()
        snow = re.search(r'<span class="sponsor-snow"[^>]*>.*?</span>', page, re.S)
        if snow is None:
            self.fail('Add a full-banner snowfall layer using the existing background snow style')
            return
        background = re.search(r'<div class="snowfield"[^>]*>.*?</div>', page, re.S)
        self.assertIsNotNone(background)
        if background is None:
            return
        flakes = lambda markup: [a.get('style') for tag, a in Elements(markup).nodes
                                 if tag == 'i' and 'snowflake' in a.get('class', '').split()]
        self.assertGreater(len(flakes(snow.group(0))), 0)
        self.assertEqual(flakes(snow.group(0)), flakes(background.group(0)),
                         'Reuse the exact flake sizes, spacing, speeds and phases from the page background')
        self.assertIn('aria-hidden="true"', snow.group(0))
        self.assertTrue('@keyframes sponsor-fall' in page)
        self.assertTrue('.sponsor-motion-toggle:checked~.sponsor-link .sponsor-snow .snowflake' in page)
        self.assertTrue('.sponsor-snow .snowflake{animation:none}' in page)


if __name__ == '__main__':
    unittest.main()
