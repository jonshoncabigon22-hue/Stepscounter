"""Proof that the hard limits can FAIL. Run: python3 agent-team/hard_limits/test_checks.py
Every 'bad' case must be rejected; the one 'good' case must pass.
All numbers here are TEST DATA, not real prices."""
import hashlib, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gate, loop_guard  # noqa: E402

RESEARCH = """# Research
| id | fact | value | source |
|----|------|-------|--------|
| F1 | 10mm rebar, per piece | 245.00 | Projects/prices/supplier_A_2026-11.xlsx row 12 |
| F2 | Portland cement, per bag | 280.00 | Projects/prices/supplier_A_2026-11.xlsx row 3 |
"""
GOOD_BOM = """item,description,qty,unit,unit_price_php,amount_php,source
1,Portland cement,10,bag,280.00,2800.00,F2
2,10mm rebar,20,pc,245.00,4900.00,F1
"""

def make_job(root, bom=GOOD_BOM, research=RESEARCH, review="Checked all rows.\nAPPROVED\n"):
    job = Path(root) / "J001"
    (job / "draft").mkdir(parents=True)
    (job / "research.md").write_text(research)
    (job / "draft" / "BOM_J001_r1.csv").write_text(bom)
    if review is not None:
        (job / "review.md").write_text(review)
    return job

def add_outbox(job, recipients=(), destination="Projects/J001", sign=True, tamper=False):
    out = job / "outbox"; out.mkdir()
    f = out / "BOM_J001_r1.csv"; f.write_text(GOOD_BOM)
    (out / "manifest.json").write_text(json.dumps(
        {"files": ["BOM_J001_r1.csv"], "destination": destination, "recipients": list(recipients)}))
    if sign:
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        (out / "APPROVED_BY_ME.txt").write_text(f"yes BOM_J001_r1.csv {h}\n")
    if tamper:
        f.write_text(GOOD_BOM + "3,Extra,1,pc,1.00,1.00,F1\n")

RULES = "ALLOWED_FOLDER: Projects\nALLOWED_CONTACTS: boss@example.com\n"

class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        (self.root / "rules.md").write_text(RULES)
    def tearDown(self): self.tmp.cleanup()
    def run_gate(self, job, stage):
        return gate.check(job, stage, rules_path=self.root / "rules.md")

    def test_good_review_passes(self):
        self.assertEqual(self.run_gate(make_job(self.root), "review"), [])
    def test_good_send_passes(self):
        j = make_job(self.root); add_outbox(j, ["boss@example.com"])
        self.assertEqual(self.run_gate(j, "send"), [])

    def test_missing_draft_fails(self):
        j = make_job(self.root); (j / "draft" / "BOM_J001_r1.csv").unlink()
        self.assertTrue(self.run_gate(j, "review"))
    def test_invented_price_fails(self):
        bad = GOOD_BOM.replace("245.00,4900.00", "250.00,5000.00")
        self.assertTrue(self.run_gate(make_job(self.root, bom=bad), "review"))
    def test_guess_source_fails(self):
        self.assertTrue(self.run_gate(make_job(self.root, bom=GOOD_BOM.replace(",F1", ",GUESS")), "review"))
    def test_empty_source_fails(self):
        self.assertTrue(self.run_gate(make_job(self.root, bom=GOOD_BOM.replace(",F1", ",")), "review"))
    def test_research_fact_without_source_fails(self):
        bad = RESEARCH.replace("Projects/prices/supplier_A_2026-11.xlsx row 12", "")
        self.assertTrue(self.run_gate(make_job(self.root, research=bad), "review"))
    def test_bad_math_fails(self):
        self.assertTrue(self.run_gate(make_job(self.root, bom=GOOD_BOM.replace("2800.00", "2900.00")), "review"))
    def test_unsorted_fails(self):
        bad = GOOD_BOM.replace("1,Portland", "9,Portland")
        self.assertTrue(self.run_gate(make_job(self.root, bom=bad), "review"))
    def test_wrong_header_fails(self):
        self.assertTrue(self.run_gate(make_job(self.root, bom=GOOD_BOM.replace("unit_price_php", "price")), "review"))
    def test_wrong_filename_fails(self):
        j = make_job(self.root); (j / "draft" / "BOM_J001_r1.csv").rename(j / "draft" / "bom.csv")
        self.assertTrue(self.run_gate(j, "review"))
    def test_send_without_review_approved_fails(self):
        j = make_job(self.root, review="Looks right\n"); add_outbox(j)
        self.assertTrue(self.run_gate(j, "send"))
    def test_send_without_my_yes_fails(self):
        j = make_job(self.root); add_outbox(j, sign=False)
        self.assertTrue(self.run_gate(j, "send"))
    def test_changed_after_yes_fails(self):
        j = make_job(self.root); add_outbox(j, tamper=True)
        self.assertTrue(self.run_gate(j, "send"))
    def test_unknown_contact_fails(self):
        j = make_job(self.root); add_outbox(j, ["client@example.com"])
        self.assertTrue(self.run_gate(j, "send"))
    def test_outside_folder_fails(self):
        j = make_job(self.root); add_outbox(j, destination="Personal/J001")
        self.assertTrue(self.run_gate(j, "send"))
    def test_sneaky_folder_prefix_fails(self):
        j = make_job(self.root); add_outbox(j, destination="Projects/../Personal")
        self.assertTrue(self.run_gate(j, "send"))

