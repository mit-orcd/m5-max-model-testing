"""Regression checks for published operations evidence and navigation."""
import copy
import json
from pathlib import Path
import sys
import unittest
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from operations_core import load_suite
from operations_report import case_details, integrated


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag == 'a':
            self.links.append(attrs.get('href', ''))


class OperationsReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases, cls.catalog, cls.keys = load_suite()
        cls.results = ROOT / 'docs/results-strix'
        cls.saved_run = json.loads((cls.results / 'operations/2026-12-01/inkling2-mini.json').read_text())

    def test_all_cases_include_verified_prompt_expected_and_response(self):
        page = case_details(self.saved_run, self.keys)
        self.assertEqual(page.count('Exact prompt sent to the model'), 48)
        self.assertEqual(page.count('Expected answer and scoring criteria'), 48)
        self.assertEqual(page.count('<h4>Model response</h4>'), 48)
        self.assertIn('PASS', page)
        self.assertIn('FAIL', page)

    def test_changed_prompt_rejected(self):
        run = copy.deepcopy(self.saved_run)
        run['attempts'][0]['prompt_sha256'] = 'incorrect'
        with self.assertRaisesRegex(ValueError, 'prompt hash'):
            case_details(run, self.keys)

    def test_changed_suite_rejected(self):
        cases = copy.deepcopy(self.cases)
        cases[0]['task'] += ' changed'
        with self.assertRaisesRegex(ValueError, 'suite manifest'):
            case_details(self.saved_run, self.keys, cases, self.catalog)

    def test_response_is_escaped(self):
        run = copy.deepcopy(self.saved_run)
        run['attempts'][0]['response'] = '<script>alert(1)</script>'
        page = case_details(run, self.keys)
        self.assertNotIn('<script>', page)
        self.assertIn('&lt;script&gt;', page)

    def test_overview_links_resolve_and_all_attempts_visible(self):
        card, page = integrated(self.results, {})
        parsed = Links()
        parsed.feed(page)
        self.assertIn('resilience', parsed.ids)
        expected_attempts = sum(len(json.loads(p.read_text())['attempts'])
                                for p in (self.results / 'operations').glob('*/*.json'))
        self.assertEqual(page.count('Exact prompt sent to the model'), expected_attempts)
        for href in parsed.links:
            if href.startswith('#') and href != '#top':
                self.assertIn(href[1:], parsed.ids)
            elif not href.startswith(('https:', '#')):
                self.assertTrue((self.results / href).is_file(), href)
        self.assertIn('models-operations.html#resilience', card)


if __name__ == '__main__':
    unittest.main()
