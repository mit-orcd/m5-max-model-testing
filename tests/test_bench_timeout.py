import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import bench

class BenchTimeoutTests(unittest.TestCase):
    def test_default_and_override_reach_each_request_runner(self):
        for case in ['both','quality']:
            for flags,expected in [([],1200.0),(['--timeout','75'],75.0)]:
                with self.subTest(case=case,flags=flags), \
                     patch.object(sys,'argv',['bench.py','--target','gptoss','--case',case,'--json',*flags]), \
                     patch.object(bench,'run_target',return_value=[]) as speed, \
                     patch.object(bench,'run_quality',return_value={}) as quality, \
                     contextlib.redirect_stdout(io.StringIO()):
                    bench.main()
                    if case=='quality':
                        self.assertEqual(quality.call_args.args[1],expected)
                        speed.assert_not_called()
                    else:
                        self.assertEqual(speed.call_args.args[3],expected)
                        quality.assert_not_called()
