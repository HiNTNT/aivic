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


if __name__ == '__main__':
    unittest.main()
