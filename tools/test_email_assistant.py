from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class EmailAssistant(unittest.TestCase):
    def test_publishing(self):
        page = (ROOT / 'email-admin-assistant/index.html').read_text()
        self.assertNotIn('noindex', page)
        self.assertIn('https://aivic.ca/email-admin-assistant/', page)
        self.assertIn('https://aivic.ca/email-admin-assistant/', (ROOT / 'sitemap.xml').read_text())
        self.assertIn(' email-admin-assistant ', (ROOT / '.cpanel.yml').read_text())
        self.assertIn('href="/email-admin-assistant/"', (ROOT / 'ai-consultant-victoria-bc/index.html').read_text())

    def test_training(self):
        page = (ROOT / 'email-admin-assistant/index.html').read_text()
        for label in ['15–30 emails', '15 minutes', '/email-admin-assistant/demo/',
                      'id="enquiry"', 'id="reply"', 'id="reminder"', 'mailto:sean@aivic.ca?subject=']:
            self.assertIn(label,page)
        self.assertNotIn('fence repair', page.lower())

    def test_westshore_inbox(self):
        import json
        from collections import Counter
        demo = (ROOT / 'email-admin-assistant/demo/index.html').read_text()
        records = json.loads(demo.split('id="messages">')[1].split('</script>')[0])
        self.assertEqual([m['id'] for m in records], [f'SNOW-{i:02}' for i in range(1,21)])
        self.assertEqual(Counter(m['category'] for m in records), {
            'snow-removal':10,'bill':2,'spam':2,'spring-cancellation':1,
            'landscaping-quote':3,'lawn-care-quote':2})
        for m in records:
            self.assertTrue(m['body'] and m['expected_handling'])
        self.assertIn("default-src 'none'",demo)
        self.assertNotIn('fetch(',demo)
        self.assertNotIn('getUserMedia',demo)
