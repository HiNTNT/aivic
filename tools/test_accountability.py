"""Public simulation and route checks. No calls, messages or other providers."""
from pathlib import Path
import unittest
from xml.etree import ElementTree

ROOT=Path(__file__).resolve().parents[1]

class PublicCoach(unittest.TestCase):
    def test_landing(self):
        target=ROOT/'accountability-coach/index.html'
        self.assertTrue(target.is_file(),'Missing Coach landing page')
        page=target.read_text()
        for phrase in [
            '<h1>Your Proactive <span>Business Coach</span></h1>',
            '<p class="ac-text">From your first phone call in the morning to your end-of-day review, Coach is your intuitive guide, keeping you focused and accountable to yourself. It remembers the details, connects the dots and proactively identifies opportunities to make your life easier and your business smarter.</p>',
            '<a class="ac-action" href="/accountability-coach/demo/#briefing">Take a morning call <span',
            'https://aivic.ca/accountability-coach/', '/accountability-coach/demo/#briefing', 'Fictional', 'aria-current="page" href="/accountability-coach/"']:
            self.assertTrue(phrase in page,phrase)
        self.assertNotIn('noindex',page)
        urls=[n.text for n in ElementTree.parse(ROOT/'sitemap.xml').iter() if n.tag.endswith('}loc')]
        self.assertEqual(urls.count('https://aivic.ca/accountability-coach/'),1)
        self.assertIn(' accountability-coach ',(ROOT/'.cpanel.yml').read_text())
        for name in ['index.html','ai-consultant-victoria-bc/index.html']:
            self.assertIn('href="/accountability-coach/"',(ROOT/name).read_text().split('<!-- AIVIC-CHROME:END -->')[-1])

    def test_isolated_demo(self):
        folder=ROOT/'accountability-coach'
        self.assertEqual(sorted(str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file()),['demo/index.html','index.html'])
        page=(folder/'demo/index.html').read_text()
        for term in ['noindex',"connect-src 'none'",'Start over','End of day','Accountability dashboard','Fictional','demoRequest','Try']:
            self.assertTrue(term in page,term)
        for term in ['localhost','127.0.0.1','fetch(', 'localStorage','sessionStorage','<script src=', 'sqlite3','http://localhost']:
            self.assertFalse(term in page,term)
