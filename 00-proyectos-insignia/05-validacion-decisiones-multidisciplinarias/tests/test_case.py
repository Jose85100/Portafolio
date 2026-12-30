import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from run import evaluate


class CaseTests(unittest.TestCase):
    def test_decision_respects_all_scenarios(self):
        result = evaluate()
        self.assertEqual(result["actions"], ["base"])
        for row in result["details"]:
            if row["action"] in result["actions"]:
                self.assertLessEqual(row["max_gap"], 6)
        self.assertGreaterEqual(result["worst_regret"], 0)

    def test_reproducible(self):
        self.assertEqual(evaluate(), evaluate())
