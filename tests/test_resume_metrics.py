"""Resume identity and trial alignment regressions, without model inference."""
import copy
import csv
import importlib.util
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import eval_code
import eval_python
import eval_bash
import eval_research
import make_report
from split_ceval import _subset

spec = importlib.util.spec_from_file_location("pinned_check", SCRIPTS / "check-pinned-result.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
PROFILE = {
    "pinned": True, "seed": 42, "c_std": "gnu11", "os": "test-os",
    "python": "3.12", "cc": "test-cc", "bash": "test-bash",
    "server": {"build": "test-build", "model_path": "/models/test.gguf",
               "n_ctx_per_slot": 16384, "total_slots": 1, "chat_template_sha": "abc123"},
}


def row_for(suite):
    names = checker.expected_tasks(suite)
    return {"target": "gptoss", "trials": 3, "harness": copy.deepcopy(PROFILE),
            "results": {n: ["pass"]*3 for n in names}, "total": 3*len(names), "passed": 3*len(names)}


class ResumeIdentityTests(unittest.TestCase):
    def check(self, row, suite="ceval", profile=PROFILE):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"result.json"
            p.write_text("progress\n"+json.dumps([row],indent=2))
            return checker.complete(p,"gptoss",suite,3,profile)

    def test_exact_tasks_for_every_supported_suite(self):
        for suite in (*checker.SUITES,"research"):
            with self.subTest(suite=suite):
                row=row_for(suite)
                self.assertTrue(self.check(row,suite))
                row["results"].pop(next(iter(row["results"])))
                row["total"]=row["passed"]=len(row["results"])*3
                self.assertFalse(self.check(row,suite))

    def test_wrong_suite_extra_and_renamed_tasks_rejected(self):
        self.assertFalse(self.check(row_for("ceval"),"chard"))
        for operation in ("extra","rename"):
            row=row_for("ceval")
            if operation=="rename":row["results"].pop(next(iter(row["results"])))
            row["results"]["not_a_suite_task"]=["pass"]*3
            row["total"]=row["passed"]=len(row["results"])*3
            self.assertFalse(self.check(row))
        self.assertFalse(self.check(row_for("ceval"),"unknown_suite"))

    def test_profile_changes_invalidate_resume(self):
        changes=[("seed",999),("c_std","c11"),("python","other-python"),
                 ("cc","other-compiler"),("bash","other-shell"),("os","other-host")]
        for field,value in changes:
            row=row_for("ceval");row["harness"][field]=value
            with self.subTest(field=field):self.assertFalse(self.check(row))
        for field,value in (("build","new-build"),("model_path","/models/other.gguf"),
                            ("n_ctx_per_slot",8192),("total_slots",8),("chat_template_sha","changed")):
            row=row_for("ceval");row["harness"]["server"][field]=value
            with self.subTest(field=field):self.assertFalse(self.check(row))
        expected=copy.deepcopy(PROFILE);expected["seed"]=999
        row=row_for("ceval");row["harness"]["seed"]=999
        self.assertTrue(self.check(row,profile=expected))

    def test_missing_profile_and_invalid_statuses_fail_closed(self):
        row=row_for("ceval")
        for profile in ({},None,{"pinned":True},dict(PROFILE,server=None)):
            self.assertFalse(self.check(row,profile=profile))
        for status in ("http_error","nonsense",None):
            row=row_for("ceval");name=next(iter(row["results"]))
            row["results"][name][0]=status;row["passed"]-=1
            self.assertFalse(self.check(row))
        row=row_for("ceval");row["results"][next(iter(row["results"]))][0]="truncated";row["passed"]-=1
        self.assertTrue(self.check(row))  # A real model failure is complete.

    def test_speed_validates_each_row_profile_and_finite_metrics(self):
        base={"target":"gptoss","trials":3,"harness":copy.deepcopy(PROFILE)}
        rows=[dict(base,case="decode",tok_s=12,runs=[{"tok_s":12}]*3),dict(copy.deepcopy(base),case="prefill",runs=[])]
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"speed.json"
            def check(rs):
                p.write_text(json.dumps(rs,indent=2));return checker.complete(p,"gptoss","speed",3,PROFILE)
            self.assertTrue(check(rows))
            bad=copy.deepcopy(rows);bad[1]["harness"]["seed"]=999;self.assertFalse(check(bad))
            for value in (float("nan"),float("inf"),0,-1,True):
                bad=copy.deepcopy(rows);bad[0]["tok_s"]=value;self.assertFalse(check(bad))
            bad=copy.deepcopy(rows);bad[0]["runs"][0]={};self.assertFalse(check(bad))

    def test_capture_cli_uses_live_server_settings(self):
        import http.server
        import threading
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                data={"build_info":"fake-build","model_path":"/models/fake.gguf", "total_slots":1,
                      "default_generation_settings":{"n_ctx":16384},"chat_template":"test template"}
                self.send_response(200);self.end_headers();self.wfile.write(json.dumps(data).encode())
        server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/"profile.json"
                cmd=[sys.executable,str(SCRIPTS/"check-pinned-result.py"),"capture",str(server.server_port),str(p)]
                env={**os.environ,"BENCH_PINNED":"1","BENCH_SEED":"123"}
                r=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=20)
                self.assertEqual(r.returncode,0,r.stderr)
                profile=json.loads(p.read_text())
                self.assertEqual(profile["seed"],123)
                self.assertEqual(profile["server"]["build"],"fake-build")
                self.assertEqual(profile["server"]["total_slots"],1)
                env["BENCH_PINNED"]="0"
                r=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=20)
                self.assertEqual(r.returncode,1)
        finally:server.shutdown();server.server_close();thread.join()


