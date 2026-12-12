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


if __name__ == '__main__':
    unittest.main()
