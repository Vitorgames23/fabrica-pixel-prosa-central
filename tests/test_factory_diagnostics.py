import tempfile, unittest, json, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.github/scripts'))
from factory_diagnostics import classify_box, inspect

BRT=timezone(timedelta(hours=-3))
class DiagnosticsTests(unittest.TestCase):
    def test_missing_is_unknown(self):
        self.assertEqual(classify_box(None)["state"], "UNKNOWN")
    def test_date_only_is_not_a_heartbeat(self):
        now=datetime(2026,12,30,12,0,tzinfo=BRT)
        self.assertEqual(classify_box({"data":"2026-12-30"},now)["state"],"UNKNOWN")
    def test_stale_is_not_fresh(self):
        now=datetime(2026,12,30,12,0,tzinfo=BRT)
        d=(now-timedelta(minutes=16)).isoformat()
        self.assertEqual(classify_box({"quando":d},now)["state"],"STALE")
    def test_fresh_with_timezone(self):
        now=datetime(2026,12,30,12,0,tzinfo=BRT)
        d=(now-timedelta(minutes=5)).isoformat()
        self.assertEqual(classify_box({"quando":d},now)["state"],"FRESH")
    def test_naive_timestamp_is_unknown(self):
        self.assertEqual(classify_box({"quando":"2026-12-30T12:00:00"})["state"],"UNKNOWN")
    def test_future_timestamp_is_unknown(self):
        now=datetime(2026,12,30,12,0,tzinfo=BRT)
        d=(now+timedelta(minutes=10)).isoformat()
        self.assertEqual(classify_box({"quando":d},now)["state"],"UNKNOWN")
    def test_reports_no_mutation(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            (root/"estado/canal-dia").mkdir(parents=True)
            (root/"estado/canal-dia/ATIVO.json").write_text(json.dumps({"pixel":True,"anime":False,"manga":False}))
            before=(root/"estado/canal-dia/ATIVO.json").read_bytes()
            out=inspect(root,datetime(2026,12,30,12,0,tzinfo=BRT))
            self.assertFalse(out["production_mutated"])
            self.assertFalse(out["publication_attempted"])
            self.assertEqual(before,(root/"estado/canal-dia/ATIVO.json").read_bytes())
            self.assertEqual(out["channels"]["pixel"]["active_in_github"],True)
            self.assertEqual(out["channels"]["anime"]["active_in_github"],False)

if __name__=="__main__": unittest.main()
