"""The findings the clickbytes index reads: every row of every claim card once, in the card's own words.

    python -m unittest discover -s tests
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import findings as F  # noqa: E402

KEYS = ["schema", "title", "repository", "version", "state", "released", "hypothesis", "counts",
        "claims", "overturned", "last_iteration", "open_questions"]
CLAIM_KEYS = ["id", "path", "title", "type", "status", "novelty", "statement_check", "introduced", "statement"]


class Findings(unittest.TestCase):
    def setUp(self):
        self.data = F.collect()

    def test_every_key_of_the_schema_is_there(self):
        self.assertEqual(self.data["schema"], "clickbytes-findings/1")
        self.assertEqual([k for k in KEYS if k not in self.data], [])
        self.assertTrue(self.data["title"] and self.data["hypothesis"] and self.data["version"])
        for c in self.data["claims"]:
            self.assertEqual([k for k in CLAIM_KEYS if k not in c], [], c["id"])
            self.assertTrue(c["title"] and c["statement"], c["id"])

    def test_every_row_of_every_claim_card_is_reported_once(self):
        expected = sum(len(F.rows(body)) for _p, _i, _t, body in F.cards("CLM"))
        ids = [c["id"] for c in self.data["claims"]]
        self.assertGreater(expected, 0)
        self.assertEqual(len(ids), expected)
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_path_is_a_file_of_the_repository(self):
        paths = [c["path"] for c in self.data["claims"]] + [self.data["last_iteration"]["path"]]
        for path in paths:
            self.assertTrue((ROOT / path).is_file(), path)

    def test_every_question_card_is_an_open_question(self):
        self.assertEqual([q["id"] for q in self.data["open_questions"]], [i for _p, i, _t, _b in F.cards("Q")])

    def test_the_command_prints_the_document(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "findings.py")], cwd=ROOT, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        self.assertEqual(json.loads(r.stdout.decode("utf-8")), json.loads(F.render()))


if __name__ == "__main__":
    unittest.main()
