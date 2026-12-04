import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = json.loads((ROOT / 'fixtures/shift.json').read_text())


def cli(rows, at=20):
    return subprocess.run([sys.executable, 'shift_queue.py', '-', '--at', str(at)],
                          cwd=ROOT, input=json.dumps(rows).encode(), capture_output=True)


class ShiftQueue(unittest.TestCase):
    def report(self, rows, at=20):
        result = cli(rows, at)
        self.assertEqual((result.returncode, result.stderr), (0, b''))
        self.assertTrue(result.stdout.endswith(b'\n'))
        return json.loads(result.stdout)

    def test_replay_bytes(self):
        base = cli(BASE)
        self.assertEqual(base.returncode, 0)
        for rows in (BASE[::-1], BASE + [BASE[1]]):
            result = cli(rows)
            self.assertEqual((result.returncode, result.stderr, result.stdout), (0, b'', base.stdout))

    def test_reply_at_cutoff(self):
        self.assertEqual(self.report(BASE, 21), {'at': 21, 'waiting': [
            {'thread': 'T-C', 'waiting_min': 11, 'channels': ['sms']}]})

    def test_reopen_and_tie(self):
        rows = json.loads((ROOT / 'fixtures/reopen.json').read_text())
        self.assertEqual(self.report(rows, 10)['waiting'], [
            {'thread': 'T-X', 'waiting_min': 2, 'channels': ['webchat']},
            {'thread': 'T-Y', 'waiting_min': 2, 'channels': ['sms']}])

    def rejected(self, rows, reason, at=20):
        result = cli(rows, at)
        self.assertEqual((result.returncode, result.stdout), (2, b''))
        self.assertIn(reason, result.stderr.decode())

    def test_future_conflict(self):
        self.rejected(BASE + [dict(BASE[1], minute=99)], 'conflicting ID: b1')

    def test_empty(self):
        self.assertEqual(self.report([]), {'at': 20, 'waiting': []})

    def test_invalid_channel(self):
        self.rejected(BASE + [dict(BASE[0], id='new', channel='email')], 'channel')

    def test_validation(self):
        self.rejected({}, 'array')
        self.rejected([dict(BASE[0], extra=1)], 'fields')
        self.rejected([], 'cutoff', -1)
        for key, value in [('id', ''), ('thread', ''), ('kind', 'sent'), ('minute', True), ('minute', -1), ('minute', 1.5)]:
            with self.subTest(key=key, value=value):
                self.rejected([dict(BASE[0], **{key: value})], key)

    def test_blank_identifiers_are_rejected_without_normalizing_valid_ids(self):
        for key in ('id', 'thread'):
            self.rejected([dict(BASE[0], **{key: '  \t'})], key)
        row = dict(BASE[0], id=' intact ', thread=' spaced ', kind='inbound', minute=0)
        self.assertEqual(self.report([row])['waiting'][0]['thread'], ' spaced ')

    def test_shift_change(self):
        self.assertEqual(self.report(BASE), {'at': 20, 'waiting': [
            {'thread': 'T-B', 'waiting_min': 13, 'channels': ['sms', 'webchat']},
            {'thread': 'T-C', 'waiting_min': 10, 'channels': ['sms']}]})
