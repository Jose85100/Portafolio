import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from citation import CitationVersion, lookup, verify_quote


class CitationTests(unittest.TestCase):
    def test_known_date_and_boundaries(self):
        versions = [
            CitationVersion("D", "v1", "Texto inicial", "2024-01-01", "2024-01-01",
                            recorded_to="2024-06-01"),
            CitationVersion("D", "v2", "Texto revisado", "2024-01-01", "2024-06-01",
                            valid_to="2025-01-01")]
        self.assertEqual(verify_quote(versions, "D", "inicial", valid_on="2024-03-01",
                                      known_on="2024-05-31")["status"], "exact")
        self.assertEqual(verify_quote(versions, "D", "inicial", valid_on="2024-03-01",
                                      known_on="2024-06-01")["status"], "mismatch")
        self.assertIsNone(lookup(versions, "D", valid_on="2025-01-01", known_on="2025-01-01"))

    def test_ambiguous_and_invalid(self):
        v = CitationVersion("D", "v1", "Texto", "2024-01-01", "2024-01-01")
        with self.assertRaises(ValueError):
            lookup([v, v], "D", valid_on="2024-02-01", known_on="2024-02-01")
        with self.assertRaises(ValueError):
            CitationVersion("D", "v", "Texto", "2024-01-01", "2024-01-01", valid_to="2024-01-01")
        self.assertEqual(verify_quote([], "D", "Texto", valid_on="2024-01-01",
                                      known_on="2024-01-01")["status"], "unresolved")
