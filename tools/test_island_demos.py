"""Check the published paths, not just the source data used to build them."""
import unittest
from pathlib import Path

from test_receptionist_demos import Elements

ROOT = Path(__file__).resolve().parent.parent
BASE = '/website-refresh/demos/'
SLUGS = ['westshore-timber', 'marigold-studio', 'wildwake', 'hearth-and-grain', 'ridgeline-cycles']


class IslandDemos(unittest.TestCase):
    def test_both_collages_link_to_all_five_sites(self):
        for page in ('index.html', 'website-refresh/index.html'):
            html = (ROOT / page).read_text()
            art = html.split('<nav class="island-art"', 1)[1].split('</nav>', 1)[0]
            links = [a for tag, a in Elements(art).nodes if tag == 'a']
            self.assertCountEqual([a['href'] for a in links], [BASE+s+'/' for s in SLUGS])
            self.assertTrue(all(a.get('aria-label') for a in links))
            self.assertIn('/website-refresh/collage.css', html)
        self.assertIn('id="demos"', html)

    def test_five_page_navigation_and_local_images(self):
        for slug in SLUGS:
            folder = ROOT / BASE.strip('/') / slug
            pages = list(folder.rglob('index.html'))
            self.assertEqual(len(pages), 5, slug)
            routes = {'/' + str(p.parent.relative_to(ROOT)) + '/' for p in pages}
            for page in pages:
                with self.subTest(page=page):
                    html = page.read_text()
                    nodes = Elements(html).nodes
                    links = {a['href'].split('#')[0] for tag, a in nodes if tag == 'a'}
                    self.assertEqual(links, routes | {'/website-refresh/'})
                    self.assertIn('href="/website-refresh/#demos"', html)
                    self.assertIn('Fictional demo', html)
                    self.assertTrue(any(tag == 'meta' and a.get('name') == 'robots' and
                                        'noindex' in a['content'] for tag, a in nodes))
                    for tag, a in nodes:
                        if tag == 'img':
                            self.assertTrue(a['src'].startswith(BASE+'images/'))
                            self.assertTrue((ROOT / a['src'][1:]).is_file())

    def test_service_previews_and_styles_are_deployable(self):
        deploy = (ROOT / '.cpanel.yml').read_text().split()
        self.assertIn('service-art.css', deploy)
        self.assertIn('website-refresh', deploy)
        for slug in ('packages', 'automated-marketing-campaigns', 'ai-website-chat',
                     'google-review-automation', 'missed-call-text-back'):
            html = (ROOT / slug / 'index.html').read_text()
            self.assertIn(slug, deploy)
            self.assertIn('/service-art.css', html)
            self.assertIn(f'/{slug}/service-preview.webp', html)
            self.assertTrue((ROOT / slug / 'service-preview.webp').is_file())
            target, = [a['href'] for tag, a in Elements(html).nodes
                       if tag == 'a' and a.get('class') == 'service-preview']
            self.assertTrue(target.startswith('#'))
            self.assertIn(f'id="{target[1:]}"', html)
