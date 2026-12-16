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
        for label in ['15–30 emails', '15 minutes', 'data-feedback="photos"', 'data-feedback="length"',
                      'id="approve-rule"', 'id="training-exception"', 'id="reset-training"', 'warranty',
                      'id="enquiry"', 'id="reply"', 'id="reminder"', 'mailto:sean@aivic.ca?subject=']:
            self.assertIn(label,page)