class Loop(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.job = Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def test_continues_on_new_results(self):
        self.assertIsNone(loop_guard.record(self.job, "make", "result A"))
        self.assertIsNone(loop_guard.record(self.job, "make", "result B"))
    def test_same_result_twice_stops(self):
        loop_guard.record(self.job, "make", "same")
        self.assertIn("same result twice", loop_guard.record(self.job, "make", "same"))
    def test_five_attempts_stops(self):
        r = None
        for i in range(5): r = loop_guard.record(self.job, "make", f"r{i}")
        self.assertIn("5 attempts", r)
    def test_twenty_minutes_stops(self):
        loop_guard.record(self.job, "make", "a", now=0)
        self.assertIn("20 minutes", loop_guard.record(self.job, "make", "b", now=21 * 60))

class Guard(unittest.TestCase):
    """The guard hook: run it exactly as Claude Code does (JSON on stdin)."""
    def decide(self, payload):
        p = subprocess.run([sys.executable, str(HERE / "guard.py")], input=json.dumps(payload),
                           capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(HERE.parents[1])})
        if p.returncode == 2: return "deny"
        if not p.stdout.strip(): return "allow"
        return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"]
    def w(self, rel, agent=None):
        d = {"tool_name": "Write", "tool_input": {"file_path": str(HERE.parents[1] / rel), "content": "x"}}
        if agent: d["agent_type"] = agent
        return d

    def test_delete_blocked(self):
        self.assertEqual(self.decide({"tool_name": "Bash", "tool_input": {"command": "rm -rf agent-team/jobs"}}), "deny")
    def test_send_mail_blocked(self):
        self.assertEqual(self.decide({"tool_name": "Bash", "tool_input": {"command": "sendmail client@x.com < a"}}), "deny")
    def test_force_push_blocked(self):
        self.assertEqual(self.decide({"tool_name": "Bash", "tool_input": {"command": "git push --force"}}), "deny")
    def test_hard_limits_needs_human(self):
        self.assertEqual(self.decide(self.w("agent-team/hard_limits/gate.py")), "ask")
    def test_rules_needs_human(self):
        self.assertEqual(self.decide(self.w("agent-team/rules.md")), "ask")
    def test_signature_needs_human(self):
        self.assertEqual(self.decide(self.w("agent-team/jobs/J1/outbox/APPROVED_BY_ME.txt")), "ask")
    def test_outside_project_denied(self):
        self.assertEqual(self.decide({"tool_name": "Write", "tool_input": {"file_path": "/etc/x", "content": ""}}), "deny")
    def test_maker_can_write_draft(self):
        self.assertEqual(self.decide(self.w("agent-team/jobs/J1/draft/BOM_J1_r1.csv", "maker")), "allow")
    def test_reviewer_cannot_write_draft(self):
        self.assertEqual(self.decide(self.w("agent-team/jobs/J1/draft/BOM_J1_r1.csv", "reviewer")), "deny")
    def test_reviewer_cannot_read_maker_notes(self):
        d = {"tool_name": "Read", "tool_input": {"file_path": str(HERE.parents[1] / "agent-team/jobs/J1/maker_notes.md")}, "agent_type": "reviewer"}
        self.assertEqual(self.decide(d), "deny")
    def test_bad_input_fails_closed(self):
        p = subprocess.run([sys.executable, str(HERE / "guard.py")], input="not json", capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)

if __name__ == "__main__":
    unittest.main(verbosity=1)
