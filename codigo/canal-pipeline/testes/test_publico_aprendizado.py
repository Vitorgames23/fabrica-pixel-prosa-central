import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "super"))
from publico_aprendizado import evaluate

def rows(n=5, a=.50, b=.60):
    return [dict(video_id=f"{group}-{i}", canal="pixel", formato="gameplay",
                 age_hours=72, variant=group, views=250, retention=r, qc_ok=True)
            for group, r in [("A", a), ("B", b)] for i in range(n)]

def check(r):
    return evaluate(r, "pixel", "gameplay", 72, "A", "B")

class TestPublico(unittest.TestCase):
    def test_improvement(self):
        r = check(rows())
        self.assertEqual(r["decision"], "recommend_review_candidate")
        self.assertEqual(r["delta_pp"], 10)
        self.assertFalse(r["auto_apply"])
    def test_small_sample(self):
        self.assertEqual(check(rows(1))["decision"], "insufficient_evidence")
    def test_duplicates(self):
        r = rows(1)
        self.assertEqual(check(r*10)["baseline_n"], 1)
    def test_conflicting_snapshots(self):
        r = rows()
        r.append(dict(r[0], retention=.9))
        self.assertEqual(check(r)["conflicts"], 1)
        self.assertEqual(check(r)["decision"], "insufficient_evidence")
    def test_age_and_format(self):
        r = rows()
        r[0]["age_hours"] = 24
        r[1]["formato"] = "teoria"
        self.assertEqual(check(r)["baseline_n"], 3)
    def test_missing_metrics(self):
        r = rows()
        r[0]["retention"] = None
        r[1]["views"] = 0
        r[2]["qc_ok"] = "true"
        self.assertEqual(check(r)["baseline_n"], 2)
    def test_regression(self):
        self.assertEqual(check(rows(a=.65,b=.50))["decision"], "recommend_review_rollback")
    def test_small_difference(self):
        self.assertEqual(check(rows(a=.50,b=.52))["decision"], "no_clear_difference")
    def test_invalid_cohort(self):
        with self.assertRaises(ValueError):
            evaluate(rows(), "pixel", "gameplay", 1, "A", "B")

if __name__ == "__main__":
    unittest.main()
