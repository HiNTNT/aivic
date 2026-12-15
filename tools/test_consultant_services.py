"""Content and arithmetic checks for the consultant-page service menu."""
import re
import unittest
from html import unescape
from pathlib import Path
from test_receptionist_demos import Elements

ROOT = Path(__file__).resolve().parent.parent


class ConsultantServiceMenu(unittest.TestCase):
    def page(self):
        return (ROOT / 'ai-consultant-victoria-bc/index.html').read_text()

    def test_service_menu_has_overviews_savings_examples_and_setup_estimates(self):
        page = self.page()
        section = re.search(r'<section class="band service-menu".*?</section>', page, re.S)
        if section is None:
            self.fail('Add a service-menu comparison section to the consultant page')
            return
        markup = section.group(0)
        text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', markup)).split())
        self.assertIn('Planning examples, not measured averages', text)
        self.assertIn('not AiVic client results', text)
        self.assertIn('scoped separately from the AI Business Assessment', text)
        self.assertIn('Do not add these savings together', text)
        self.assertIn('Setup windows are provisional estimates', text)
        self.assertIn('Actual savings may be lower or zero', text)
        expected = [('service-phone', 60, 3), ('service-email', 75, 2),
                    ('service-followup', 30, 4), ('service-chat', 40, 3),
                    ('service-documents', 40, 4), ('service-content', 4, 30)]
        rows = re.findall(r'<tr id="(service-[^"]+)"[^>]*>(.*?)</tr>', markup, re.S)
        self.assertEqual([x[0] for x in rows], [x[0] for x in expected])
        for (key, volume, minutes), (actual_key, row) in zip(expected, rows):
            with self.subTest(service=key):
                total = volume * minutes
                hours, remainder = divmod(total, 60)
                label = str(hours) + (' hours' if hours != 1 else ' hour')
                if remainder:
                    label += ' ' + str(remainder) + ' minutes'
                self.assertIn(label + '/week', row)
                self.assertIn('scope="row"', row)
                self.assertIn('class="service-overview"', row)
                self.assertIn('class="service-setup"', row)
                self.assertTrue(bool(re.search(r'<th[^>]*>.*?<h3>.+?</h3>', row, re.S)))
        nodes = Elements(page).nodes
        ids = [a['id'] for tag, a in nodes if 'id' in a]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn('services', ids)
        for tag, attrs in Elements(markup).nodes:
            if tag == 'a' and attrs.get('href', '').startswith('#'):
                self.assertIn(attrs['href'][1:], ids)

    def test_canadian_research_is_cited_separately_from_workload_examples(self):
        page = self.page()
        match = re.search(r'<aside class="service-evidence".*?</aside>', page, re.S)
        self.assertIsNotNone(match, 'Add the verified Canadian research benchmark')
        if match is None:
            return
        research = match.group(0)
        text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', research)).split())
        for required in ['5.7 hours per week', 'November 2025', 'micro-firms',
                         '1,200 Canadian', '44%', 'September 2024',
                         'not hours saved', 'not an AiVic result or guarantee']:
            self.assertIn(required, text)
        self.assertIn('https://digitalasset.intuit.com/render/content/dam/intuit/sbseg/en_ca/blog/downloadable-assets/ebook/the-growth-gap-canada.pdf', research)
        self.assertIn('https://www.bdc.ca/globalassets/digizuite/51604-artificial-intelligence-imperative-canada-entrepreneurs.pdf', research)
        self.assertLess(page.index('class="service-evidence"'), page.index('class="services-table"'))

    def test_existing_assessment_price_and_guarantee_are_preserved(self):
        page = self.page()
        self.assertIn('Regular price: $999 CAD + GST.', page)
        self.assertIn('first 3 businesses', page)
        self.assertIn('Based on recommendations, not guaranteed implementation results', page)


if __name__ == '__main__':
    unittest.main()
