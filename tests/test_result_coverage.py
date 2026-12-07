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
