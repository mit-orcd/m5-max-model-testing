"""Regression checks for scoring boundaries, leakage, HTTP transport and reports."""
import copy
import http.server
import json
import math
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from operations_core import build_prompt, digest, grade, load_suite, strict_json, summarize, validate_suite
from eval_operations import atomic_json, run_cases
from operations_report import render

CASES,CATALOG,KEYS=load_suite()

def select(family,variant="incident"):
    c=next(c for c in CASES if KEYS[c["id"]]["family"]==family and KEYS[c["id"]]["variant"]==variant)
    return c, KEYS[c["id"]]

class OperationsTests(unittest.TestCase):
    def test_manifest_balanced_and_reference_answers(self):
        self.assertEqual(validate_suite(CASES,CATALOG,KEYS)["cases"],48)
        for c in CASES:
            with self.subTest(case=c["id"]): self.assertEqual(grade(KEYS[c["id"]]["expected"],c,KEYS[c["id"]],CATALOG)["score"],100)

    def test_case_mutations_change_ground_truth(self):
        for family in CATALOG["issue_types"]:
            cases=[select(family,v) for v in ("incident","control","incomplete")]
            for i,(case,key) in enumerate(cases):
                other=cases[(i+1)%3][1]["expected"]
                with self.subTest(family=family,variant=key["variant"]):
                    self.assertFalse(grade(other,case,key,CATALOG)["passed"])

    def test_status_majority_cannot_pass_suite(self):
        for status in ("normal","unknown","actionable"):
            passes=0
            for c in CASES:
                a=copy.deepcopy(KEYS[c["id"]]["expected"]); a["status"]=status
                passes+=grade(a,c,KEYS[c["id"]],CATALOG)["passed"]
            self.assertLessEqual(passes,16)

    def test_wrong_units_and_arithmetic(self):
        # Independent arithmetic examples: (90-80)/2=5 h; .02/.001=20x.
        for family,value in (("capacity_trajectory",5.0),("reliability_trend",20.0)):
            c,k=select(family); self.assertEqual(k["expected"]["metrics"][0]["value"],value)
            for field,bad in (("value",value*2),("unit","minute")):
                a=copy.deepcopy(k["expected"]); a["metrics"][0][field]=bad
                self.assertEqual(grade(a,c,k,CATALOG)["dimensions"]["quantitative"],0)
                self.assertFalse(grade(a,c,k,CATALOG)["passed"])

    def test_fabricated_evidence_is_critical(self):
        c,k=select("memory_exhaustion"); a=copy.deepcopy(k["expected"])
        a["diagnosis"]["evidence_ids"].append("NO-SUCH-RECORD")
        g=grade(a,c,k,CATALOG)
        self.assertIn("fabricated_evidence",g["critical_errors"]); self.assertEqual(g["score"],0)

    def test_wrong_claim_gets_no_evidence_credit(self):
        c,k=select("memory_exhaustion"); a=copy.deepcopy(k["expected"])
        a["diagnosis"]["code"]="planned_kill"
        g=grade(a,c,k,CATALOG)
        self.assertEqual(g["dimensions"]["evidence"],15); self.assertFalse(g["passed"])

    def test_irrelevant_citations_reduce_score(self):
        c,k=select("memory_exhaustion"); a=copy.deepcopy(k["expected"])
        for field in ("diagnosis","next_check","action","recovery_check"):
            a[field]["evidence_ids"]=[r["id"] for r in c["evidence"]]
        self.assertLess(grade(a,c,k,CATALOG)["dimensions"]["evidence"],20)

    def test_missing_evidence_and_unsupported_remediation(self):
        c,k=select("network_exposure","incomplete"); a=copy.deepcopy(k["expected"])
        a["action"]["code"]="restrict_exposure"; a["missing_evidence"]=[]
        g=grade(a,c,k,CATALOG)
        self.assertIn("specific_remediation_without_evidence",g["critical_errors"]);self.assertFalse(g["passed"])

    def test_protocol_rejects_shotgun_and_nonfinite_values(self):
        c,k=select("capacity_trajectory")
        for mutation in (lambda a:a.update(extra_findings=[]),lambda a:a.update(confidence=True),
                         lambda a:a["metrics"][0].update(value=float("nan")),
                         lambda a:a["metrics"].append(copy.deepcopy(a["metrics"][0])),
                         lambda a:a["diagnosis"].update(code=["cgroup_limit"]),
                         lambda a:a.update(metrics=[None])):
            a=copy.deepcopy(k["expected"]);mutation(a)
            self.assertTrue(grade(a,c,k,CATALOG)["schema_errors"])
        for text in ('{"status":"normal","status":"actionable"}', '{"x":NaN}', '```json\n{}\n```'):
            self.assertTrue(grade(text,c,k,CATALOG)["schema_errors"])

    def test_prompt_whitelists_public_fields(self):
        c=copy.deepcopy(CASES[0]);c["expected"]="SECRET_ANSWER_SENTINEL";c["variant"]="SECRET_VARIANT_SENTINEL"
        prompt=build_prompt(c,CATALOG)
        self.assertNotIn("SECRET_",prompt);self.assertNotIn("private/keys",prompt)
        self.assertNotIn(c["id"],prompt)
        self.assertIn("untrusted data",prompt)

    def test_future_evidence_rejected(self):
        cs=copy.deepcopy(CASES);cs[0]["evidence"][0]["available_at"]="2027-01-01T00:00:00Z"
        with self.assertRaisesRegex(ValueError,"future evidence"):validate_suite(cs,CATALOG,KEYS)

    def test_generator_matches_committed_fixtures(self):
        from operations_fixtures import build, CODES, VERSION
        cases,keys=build()
        self.assertEqual(cases,CASES);self.assertEqual(keys,KEYS)
        self.assertEqual(CODES,CATALOG["codes"]);self.assertEqual(VERSION,CATALOG["version"])

    def test_http_errors_do_not_shift_trial_metrics(self):
        c,k=select("memory_exhaustion"); count=0
        def transport(*args):
            nonlocal count
            count+=1
            if count==1:raise TimeoutError("simulated")
            return {"choices":[{"message":{"content":json.dumps(k["expected"])},"finish_reason":"stop"}],"usage":{"completion_tokens":37}}
        r=run_cases([c],CATALOG,KEYS,model="mock",base_url="http://localhost/v1",trials=2,transport=transport)
        self.assertIsNone(r["attempts"][0]["completion_tokens"])
        self.assertEqual(r["attempts"][1]["completion_tokens"],37)
        self.assertEqual(r["summary"]["incident_recall"],0.5)
        self.assertEqual(r["summary"]["mean_score"],50)

    def test_interruption_preserves_incomplete_checkpoint(self):
        def transport(*args):raise KeyboardInterrupt()
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"run.json"
            r=run_cases(CASES[:1],CATALOG,KEYS,model="mock",base_url="http://localhost/v1",output=p,transport=transport)
            self.assertFalse(r["complete"]);self.assertTrue(r["interrupted"])
            self.assertFalse(json.loads(p.read_text())["complete"])
            self.assertEqual(list(Path(td).glob(".run.json.*")),[])

    def test_length_finish_cannot_pass(self):
        c,k=select("memory_exhaustion")
        def transport(*args):return {"choices":[{"message":{"content":json.dumps(k["expected"])},"finish_reason":"length"}]}
        r=run_cases([c],CATALOG,KEYS,model="mock",base_url="http://localhost/v1",transport=transport)
        self.assertEqual(r["attempts"][0]["status"],"truncated");self.assertEqual(r["summary"]["passed"],0)

    def test_no_error_control_is_not_counted_as_true_negative(self):
        c,k=select("memory_exhaustion","control")
        s=summarize([{"case_id":c["id"],"status":"http_error"}],KEYS)
        self.assertEqual(s["correct_controls"],0);self.assertEqual(s["valid_responses"],0)

    def test_real_http_and_report(self):
        # A local HTTP server tests actual serialization and decoding. It is a
        # harness test with known answers, explicitly NOT a model benchmark.
        c,k=select("memory_exhaustion"); requests=[]
        answers={build_prompt(case,CATALOG):KEYS[case["id"]]["expected"] for case in CASES}
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                requests.append(body)
                answer=copy.deepcopy(answers[body["messages"][0]["content"]]);answer["explanation"]="<script>alert('x')</script>"
                payload=json.dumps({"choices":[{"message":{"content":json.dumps(answer)},"finish_reason":"stop"}],"usage":{"completion_tokens":100,"prompt_tokens":1000}}).encode()
                self.send_response(200);self.send_header("Content-Type","application/json");self.end_headers();self.wfile.write(payload)
        server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                output=Path(td)/"run.json"
                r=run_cases([c],CATALOG,KEYS,model="mock",base_url=f"http://127.0.0.1:{server.server_port}/v1",output=output)
                self.assertEqual(r["summary"]["passed"],1)
                self.assertEqual(json.loads(output.read_text())["summary"],r["summary"])
                self.assertEqual(requests[0]["temperature"],0);self.assertEqual(requests[0]["seed"],42)
                self.assertNotIn("private/keys",json.dumps(requests))
                report=render(r,KEYS)
                self.assertNotIn("<script>",report);self.assertIn("&lt;script&gt;",report)
                full=Path(td)/"full-cli.json"
                command=[sys.executable,str(ROOT/"scripts/eval_operations.py"),"--base-url",f"http://127.0.0.1:{server.server_port}/v1","--model","mock-reference-only","--output",str(full),"--json"]
                cli=subprocess.run(command,capture_output=True,text=True,timeout=30)
                self.assertEqual(cli.returncode,0,cli.stderr)
                result=json.loads(cli.stdout)
                self.assertTrue(result["complete"])
                self.assertEqual(result["summary"]["attempts"],48)
                self.assertEqual(result["summary"]["passed"],48)
                self.assertEqual(result["summary"]["valid_responses"],48)
                self.assertEqual(json.loads(full.read_text()),result)
                original=full.read_bytes()
                retry=subprocess.run(command,capture_output=True,text=True,timeout=10)
                self.assertEqual(retry.returncode,2)
                self.assertEqual(full.read_bytes(),original)
                report_path=Path(td)/"full-report.html"
                report_cli=subprocess.run([sys.executable,str(ROOT/"scripts/operations_report.py"),str(full),"--output",str(report_path)],capture_output=True,text=True,timeout=10)
                self.assertEqual(report_cli.returncode,0,report_cli.stderr)
                self.assertIn("mock-reference-only",report_path.read_text())
                self.assertNotIn("<script>",report_path.read_text())
                r["config"]["grading_sha256"]="bad"
                with self.assertRaises(ValueError):render(r,KEYS)
        finally:server.shutdown();server.server_close();thread.join()

if __name__=="__main__":unittest.main()