class TrialMetricTests(unittest.TestCase):
    def test_all_evaluators_keep_error_zero_and_missing_token_positions(self):
        for mod in (eval_code,eval_python,eval_bash,eval_research):
            # Request 0 fails; 1 has usage; 2 reports zero; 3 omits usage.
            responses=[RuntimeError("first request failed"),
                       {"text":"answer","elapsed_s":2.0,"completion_tokens":10},
                       {"text":"answer","elapsed_s":3.0,"completion_tokens":0},
                       {"text":"answer","elapsed_s":4.0,"completion_tokens":None}]
            task={"name":"sample","sig":"def sample():","prompt":"sample","test":""}
            with self.subTest(module=mod.__name__), patch.object(mod,"complete_openai_full",side_effect=responses), \
                 patch.object(mod,"harness_fingerprint",return_value=copy.deepcopy(PROFILE)):
                if mod is eval_research:
                    with tempfile.TemporaryDirectory() as td, patch.object(mod,"score",return_value=("pass","")):
                        doc=Path(td)/"doc.txt";doc.write_text("fixture")
                        with patch.object(mod,"DATA",doc):row=mod.eval_target("gptoss",1,4,None)
                    name="rhel10_nfs"
                else:
                    with patch.object(mod,"grade",return_value=("pass","")):
                        if mod is eval_code:row=mod.eval_target("gptoss",1,4,tasks=[task])
                        elif mod is eval_python:row=mod.eval_target("gptoss",1,4,None,sys.executable,tasks=[task])
                        else:row=mod.eval_target("gptoss",1,4,None,tasks=[task])
                    name="sample"
                self.assertEqual(row["results"][name],["http_error","pass","pass","pass"])
                self.assertEqual(row["tokens"][name],[None,10,0,None])
                self.assertEqual(row["time_s"][name][1:],[2,3,4])
                self.assertEqual(len(row["time_s"][name]),4)
                self.assertGreaterEqual(row["time_s"][name][0],0)
                self.assertEqual(row["total_tokens"],10)
                self.assertAlmostEqual(row["total_time_s"],sum(row["time_s"][name]),places=1)

    def test_missing_usage_on_failed_grade_does_not_raise(self):
        for mod in (eval_code,eval_python,eval_bash):
            task={"name":"sample","sig":"def sample():","prompt":"sample","test":""}
            with self.subTest(module=mod.__name__), patch.object(mod,"complete_openai_full",return_value={"text":"answer","elapsed_s":1,"completion_tokens":None}), \
                 patch.object(mod,"grade",return_value=("no_code","")),patch.object(mod,"harness_fingerprint",return_value={}):
                if mod is eval_code:row=mod.eval_target("gptoss",1,1,tasks=[task])
                elif mod is eval_python:row=mod.eval_target("gptoss",1,1,None,sys.executable,tasks=[task])
                else:row=mod.eval_target("gptoss",1,1,None,tasks=[task])
                self.assertEqual(row["tokens"]["sample"],[None])
                self.assertEqual(row["results"]["sample"],["no_code"])

    def test_csv_new_and_legacy_arrays_export_without_shift(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            statuses=["http_error","pass","pass"]
            row={"results":{name:statuses for name in ("new","legacy","ambiguous")},"passed":6,"total":9,
                 "time_s":{"new":[1,2,3],"legacy":[2,3],"ambiguous":[2,3]},
                 "tokens":{"new":[None,10,0],"legacy":[10,20],"ambiguous":[10]}}
            (root/"gptoss-ceval.json").write_text(json.dumps([row],indent=2))
            with patch.object(make_report,"comparable_run",return_value=True),patch.object(sys,"argv",["make_csv.py","--results",td]):
                runpy.run_path(str(SCRIPTS/"make_csv.py"),run_name="__main__")
            with (root/"csv/trials.csv").open() as f:rows=list(csv.DictReader(f))
            for name,times,tokens in (("new",["1","2","3"],["","10","0"]),
                                      ("legacy",["","2","3"],["","10","20"]),
                                      ("ambiguous",["","2","3"],["","",""])):
                selected=[r for r in rows if r["task"]==name]
                self.assertEqual([r["time_s"] for r in selected],times)
                self.assertEqual([r["completion_tokens"] for r in selected],tokens)

    def test_split_results_supports_nullable_token_counts(self):
        row={"results":{"sample":["http_error","pass","pass"]},
             "time_s":{"sample":[1,2,3]},"tokens":{"sample":[None,10,0]}}
        result=_subset(row,{"sample"},3)
        self.assertEqual(result["total_tokens"],10)
        self.assertEqual(result["total_time_s"],6)
        self.assertEqual(result["tokens"]["sample"],[None,10,0])


if __name__=="__main__":unittest.main()
