import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class Handoff(unittest.TestCase):
    def run_report(self,at,goal,fixture=None):
        return subprocess.run([sys.executable,str(ROOT/'handoff.py'),str(fixture or ROOT/'fixtures/shift.json'),'--at',str(at),'--goal',str(goal)],capture_output=True,text=True,timeout=12)

    def test_supervisor_sees_overdue_and_due_now_without_double_counting(self):
        r=self.run_report(20,10);self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('Overdue: 1 | Due now: 1 | Within target: 0',r.stdout)
        self.assertIn('| T-B | 13 | sms, webchat | OVERDUE |',r.stdout)
        self.assertIn('| T-C | 10 | sms | DUE NOW |',r.stdout)
        self.assertNotIn('T-A',r.stdout)

    def test_cleared_thread_leaves_report_and_empty_queue_is_explicit(self):
        r=self.run_report(21,15);self.assertEqual(r.returncode,0,r.stderr);self.assertNotIn('T-B',r.stdout);self.assertIn('Within target: 1',r.stdout)
        r=self.run_report(0,15);self.assertEqual(r.returncode,0,r.stderr);self.assertIn('No conversations are waiting.',r.stdout)

    def test_bad_goal_and_conflicting_event_do_not_print_partial_report(self):
        r=self.run_report(20,0);self.assertEqual((r.returncode,r.stdout),(2,''));self.assertIn('goal',r.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'events.json';rows=json.loads((ROOT/'fixtures/shift.json').read_text());p.write_text(json.dumps(rows+[dict(rows[0],minute=99)]));r=self.run_report(20,10,p)
            self.assertEqual((r.returncode,r.stdout),(2,''));self.assertIn('conflict',r.stderr)
