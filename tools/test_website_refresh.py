"""Offline Website Refresh structure, link and pricing checks."""
import re
import runpy
import unittest
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from test_receptionist_demos import Elements

ROOT = Path(__file__).resolve().parent.parent
REL = 'website-refresh/index.html'
ROUTE = '/website-refresh/'
URL = 'https://aivic.ca' + ROUTE


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


def words(markup):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', markup)).split())


def chrome():
    return runpy.run_path(str(ROOT / 'tools/build_chrome.py'))


def main_of(page):
    return re.split(r'<main id="main"[^>]*>', page, maxsplit=1)[1].split('</main>', 1)[0]


# Terms and claims the offer does not include.
FORBIDDEN = (r'payment|deposit|invoic|billed|refund|guarantee|deliver|turnaround|revision|unlimited|contract|cancel|'
             r'\bfree\b|\bSEO\b|\brank|within \d+ (hour|day|week)|more (leads|calls|customers|sales)|'
             r'starting (at|from)|as low as|\bfrom \$|minimum')


class WebsiteRefresh(unittest.TestCase):
    def test_page_structure_and_generator_compatibility(self):
        page = read(REL)
        build = chrome()
        nodes = Elements(page).nodes
        self.assertIn(f'<link rel="canonical" href="{URL}">', page)
        self.assertIn(build['FONT_LINK'], page)
        self.assertNotIn('noindex', page)
        self.assertEqual(sum(tag == 'h1' for tag, _ in nodes), 1)
        self.assertEqual(page.count('<!-- AIVIC-CHROME:START'), 1)
        ids = [a['id'] for _, a in nodes if 'id' in a]
        self.assertEqual(len(ids), len(set(ids)))
        generated, _ = build['transform'](REL, page)
        again, _ = build['transform'](REL, generated)
        self.assertEqual(generated, again)
        self.assertEqual(main_of(generated), main_of(page))
        self.assertIn('<script id="website-refresh-estimator">', generated)

    def test_links_and_offline_behaviour(self):
        page = read(REL)
        main = main_of(page)
        nodes = Elements(main).nodes
        ids = {a['id'] for _, a in Elements(page).nodes if 'id' in a}
        links = [a for tag, a in nodes if tag == 'a']
        for link in links:
            if link['href'].startswith('#'):
                self.assertIn(link['href'][1:], ids)
            classes = link.get('class', '').split()
            self.assertNotIn('email-link', classes)
            self.assertNotIn('book-link', classes)
        self.assertIn('tel:' + chrome()['PHONE_TEL'], [a['href'] for a in links])
        self.assertFalse(any('src' in a for tag, a in Elements(page).nodes if tag == 'script'))
        for forbidden in ('fetch(', 'XMLHttpRequest', 'localStorage', 'sendBeacon'):
            self.assertNotIn(forbidden, main + page.split('</main>', 1)[1])

    def test_no_script_enquiry_is_usable(self):
        page = read(REL)
        nodes = Elements(page).nodes
        quote = next(a for tag, a in nodes if a.get('id') == 'quote-link')
        self.assertNotIn('hidden', quote)
        url = urlsplit(quote['href'])
        self.assertEqual((url.scheme, url.path), ('mailto', 'sean@aivic.ca'))
        query = parse_qs(url.query)
        self.assertIn('Website', query['subject'][0])
        for prompt in ('Selection', 'Additional pages:', 'One-time total:', '$30/month CAD + GST',
                       'Current website URL:', 'What I want the website to do:'):
            self.assertIn(prompt, query['body'][0])
        for key in ('estimator', 'totals'):
            self.assertIn('hidden', next(a for _, a in nodes if a.get('id') == key))
        self.assertIn('<noscript>', main_of(page))
        lines = query['body'][0].splitlines()
        for line in ('Selection (refresh or new five-page website):', 'Additional pages:',
                     'One-time total: please confirm', 'Monthly hosting and minor updates: $30/month CAD + GST',
                     'Current website URL:', 'What I want the website to do:'):
            self.assertIn(line, lines)
        self.assertIsNone(re.search(FORBIDDEN, query['body'][0], re.I))

    def test_generated_links_resolve(self):
        """Run after tools/build_chrome.py: checks the files as written."""
        build = chrome()
        page = read(REL)
        self.assertEqual(build['transform'](REL, page)[0], page, 'run python3 tools/build_chrome.py')
        for tag, attrs in Elements(page).nodes:
            href = attrs.get('href', '') if tag == 'a' else ''
            if href.startswith('tel:'):
                self.assertEqual(href, 'tel:+17784035597')
            elif href.startswith('mailto:'):
                self.assertEqual(urlsplit(href).path, 'sean@aivic.ca')
            elif href.startswith(('/', '#')):
                path, _, fragment = href.partition('#')
                target = ROOT / path.strip('/') / 'index.html' if path else ROOT / REL
                self.assertTrue(target.is_file(), href)
                if fragment:
                    self.assertIn(f'id="{fragment}"', target.read_text(encoding='utf-8'), href)
        for name in ('index.html', 'contact/index.html', 'ai-consultant-victoria-bc/index.html'):
            self.assertIn(f'href="{ROUTE}"', read(name), name)

    def test_metadata_and_claims(self):
        page = read(REL)
        metas = {a.get('name') or a.get('property'): a.get('content', '')
                 for tag, a in Elements(page).nodes if tag == 'meta'}
        extra = r'additional pages \$99 each, one-time'
        self.assertNotRegex('additional pages $999 each, one-time', extra)
        for key in ('description', 'og:description'):
            for text in ('$599', '$999', 'one-time', 'CAD + GST', 'required $30/month hosting and minor updates'):
                self.assertIn(text, metas[key], key)
            self.assertRegex(metas[key], extra, key)
        self.assertEqual(metas['format-detection'], 'telephone=no')
        visible = words(main_of(page))
        home = words(re.search(r'<section class="wr-spot".*?</section>', read('index.html'), re.S).group(0))
        for text in (visible, home, *metas.values()):
            self.assertIsNone(re.search(FORBIDDEN, text, re.I), text[:80])
            self.assertLessEqual(set(re.findall(r'\$[\d,]*\d', text)), {'$599', '$999', '$99', '$30'})
        self.assertNotIn('photo of our truck', page)
        self.assertIn('Fictional number', visible)

    def test_navigation_accessibility_source(self):
        build = chrome()
        self.assertIn('from.focus()', build['JS'])
        self.assertIn('<noscript><style>', build['build_chrome']('/x.png', 'services', None, None))

    def test_fixed_pricing_and_required_monthly_fee(self):
        page = read(REL)
        cards = re.findall(r'<article class="wr-price">(.*?)</article>', page, re.S)
        self.assertEqual(len(cards), 2)
        for card, price in zip(cards, ('$599', '$999')):
            text = words(card)
            self.assertIn(price + ' CAD + GST one-time', text)
            self.assertIn('$30/month CAD + GST', text)
            self.assertIn('required', text)
        self.assertIn('Additional pages are $99 CAD + GST each, one-time.', words(page))
        home = re.search(r'<section class="wr-spot".*?</section>', read('index.html'), re.S).group(0)
        rows = [words(row) for row in re.findall(r'<li>(.*?)</li>', home, re.S)]
        for row, price in zip(rows, ('$599', '$999')):
            for text in (price + ' one-time', 'CAD + GST', 'required $30/month hosting and minor updates'):
                self.assertIn(text, row)
        self.assertIn('$99 CAD + GST each, one-time', rows[2])
        for markup in (main_of(page), home):
            self.assertIsNone(re.search(r'starting (at|from)|as low as|\bfrom \$|minimum', words(markup), re.I))

    def test_accessible_controls_and_fictional_mockups(self):
        page = read(REL)
        nodes = Elements(page).nodes
        by_id = {a['id']: a for _, a in nodes if 'id' in a}
        self.assertEqual(len(re.findall(r'<label class="wr-choice"><input type="radio" name="project"', page)), 2)
        self.assertIn('checked', by_id['project-refresh'])
        self.assertNotIn('checked', by_id['project-new'])
        pages = by_id['extra-pages']
        self.assertEqual((pages['type'], pages['min'], pages['step'], pages['value']), ('number', '0', '1', '0'))
        self.assertIn('for="extra-pages"', page)
        self.assertEqual(by_id['totals']['aria-live'], 'polite')
        self.assertIn(':focus-visible', page)
        self.assertEqual(page.count('<div class="wr-phone">'), 2)
        self.assertEqual(page.count('· fictional example</div>'), 2)
        self.assertIn('fictional Island trade business', words(page))

    def test_homepage_dom_sequence(self):
        """Parsed homepage order: hero, core pair, Santa, then the secondary features and existing sections."""
        home = read('index.html')
        body = home.split('<!-- AIVIC-CHROME:END -->', 1)[1].split('<footer>', 1)[0]
        nodes = Elements(body).nodes
        sections = [attrs for tag, attrs in nodes if tag == 'section']
        names = [attrs['class'].split()[0] if 'class' in attrs else attrs['id'] for attrs in sections[:9]]
        self.assertEqual(names, ['hero', 'rx', 'mail-spot', 'np-promo', 'wr-spot', 'platforms',
                                 'amc-spot', 'pkg-spot', 'coach-intro'])
        self.assertEqual(len(set(names)), 9, 'each mapped homepage section must appear once')
        ids = [attrs['id'] for _, attrs in nodes if 'id' in attrs]
        self.assertEqual(len(ids), len(set(ids)), 'Homepage element ids must be unique')
        hero_email = [attrs for tag, attrs in nodes if tag == 'a' and 'hero-anchor-email' in attrs.get('class', '').split()]
        self.assertEqual([attrs['href'] for attrs in hero_email], ['#email-admin'])
        self.assertIn('email-admin', ids)
        home_wr = re.search(r'<section class="wr-spot".*?</section>', home, re.S).group(0)
        self.assertIn(f'href="{ROUTE}"', home_wr)
        body = read('contact/index.html').split('<!-- AIVIC-CHROME:END -->', 1)[1].split('<footer>', 1)[0]
        links = [a for tag, a in Elements(body).nodes if tag == 'a' and a.get('href') == ROUTE]
        self.assertEqual(len(links), 1)
        self.assertNotIn('class', links[0])

    def test_registration_sitemap_and_deployment(self):
        build = chrome()
        entry = (ROUTE, 'Website Refresh')
        self.assertEqual(build['PAGES'][REL], ('services', ROUTE, None))
        for menu in (build['EXPLORE'], build['MOBILE_NAV'], build['SUBS']['services']):
            self.assertEqual(menu.count(entry), 1)
        self.assertEqual([href for href, _ in build['TOP_NAV']],
                         ['/#receptionist', '/#offer', '/ai-tools/', '/local-ai-guides/', '/contact/'])
        locations = [n.text for n in ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(locations.count(URL), 1)
        self.assertIn(' website-refresh ', read('.cpanel.yml'))


if __name__ == '__main__':
    unittest.main()
