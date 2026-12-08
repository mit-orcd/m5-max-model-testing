import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from result_coverage import discover, render

class CoverageTests(unittest.TestCase):
    def test_operations_only_model_is_visible_without_invented_coding_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder=root/'operations/2026-12-01'; folder.mkdir(parents=True)
            (folder/'nemotron35-super-vl.json').write_text(json.dumps({'suite':'operations','complete':True,'attempts':[{}]*48}))
            self.assertEqual(discover(root), ['nemotron35-super-vl'])
            text=render(root, {'nemotron35-super-vl':'Nemotron 3.5 Super VL'}, lambda *_: None)
            self.assertIn('Nemotron 3.5 Super VL',text)
            self.assertIn('48 attempts — complete',text)
            self.assertIn('Not run',text)
            self.assertIn('models-operations.html#2026-12-01-nemotron35-super-vl',text)

    def test_new_target_and_legacy_result_are_discovered(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'pinned').mkdir()
            (root/'pinned/new-model-brutal-python.json').write_text('[]')
            self.assertEqual(discover(root), ['new-model'])
            self.assertIn('legacy/profile differs',render(root,{},lambda *_:None))

    def test_quality_uses_complete_mixed_temperature_trials(self):
        from make_report import quality_result
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / 'test-quality.json'
            row = {'target': 'test', 'case': 'quality', 'trials': 3, 'total': 18, 'passed': 12,
                   'results': {probe: [True, True, False] for probe in
                               ('arith', 'exact', 'json', 'primes', 'code', 'follow')}}
            path.write_text('generation log\n' + json.dumps([row], indent=2))
            self.assertEqual(quality_result(root, 'test'), row)
            row['results']['follow'].pop()
            path.write_text(json.dumps([row], indent=2))
            self.assertIsNone(quality_result(root, 'test'))

    def test_legacy_linux_perplexity_final_estimate_uses_wikitext_column(self):
        from unittest.mock import patch
        import make_report
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'test-perplexity.txt').write_text('Final estimate: PPL = 3.6301 +/- 0.07229')
            with patch.object(make_report, 'RESULTS', root), patch.object(make_report, 'MACHINE', {'id':'strix-halo'}):
                self.assertEqual(make_report.perplexity_scores('test'), (3.6301, None))
