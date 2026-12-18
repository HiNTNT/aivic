"""Services navigation regression checks, parsed from the real page markup.

Offline and stdlib only. Run from the repo root:
    python3 -m unittest discover -s tools -p 'test_service_navigation.py'

Expectations are fixed literals below. build_chrome.py is deliberately NOT imported,
so the generator tables cannot be used to grade their own output.
"""
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEASONAL_DIR = 'santa-hotline'
PHONE_TEL = 'tel:+17784035597'
TOGGLE_LABEL = 'Services'

# The six new service pages: (route, label as shown in the menus).
NEW_SERVICES = [
    ('/website-refresh/', 'Website Refresh'),
    ('/automated-marketing-campaigns/', 'Automated Campaigns'),
    ('/packages/', 'Packages'),
    ('/missed-call-text-back/', 'Missed Call Text Back'),
    ('/ai-website-chat/', 'AI Website Chat'),
    ('/google-review-automation/', 'Google Review Automation'),
]
# Existing demo and email pages: must still appear once in every menu and hub.
EXISTING_SERVICES = [
    ('/ai-receptionist-demos/', 'Receptionist demos'),
    ('/email-admin-assistant/', 'Email & Admin Assistant'),
]
# Service offers in the services hub must still lead with the phone demo, then email.
SERVICE_ORDER_START = ['/ai-receptionist-demos/', '/email-admin-assistant/']

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta',
        'source', 'track', 'wbr', 'path', 'circle', 'rect', 'line', 'polyline',
        'polygon', 'ellipse', 'use'}


class Node:
    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = {k: (v or '') for k, v in attrs}
        self.children = []  # Node or str


class Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node('#root', [])
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def parse(text):
    builder = Builder()
    builder.feed(text)
    builder.close()
    return builder.root


def walk(node):
    for child in node.children:
        if isinstance(child, Node):
            yield child
            yield from walk(child)


def text_of(node):
    parts = []

    def collect(n):
        for child in n.children:
            if isinstance(child, str):
                parts.append(child)
            else:
                collect(child)

    collect(node)
    return ' '.join(''.join(parts).split())


def classes(node):
    return node.attrs.get('class', '').split()


def pairs(container):
    """(href, label, anchor) for each link; label is the text of its first span."""
    out = []
    for a in walk(container):
        if a.tag != 'a':
            continue
        spans = [n for n in walk(a) if n.tag == 'span']
        label = text_of(spans[0]) if spans else text_of(a)
        out.append((a.attrs.get('href', ''), label, a))
    return out


class Page:
    def __init__(self, path):
        self.rel = path.relative_to(ROOT).as_posix()
        self.route = '/' if path.parent == ROOT else f'/{path.parent.name}/'
        self.dom = parse(path.read_text(encoding='utf-8'))

    def nodes(self, cls):
        return [n for n in walk(self.dom) if cls in classes(n)]

    def by_id(self, ident):
        return [n for n in walk(self.dom) if n.attrs.get('id') == ident]


def nonseasonal_page_paths():
    paths = [ROOT / 'index.html']
    paths += sorted(p for p in ROOT.glob('*/index.html')
                    if p.parent.name not in ('tools', SEASONAL_DIR))
    return paths


class ServiceNavigation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = [Page(p) for p in nonseasonal_page_paths()]

    def services_pages(self):
        """Pages whose active top-level hub tab is labelled Services (parsed from markup)."""
        out = []
        for page in self.pages:
            tops = page.nodes('hub-top')
            if len(tops) != 1:
                continue
            active = [label for _, label, a in pairs(tops[0]) if 'is-active' in classes(a)]
            if active == ['Services']:
                out.append(page)
        return out

    def test_new_and_existing_service_routes_have_pages(self):
        for route, _ in NEW_SERVICES + EXISTING_SERVICES:
            with self.subTest(route=route):
                self.assertTrue((ROOT / route.strip('/') / 'index.html').is_file())

    def test_each_page_has_one_menu_pair_and_one_hub_subnav(self):
        for page in self.pages:
            with self.subTest(page=page.rel):
                self.assertEqual(len(page.by_id('sh-mega')), 1, 'sh-mega count')
                self.assertEqual(len(page.by_id('sh-mobile')), 1, 'sh-mobile count')
                self.assertEqual(len(page.nodes('hub-sub')), 1, 'hub-sub count')

    def test_desktop_toggle_is_labelled_services(self):
        for page in self.pages:
            with self.subTest(page=page.rel):
                toggles = [n for n in walk(page.dom) if 'data-explore-toggle' in n.attrs]
                self.assertEqual(len(toggles), 1, 'toggle count')
                self.assertEqual(text_of(toggles[0]), TOGGLE_LABEL, 'toggle label')

    def test_new_and_existing_services_once_in_desktop_and_mobile_menus(self):
        for page in self.pages:
            for menu_name, menu_id in (('desktop', 'sh-mega'), ('mobile', 'sh-mobile')):
                menus = page.by_id(menu_id)
                if len(menus) != 1:
                    continue  # reported by test_each_page_has_one_menu_pair_and_one_hub_subnav
                found = [(href, label) for href, label, _ in pairs(menus[0])]
                for route, label in NEW_SERVICES + EXISTING_SERVICES:
                    with self.subTest(page=page.rel, menu=menu_name, route=route):
                        self.assertEqual(found.count((route, label)), 1,
                                         f'"{label}" pair count is not 1')

    def test_services_hub_pages_include_the_six_new_pages(self):
        routes = {p.route for p in self.services_pages()}
        for route, _ in NEW_SERVICES:
            with self.subTest(route=route):
                self.assertIn(route, routes, 'page not detected as a services hub page')

    def test_services_hub_subnav_lists_each_service_once_with_own_path_active(self):
        for page in self.services_pages():
            with self.subTest(page=page.rel):
                links = pairs(page.nodes('hub-sub')[0])
                for route, label in NEW_SERVICES + EXISTING_SERVICES:
                    with self.subTest(route=route):
                        count = sum(1 for href, text, _ in links if (href, text) == (route, label))
                        self.assertEqual(count, 1, f'"{label}" pair count in .hub-sub is not 1')
                active = [(href, a) for href, _, a in links if 'is-active' in classes(a)]
                self.assertEqual(len(active), 1, 'need exactly one is-active sub link')
                href, anchor = active[0]
                self.assertEqual(href, page.route, 'active sub link is not the page path')
                self.assertEqual(anchor.attrs.get('aria-current'), 'page', 'aria-current')

    def test_services_offers_lead_with_phone_demo_then_email(self):
        for page in self.services_pages():
            with self.subTest(page=page.rel):
                hrefs = [href for href, _, _ in pairs(page.nodes('hub-sub')[0])]
                self.assertEqual(hrefs[:2], SERVICE_ORDER_START, 'first two service offers')

    def test_header_keeps_phone_call_link_once(self):
        for page in self.pages:
            with self.subTest(page=page.rel):
                calls = [a for a in page.nodes('sh-call') if a.tag == 'a'
                         and a.attrs.get('href') == PHONE_TEL]
                self.assertEqual(len(calls), 1, 'phone call link count')


if __name__ == '__main__':
    unittest.main()
