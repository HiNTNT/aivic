"""Offline Packages page content, link, accessibility and prohibited-behaviour checks.

Reads packages/index.html only. Chrome transform checks register the page in memory
(build_chrome.PAGES is not edited). Integration with other pages is out of scope.
"""
import re
import runpy
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from test_receptionist_demos import Elements

ROOT = Path(__file__).resolve().parent.parent
REL = 'packages/index.html'
ROUTE = '/packages/'
URL = 'https://aivic.ca' + ROUTE
PHONE_TEL = 'tel:+17784035597'
MAIL = 'sean@aivic.ca'

# Fixed expected values: monthly and one-time setup, CAD before GST.
PRICES = {'starter': ('Starter', 149, 199), 'front': ('Front Desk', 399, 299),
          'business': ('Business Assistant', 599, 499)}
ALLOWED_PRICES = {'$149', '$199', '$399', '$299', '$599', '$499', '$300'}  # $300 = standalone receptionist discount

# Cumulative card contents, with the number of "Added" markers each card shows.
CARD_ITEMS = {
    'starter': ['Missed call text back', 'Website chat'],
    'front': ['Missed call text back', 'Website chat', 'AI receptionist'],
    'business': ['Missed call text back', 'Website chat', 'AI receptionist',
                 'Email assistant', 'Quote follow-up', 'Daily summary'],
}
ADDED = {'starter': 0, 'front': 1, 'business': 3}

# Terms and claims this proposed-package page must not make.
FORBIDDEN = (r'payment|deposit|invoic|billed|refund|guarantee|turnaround|unlimited|contract|cancel|'
             r'\bfree\b|\bSEO\b|\brank|within \d+ (hour|day|week)|more (leads|calls|customers|sales)|'
             r'starting (at|from)|as low as|\bfrom \$|minimum')


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


def words(markup):
    from html import unescape
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', markup)).split())


def chrome():
    return runpy.run_path(str(ROOT / 'tools/build_chrome.py'))


def main_of(page):
    return re.split(r'<main id="main"[^>]*>', page, maxsplit=1)[1].split('</main>', 1)[0]


def footer_of(page):
    return page.split('<footer>', 1)[1].split('</footer>', 1)[0]


def cards(page):
    found = re.findall(r'<article class="pk-card" data-package="(\w+)" aria-labelledby="card-\w+">(.*?)</article>',
                       page, re.S)
    return {key: body for key, body in found}


def expected_body(name, needs, monthly, setup):
    return '\r\n'.join([
        'Hi Sean,', '',
        f'I\u2019m interested in the proposed {name} package.',
        f'Needs: {needs}',
        f'Monthly: ${monthly} CAD + GST',
        f'One-time setup: ${setup} CAD + GST', '',
        'Business name:', 'Questions:',
    ])


