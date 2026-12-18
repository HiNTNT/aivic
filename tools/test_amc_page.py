"""Offline Automated Marketing Campaigns page checks."""
import re
import unittest
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from test_receptionist_demos import Elements

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / 'automated-marketing-campaigns/index.html'
URL = 'https://aivic.ca/automated-marketing-campaigns/'
FONT = ('https://fonts.googleapis.com/css2?family=Manrope:wght@400..800'
        '&family=Space+Mono:wght@400;700&display=swap')
PRICE = (r'\$\s?\d|\d\s?\$|[€£¥]|\b(CAD|USD|GST)\b|\d\s?dollars?\b'
         r'|\bprice|\bpricing|per month|/month')


def words(markup):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', markup)).split())


class AutomatedMarketingPage(unittest.TestCase):
    def setUp(self):
        self.assertTrue(PAGE.exists())
        self.page = PAGE.read_text(encoding='utf-8')
        self.nodes = Elements(self.page).nodes
        self.main = self.page.split('<main id="main" tabindex="-1">', 1)[1].split('</main>', 1)[0]
        self.by_id = {a['id']: a for _, a in self.nodes if 'id' in a}

    def quote(self):
        url = urlsplit(self.by_id['quote-link']['href'])
        self.assertEqual((url.scheme, url.path), ('mailto', 'sean@aivic.ca'))
        return parse_qs(url.query)

    def test_document_metadata_and_chrome(self):
        page = self.page
        self.assertIn('<html lang="en-CA">', page)
        self.assertIn(f'<link rel="canonical" href="{URL}">', page)
        self.assertIn(f'<meta property="og:url" content="{URL}">', page)
        self.assertIn('<title>Automated Marketing Campaigns', page)
        for name in ('name="viewport"', 'name="description"', 'property="og:title"',
                     'property="og:description"', 'content="telephone=no"'):
            self.assertIn(name, page)
        self.assertIn(f'<link href="{FONT}" rel="stylesheet">', page)
        self.assertEqual(sum(tag == 'h1' for tag, _ in self.nodes), 1)
        ids = [a['id'] for _, a in self.nodes if 'id' in a]
        self.assertEqual(len(ids), len(set(ids)))
        for tag, a in self.nodes:
            if tag == 'a' and a.get('href', '').startswith('#'):
                self.assertIn(a['href'][1:], self.by_id)
        self.assertEqual(page.count('<!-- AIVIC-CHROME:START'), 1)
        self.assertEqual(page.count('<!-- AIVIC-CHROME:END -->'), 1)
        self.assertIn('<a class="hub-tab is-active" aria-current="true" '
                      'href="/ai-consultant-victoria-bc/">', page)
        # Services hub is active (aria-current="true"); exactly one subtab is current.
        self.assertEqual(page.count('aria-current="page"'), 1)
        self.assertIn('<a class="hub-subtab is-active" aria-current="page" '
                      'href="/automated-marketing-campaigns/">', page)
        self.assertNotIn('is-active" aria-current="page" href="/website-refresh/"', page)

    def test_quote_and_telephone(self):
        query = self.quote()
        self.assertEqual(query['subject'], ['Automated marketing campaigns quote request'])
        body = query['body'][0]
        self.assertTrue(body.startswith('Automated marketing campaigns quote request'))
        for prompt in ('Business name', 'Type of enquiry', 'Current follow-up',
                       'Opt-in process', 'Preferred call time'):
            self.assertRegex(body, prompt + r':\r\n')
        self.assertIn('href="tel:+17784035597">Call 778-403-5597</a>', self.main)

    def test_static_demo_and_copy(self):
        for index, state in enumerate(('sent', 'scheduled', 'scheduled', 'scheduled')):
            self.assertEqual(self.by_id[f'amc-step-{index}']['data-state'], state)
            self.assertNotIn('hidden', self.by_id[f'amc-mail-{index}'])
            self.assertIn('hidden', self.by_id[f'amc-pick-{index}'])
        self.assertEqual(re.findall(r'<p class="amc-time">([^<]+)</p>', self.main),
                         ['Immediately', '+1 day', '+3 days', '+7 days'])
        mails = re.findall(r'<article class="amc-mail".*?</article>', self.main, re.S)
        self.assertEqual(len(mails), 4)
        for mail in mails:
            for part in ('From:', 'Subject:', 'Hi Robin', '.example', 'unsubscribe',
                         '[Fictional business address]'):
                self.assertIn(part, mail)
        copy = words(self.main)
        for part in ('FICTIONAL · Nothing is sent', 'opt-out handling', 'honours withdrawal',
                     'You approve the wording, timing and recipients before anything goes out',
                     'consent records', 'Only opted-in customers', 'Quote on request',
                     'quote after a short call', 'Customer replies', 'Customer books',
                     'Customer opts out', 'Reset'):
            self.assertIn(part, copy)
        self.assertIn('hidden', self.by_id['amc-controls'])
        self.assertEqual(self.by_id['amc-status']['role'], 'status')
        self.assertEqual(self.by_id['amc-status']['aria-live'], 'polite')
        # Only the page's own <style> counts; shared chrome must not satisfy these.
        self.assertLess(self.page.index('<style>'), self.page.index('<style id="aivic-chrome">'))
        own_css = self.page.split('<style>', 1)[1].split('</style>', 1)[0]
        self.assertIn(':focus-visible', own_css)
        self.assertIn('prefers-reduced-motion: reduce', own_css)

    def test_demo_polish(self):
        page = self.page
        self.assertIn('>Preview first email</button>', self.main)
        self.assertNotIn('Preview Immediately email', page)
        for key in ('amc-reply', 'amc-book', 'amc-optout'):
            self.assertEqual(self.by_id[key]['aria-pressed'], 'false')
        self.assertIn('hidden', self.by_id['amc-preview-note'])
        self.assertIn('>Not sent. This is the message that would have gone out.</p>', self.main)
        self.assertIn('amc-preview-note', self.main.split('class="amc-mails"', 1)[1])
        self.assertRegex(page, r'\.amc-time \{[^}]*\.78rem')
        self.assertRegex(page, r'\.amc-badge \{[^}]*\.78rem')
        self.assertRegex(page, r'\.amc-demo \.amc-label \{[^}]*\.78rem')
        self.assertNotRegex(page, r'\.amc-time \{[^}]*\.72rem')
        self.assertNotRegex(page, r'\.amc-badge \{[^}]*\.72rem')

    def test_no_prices(self):
        visible = re.sub(r'<(style|script)\b.*?</\1>', ' ', self.page, flags=re.S)
        metadata = ' '.join(a.get('content', '') for tag, a in self.nodes if tag == 'meta')
        draft = unquote(self.by_id['quote-link']['href'])
        for text in (words(visible), metadata, draft):
            self.assertNotRegex(text, re.compile(PRICE, re.I))

    def test_offline(self):
        for tag, a in self.nodes:
            if tag == 'script':
                self.assertNotIn('src', a)
            for key in ('src', 'srcset', 'poster', 'action', 'data'):
                if key in a:
                    self.assertRegex(a[key], r'^/(?!/)')
            # Canonical is metadata, not a resource request.
            if tag == 'link' and a.get('rel') != 'canonical' and a['href'] != FONT:
                self.assertRegex(a['href'], r'^/(?!/)')
            self.assertNotIn(tag, ('iframe', 'form', 'object', 'embed'))
        self.assertNotRegex(self.page, r'@import|url\(\s*[\'"]?(https?:)?//')
        scripts = ' '.join(re.findall(r'<script\b[^>]*>(.*?)</script>', self.page, re.S))
        self.assertNotRegex(scripts, r'\bfetch\b|XMLHttpRequest|WebSocket|EventSource|sendBeacon|'
                                     r'\bimport\s*\(|new Image|localStorage|sessionStorage|'
                                     r'indexedDB|\.cookie')


if __name__ == '__main__':
    unittest.main()
