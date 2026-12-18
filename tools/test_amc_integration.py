"""Offline integration checks: Automated Marketing Campaigns route wiring."""
import re
import unittest
from pathlib import Path

import build_chrome as chrome

ROOT = Path(__file__).resolve().parent.parent
ROUTE = '/automated-marketing-campaigns/'
HREF = f'href="{ROUTE}"'
URL = 'https://aivic.ca/automated-marketing-campaigns/'
SANTA_KEY = 'santa-hotline/index.html'


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


class AutomatedMarketingIntegration(unittest.TestCase):
    def test_route_file_exists(self):
        self.assertTrue((ROOT / 'automated-marketing-campaigns/index.html').is_file())

    def test_sitemap_lists_route_once(self):
        self.assertEqual(read('sitemap.xml').count(f'<loc>{URL}</loc>'), 1)

    def test_cpanel_copy_list_contains_route(self):
        lines = [line for line in read('.cpanel.yml').splitlines()
                 if re.search(r'\sautomated-marketing-campaigns(\s|$)', line)]
        self.assertTrue(lines, 'automated-marketing-campaigns missing from .cpanel.yml')
        self.assertTrue(any('$DEPLOYPATH' in line for line in lines))

    def test_build_tables_contain_route(self):
        self.assertIn(ROUTE, [href for href, _ in chrome.EXPLORE])
        self.assertIn(ROUTE, [href for href, _ in chrome.SUBS['services']])
        self.assertEqual(chrome.PAGES['automated-marketing-campaigns/index.html'],
                         ('services', ROUTE, None))

    def test_homepage_body_links_route_outside_chrome(self):
        page = read('index.html')
        body = re.sub(r'<!-- AIVIC-CHROME:START.*?<!-- AIVIC-CHROME:END -->', '', page, flags=re.S)
        self.assertIn(HREF, body)

    def test_homepage_section_is_price_free(self):
        page = read('index.html')
        section = page.split('id="automated-campaigns"', 1)[1].split('</section>', 1)[0]
        self.assertEqual(section.count(HREF), 1)
        self.assertNotIn('$', section)

    def test_generated_chrome_links_desktop_and_mobile(self):
        page = read('index.html')
        chrome_block = page.split('<!-- AIVIC-CHROME:START', 1)[1].split('<!-- AIVIC-CHROME:END -->', 1)[0]
        desktop = chrome_block.split('id="sh-mega"', 1)[1].split('id="sh-mobile"', 1)[0]
        mobile = chrome_block.split('id="sh-mobile"', 1)[1]
        self.assertIn(HREF, desktop)
        self.assertIn(HREF, mobile)

    def test_every_generated_page_links_route(self):
        for rel in chrome.PAGES:
            if rel == SANTA_KEY:
                continue
            with self.subTest(page=rel):
                self.assertTrue((ROOT / rel).is_file())
                self.assertIn(HREF, read(rel))


if __name__ == '__main__':
    unittest.main()
