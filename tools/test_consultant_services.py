"""Content and arithmetic checks for the consultant-page service menu."""
import re
import hashlib
import xml.etree.ElementTree as ET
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
        self.assertEqual([x[0] for x in rows[:len(expected)]], [x[0] for x in expected])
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

    def test_research_hero_has_responsive_images_and_qualified_claims(self):
        page = self.page()
        figure = re.search(r'<figure class="research-hero".*?</figure>', page, re.S)
        self.assertIsNotNone(figure, 'Add the Christmas-style time-saving hero image')
        if not figure:
            return
        markup = figure.group(0)
        self.assertIn('<picture>', markup)
        self.assertIn('media="(max-width:620px)"', markup)
        self.assertIn('alt="', markup)
        self.assertIn('not an AiVic result or guarantee', markup)
        self.assertIn('after approved content and access are ready', markup)
        self.assertLess(page.index('id="services-research-title"'), page.index('<figure class="research-hero"'))
        self.assertLess(page.index('<figure class="research-hero"'), page.index('<cite>The Growth Gap</cite>'))
        for variant, dimensions in [('desktop', ('1600', '900')), ('mobile', ('800', '1200'))]:
            source = ROOT / 'tools' / ('consultant-hero-' + variant + '.svg')
            self.assertTrue(source.is_file(), 'Keep the editable hero artwork: ' + variant)
            if not source.is_file():
                continue
            svg = ET.parse(source).getroot()
            self.assertEqual((svg.attrib['width'], svg.attrib['height']), dimensions)
            visible = ' '.join(' '.join(svg.itertext()).split())
            for phrase in ['5.7', 'Canadian micro-firms', 'Selected services', 'ready next day', 'not AiVic results or a guarantee']:
                self.assertIn(phrase, visible)
            for forbidden in ['5.4', 'CFIB', '$199', '$399', '$259']:
                self.assertNotIn(forbidden, visible)
            image = ROOT / 'ai-consultant-victoria-bc' / ('time-back-hero-' + variant + '.jpg')
            self.assertTrue(image.is_file(), 'Export the working hero image: ' + variant)
            if image.is_file():
                data = image.read_bytes()
                self.assertEqual(data[:2], b'\xff\xd8')
                version = hashlib.sha256(data).hexdigest()[:12]
                self.assertIn(image.name + '?v=' + version, markup)

    def test_hintnt_has_a_reviewed_demand_research_overview_and_seven_day_setup(self):
        page = self.page()
        row = re.search(r'<tr id="service-hintnt"[^>]*>(.*?)</tr>', page, re.S)
        self.assertIsNotNone(row, 'Add HiNTNT with the requested seven-day setup')
        if row:
            text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', row.group(1))).split())
            self.assertIn('HiNTNT', text)
            self.assertIn('public conversations', text)
            self.assertIn('human review', text)
            self.assertIn('Estimate after scoping', text)
            setup = re.search(r'<td class="service-setup"[^>]*>.*?<strong>(.*?)</strong>', row.group(1), re.S)
            self.assertIsNotNone(setup, 'HiNTNT needs a setup value')
            if setup:
                self.assertEqual(setup.group(1), '7 days')
            self.assertNotIn('Rocket Doctor', text)
        self.assertTrue('href="#service-hintnt"' in page, 'Add the HiNTNT menu shortcut')

    def test_automated_content_services_have_requested_setup_windows(self):
        page = self.page()
        expected = {
            'service-content-posting': ('Automated Content Gen & Posting', '2 days'),
            'service-video': ('Automated Video Content Creation', '24 hours'),
        }
        for key, (name, timing) in expected.items():
            with self.subTest(service=key):
                row = re.search(r'<tr id="' + key + r'"[^>]*>(.*?)</tr>', page, re.S)
                self.assertIsNotNone(row, 'Add the requested service: ' + name)
                if row:
                    text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', row.group(1))).split())
                    self.assertIn(name, text)
                    setup = re.search(r'<td class="service-setup"[^>]*>.*?<strong>(.*?)</strong>', row.group(1), re.S)
                    self.assertIsNotNone(setup, 'Add a nonempty setup estimate: ' + name)
                    if setup:
                        self.assertEqual(setup.group(1), timing)
                    self.assertIn('Estimate after scoping', text)
                    self.assertIn('href="#' + key + '"', page)

    def test_requested_services_have_next_day_setup(self):
        page = self.page()
        for key in ['service-email', 'service-followup', 'service-chat', 'service-content']:
            with self.subTest(service=key):
                row = re.search(r'<tr id="' + key + r'"[^>]*>(.*?)</tr>', page, re.S)
                self.assertIsNotNone(row, 'Missing service row: ' + key)
                if row:
                    setup = re.search(r'<td class="service-setup"[^>]*>(.*?)</td>', row.group(1), re.S)
                    self.assertIsNotNone(setup, 'Missing setup cell: ' + key)
                    if setup:
                        value = re.search(r'<strong>(.*?)</strong>', setup.group(1), re.S)
                        self.assertIsNotNone(value, 'Missing setup value: ' + key)
                        if value:
                            self.assertEqual(value.group(1), 'next day')

    def test_existing_assessment_price_and_guarantee_are_preserved(self):
        page = self.page()
        self.assertIn('Regular price: $999 CAD + GST.', page)
        self.assertIn('first 3 businesses', page)
        self.assertIn('Based on recommendations, not guaranteed implementation results', page)


if __name__ == '__main__':
    unittest.main()
