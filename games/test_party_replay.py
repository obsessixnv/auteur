"""Tamper with pairing only. Keep every input, outcome and sampled row."""
from collections import defaultdict
import unittest
from party_replay import read_evidence, check_pairs


class ReactionGrid(unittest.TestCase):
    def setUp(self):
        self.rows = read_evidence(None)

    def rotate(self, policies):
        groups = defaultdict(list)
        for row in self.rows:
            if row["player"] in policies and int(row["trial"]) < 97:
                groups[row["game"],row["level"],row["seats"],row["player"]].append(row)
        for group in groups.values():
            group.sort(key=lambda r:int(r["trial"]))
            ids = [r["trial"] for r in group]
            for row, new in zip(group, ids[1:]+ids[:1]):
                row["trial"] = new
        self.assertEqual(sum(map(len,groups.values())),873*len(policies))

    def test_original(self):
        check_pairs(self.rows)

    def test_wrong_mistake_team(self):
        self.rotate(["mistake"])
        with self.assertRaisesRegex(AssertionError,"unpaired reactions"):
            check_pairs(self.rows)

    def test_move_both_teams_to_hide_mispairing(self):
        self.rotate(["mistake","follow"])
        with self.assertRaisesRegex(AssertionError,"wrong reaction grid"):
            check_pairs(self.rows)


if __name__=="__main__":
    unittest.main()