class PackagesPage(unittest.TestCase):
    def test_metadata_and_canonical(self):
        page = read(REL)
        metas = {a.get('name') or a.get('property'): a.get('content', '')
                 for tag, a in Elements(page).nodes if tag == 'meta'}
        self.assertIn(f'<link rel="canonical" href="{URL}">', page)
        self.assertEqual(metas['og:url'], URL)
        self.assertEqual(metas['format-detection'], 'telephone=no')
        self.assertEqual(metas['og:type'], 'website')
        self.assertNotIn('noindex', page)
        for key in ('description', 'og:description'):
            for text in ('$149', '$399', '$599', 'a month plus setup', 'CAD + GST', 'Enquiries only'):
                self.assertIn(text, metas[key], key)
        self.assertIn('<html lang="en-CA">', page)
        self.assertEqual(
            re.search(r'<title>(.*?)</title>', page).group(1),
            'Proposed AI Help Packages for Small Businesses | AiVic')

    def test_chrome_transform_registered_in_memory(self):
        build = chrome()
        page = read(REL)
        self.assertIn(REL, build['PAGES'], 'packages/index.html must be registered in build_chrome.PAGES')
        self.assertEqual(build['PAGES'][REL], ('services', ROUTE, None))
        self.assertEqual(page.count('<!-- AIVIC-CHROME:START'), 1)
        self.assertIn(build['FONT_LINK'], page)
        generated, _ = build['transform'](REL, page)
        again, _ = build['transform'](REL, generated)
        self.assertEqual(generated, again, 'chrome transform must be idempotent')
        self.assertEqual(main_of(generated), main_of(page))
        self.assertIn('<script id="packages-selector">', generated)
        self.assertIn('<script id="aivic-chrome-js">', generated)

    def test_single_h1_and_unique_ids(self):
        page = read(REL)
        nodes = Elements(page).nodes
        self.assertEqual(sum(tag == 'h1' for tag, _ in nodes), 1)
        ids = [a['id'] for _, a in nodes if 'id' in a]
        self.assertEqual(len(ids), len(set(ids)))
        for required in ('main', 'compare-title', 'card-starter', 'card-front', 'card-business',
                         'ask-starter', 'ask-front', 'ask-business', 'chooser', 'tier-hint',
                         'selected-package', 'monthly', 'setup', 'enquiry', 'related-title'):
            self.assertIn(required, ids)

    def test_three_cards_with_fixed_prices(self):
        page = read(REL)
        found = cards(page)
        self.assertEqual(list(found), ['starter', 'front', 'business'])
        for key, (name, monthly, setup) in PRICES.items():
            card = found[key]
            text = words(card)
            self.assertIn(f'<h3 id="card-{key}">{name}</h3>', card)
            self.assertIn(name, text)
            self.assertIn(f'${monthly} / month', text)
            self.assertIn(f'Plus ${setup} one-time setup CAD + GST · proposed', text)

    def test_cumulative_card_contents_and_added_markers(self):
        found = cards(read(REL))
        for key, items in CARD_ITEMS.items():
            with self.subTest(card=key):
                listed = [words(li).replace(' Added', '')
                          for li in re.findall(r'<li class="pk-\w+">(.*?)</li>', found[key], re.S)]
                self.assertEqual(listed, items)
                self.assertEqual(found[key].count('<span>Added</span>'), ADDED[key])
        self.assertIn('Everything in Starter, plus more', words(found['front']))
        self.assertIn('Everything in Front Desk, plus more', words(found['business']))

    def test_ask_buttons_and_fallback_drafts_decode(self):
        page = read(REL)
        by_id = {a['id']: a for _, a in Elements(page).nodes if 'id' in a}
        needs = {'starter': 'To discuss', 'front': 'To discuss', 'business': 'To discuss'}
        for key, (name, monthly, setup) in PRICES.items():
            with self.subTest(draft=key):
                href = by_id['ask-' + key]['href']
                url = urlsplit(href)
                self.assertEqual((url.scheme, url.path), ('mailto', MAIL))
                query = parse_qs(url.query)
                self.assertEqual(query['subject'][0], f'Proposed AiVic package enquiry \u2014 {name}')
                self.assertEqual(query['body'][0], expected_body(name, needs[key], monthly, setup))
        self.assertEqual(by_id['enquiry']['href'], by_id['ask-starter']['href'])

    def test_no_script_chooser_hidden_and_default_starter(self):
        page = read(REL)
        by_id = {a['id']: a for _, a in Elements(page).nodes if 'id' in a}
        self.assertIn('hidden', by_id['chooser'])
        self.assertIn('checked', by_id['plan-starter'])
        for key in ('front', 'business'):
            self.assertNotIn('checked', by_id['plan-' + key])
        self.assertEqual(words(re.search(r'<div aria-live="polite".*?</div>', page, re.S).group(0)),
                         'Starter · proposed package $149 per month + $199 one-time setup, CAD + GST')

    def test_selector_constants_match_cards(self):
        page = read(REL)
        script = page.split('<script id="packages-selector">', 1)[1].split('</script>', 1)[0]
        for key, (name, monthly, setup) in PRICES.items():
            self.assertIn(f"{key}: {{name: '{name}', monthly: {monthly}, setup: {setup}}}", script)
        self.assertIn("const ORDER = ['starter', 'front', 'business'];", script)
        needs = dict(zip(['text', 'chat', 'phone', 'email', 'quotes', 'summary'],
                         ['starter', 'starter', 'front', 'business', 'business', 'business']))
        for need, tier in needs.items():
            self.assertIn(f"'{need}', '", script)
            self.assertIn(f'data-need="{need}"', read(REL))
        self.assertIn("'Daily summary', 'business'", script)
        self.assertIn("'Missed call text back', 'starter'", script)

    def test_chooser_controls_are_labelled(self):
        page = read(REL)
        chooser = page.split('<section class="pk-demo"', 1)[1].split('</section>', 1)[0]
        nodes = Elements(chooser).nodes
        inputs = [a for tag, a in nodes if tag == 'input']
        self.assertEqual(len(inputs), 9)  # six needs and three packages
        for inp in inputs:
            self.assertIn(f'id="{inp["id"]}"', chooser)
            self.assertRegex(chooser, r'<label class="pk-choice">\s*<input[^>]*id="' + inp['id'] + '"')
        self.assertEqual(sum(tag == 'fieldset' for tag, _ in nodes), 2)
        self.assertEqual(sum(tag == 'legend' for tag, _ in nodes), 2)
        self.assertEqual(sum(a.get('name') == 'package' for _, a in nodes), 3)
        ids = {a['id'] for _, a in Elements(page).nodes if 'id' in a}
        self.assertIn('tier-hint', ids)

    def test_links_resolve_and_contacts_are_fixed(self):
        page = read(REL)
        ids = {a['id'] for _, a in Elements(page).nodes if 'id' in a}
        links = [a for tag, a in Elements(page).nodes if tag == 'a']
        self.assertGreater(len(links), 5)
        for link in links:
            href = link.get('href', '')
            if href.startswith('#'):
                self.assertIn(href[1:], ids, href)
            elif href.startswith('tel:'):
                self.assertEqual(href, PHONE_TEL)
            elif href.startswith('mailto:'):
                self.assertEqual(urlsplit(href).path, MAIL)
            elif href.startswith('/'):
                path, _, fragment = href.partition('#')
                target = ROOT / path.strip('/') / 'index.html' if path.strip('/') else ROOT / REL
                self.assertTrue(target.is_file(), href)
        tels = {a['href'] for a in links if a.get('href', '').startswith('tel:')}
        self.assertEqual(tels, {PHONE_TEL})
        for name in ('/website-refresh/', '/ai-receptionist-demos/', '/email-admin-assistant/'):
            self.assertIn(name, [a.get('href') for a in links])

    def test_accessibility_attributes(self):
        page = read(REL)
        nodes = Elements(page).nodes
        by_id = {a['id']: a for _, a in nodes if 'id' in a}
        self.assertEqual(by_id['main']['tabindex'], '-1')
        self.assertIn('href="#main"', page)
        for tag, attrs in nodes:
            if tag == 'img':
                self.assertIn('alt', attrs)
        self.assertEqual(by_id['tier-hint']['id'], 'tier-hint')
        self.assertIn('aria-describedby="tier-hint"', page)
        self.assertIn('aria-live="polite" aria-atomic="true"', page)
        self.assertIn(':focus-visible', page)
        self.assertNotIn('tabindex="', page.replace('tabindex="-1"', ''))
        self.assertIn('<a class="skip" href="#main">Skip to content</a>', page)

    def test_prohibited_content_and_behaviour(self):
        page = read(REL)
        main = main_of(page)
        footer = footer_of(page)
        visible = words(main) + ' ' + words(footer)
        self.assertIsNone(re.search(FORBIDDEN, visible, re.I), visible[:120])
        self.assertLessEqual(set(re.findall(r'\$[\d,]*\d', visible)), ALLOWED_PRICES)
        self.assertNotIn('starting at', visible.lower())
        for forbidden in ('fetch(', 'XMLHttpRequest', 'localStorage', 'sessionStorage', 'sendBeacon',
                          'document.write', 'innerHTML', 'eval('):
            self.assertNotIn(forbidden, main + page.split('</main>', 1)[1])
        self.assertNotIn('<form', page)
        self.assertNotIn('<iframe', page)
        for tag, attrs in Elements(page).nodes:
            if tag == 'script':
                self.assertNotIn('src', attrs)
        mail = {urlsplit(a['href']).path for tag, a in Elements(page).nodes
                if tag == 'a' and a.get('href', '').startswith('mailto:')}
        self.assertEqual(mail, {MAIL})


if __name__ == '__main__':
    unittest.main()
