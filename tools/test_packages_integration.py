"""Offline integration checks: Packages route wiring, homepage section and chrome."""
import re
import unittest
from pathlib import Path

import build_chrome as chrome

ROOT = Path(__file__).resolve().parent.parent
ROUTE = '/packages/'
HREF = f'href="{ROUTE}"'
URL = 'https://aivic.ca/packages/'
PRICES = ['$149/mo + $199 setup', '$399/mo + $299 setup', '$599/mo + $499 setup']


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def home_section():
    return read('index.html').split('id="service-packages"', 1)[1].split('</section>', 1)[0]


class PackagesIntegration(unittest.TestCase):
    def test_route_file_exists(self):
        self.assertTrue((ROOT / 'packages/index.html').is_file())

    def test_build_tables_contain_route(self):
        self.assertIn(ROUTE, [href for href, _ in chrome.EXPLORE])
        self.assertIn(ROUTE, [href for href, _ in chrome.SUBS['services']])
        self.assertEqual(chrome.PAGES['packages/index.html'], ('services', ROUTE, None))

    def test_explore_and_services_place_packages_after_campaigns(self):
        explore = [href for href, _ in chrome.EXPLORE]
        services = [href for href, _ in chrome.SUBS['services']]
        self.assertEqual(explore.index(ROUTE), explore.index('/automated-marketing-campaigns/') + 1)
        self.assertEqual(services.index(ROUTE), services.index('/automated-marketing-campaigns/') + 1)

    def test_sitemap_lists_route_once_at_0_8(self):
        sitemap = read('sitemap.xml')
        self.assertEqual(sitemap.count(f'<loc>{URL}</loc>'), 1)
        self.assertIn(f'<loc>{URL}</loc><priority>0.8</priority>', sitemap)

    def test_cpanel_copy_list_contains_route_once(self):
        lines = [line for line in read('.cpanel.yml').splitlines()
                 if re.search(r'\spackages(\s|$)', line)]
        self.assertEqual(len(lines), 1, 'packages must appear once in .cpanel.yml')
        self.assertIn('$DEPLOYPATH', lines[0])

    def test_generated_chrome_links_desktop_and_mobile_on_homepage_and_packages(self):
        for rel in ('index.html', 'packages/index.html'):
            with self.subTest(page=rel):
                page = read(rel)
                chrome_block = page.split('<!-- AIVIC-CHROME:START', 1)[1].split('<!-- AIVIC-CHROME:END -->', 1)[0]
                desktop = chrome_block.split('id="sh-mega"', 1)[1].split('id="sh-mobile"', 1)[0]
                mobile = chrome_block.split('id="sh-mobile"', 1)[1]
                self.assertIn(HREF, desktop)
                self.assertIn(HREF, mobile)

    def test_packages_page_links_campaigns_in_related_row(self):
        page = read('packages/index.html')
        related = page.split('id="related-title"', 1)[1].split('</section>', 1)[0]
        self.assertEqual(related.count('href="/automated-marketing-campaigns/"'), 1)

    def test_homepage_section_order(self):
        page = read('index.html')
        self.assertEqual(page.count('id="service-packages"'), 1)
        self.assertEqual(page.count('id="pkg-spot-title"'), 1)
        self.assertLess(page.index('id="automated-campaigns"'), page.index('id="service-packages"'))

    def test_wr_spot_is_still_followed_immediately_by_platforms(self):
        page = read('index.html')
        self.assertRegex(
            page,
            r'(?s)<section class="wr-spot"(?:(?!<section).)*?</section>\s*<section class="platforms"')

    def test_homepage_section_has_prices_and_link(self):
        section = home_section()
        for price in PRICES:
            with self.subTest(price=price):
                self.assertEqual(section.count(price), 1)
        self.assertIn('Three proposed packages, enquiry only', section)
        self.assertEqual(section.count(HREF), 1)

    def test_homepage_section_also_links_each_related_page_once(self):
        section = home_section()
        for href in ('/missed-call-text-back/', '/ai-website-chat/', '/google-review-automation/'):
            with self.subTest(href=href):
                self.assertEqual(section.count(f'href="{href}"'), 1)

    def test_homepage_section_has_no_external_requests(self):
        section = home_section()
        self.assertNotRegex(section, r'https?://|//[a-z0-9.-]+\.[a-z]{2,}')
        self.assertNotIn('<script', section)
        self.assertNotIn('<iframe', section)

    def test_homepage_section_ids_are_unique(self):
        page = read('index.html')
        for ident in ('service-packages', 'pkg-spot-title'):
            with self.subTest(id=ident):
                self.assertEqual(len(re.findall(rf'\bid="{re.escape(ident)}"', page)), 1)


if __name__ == '__main__':
    unittest.main()
