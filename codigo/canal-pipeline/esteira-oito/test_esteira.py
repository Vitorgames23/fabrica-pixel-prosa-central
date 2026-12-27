import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import esteira as E

class Esteira(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.history = dict(available=True, job_ids=[], topic_keys=[], gameplay_ids=[], video_hashes=[])
        self.job = dict(job_id="amostra-01", topic_id="tema-01", channel="pixel", kind="jogo", visibility="private", stages={})
        self.meta = dict(pauta=dict(topic_id="tema-01", sources=["fonte-demo"]),
                         roteiro=dict(language="pt-BR", type="gameplay"),
                         narracao=dict(voice_tracks=1, overlaps=False),
                         cenas=dict(rights_checked=True, asset_ids=["captura-demo"], gameplay_id="gameplay-demo"),
                         montagem=dict(quality_passed=True),
                         shorts=dict(vertical=True, duration_ms=24000),
                         thumbnail=dict(rights_checked=True, reviewed=True),
                         agenda=dict(visibility="private", scheduled_for="2027-01-01T13:00:00-03:00", job_id="amostra-01"))
    def run_check(self):
        return E.inspect(self.root, self.job, self.history)
    def put(self, role):
        p = self.root / (role + ".dat")
        p.write_text("fixture-" + role)
        prev = self.run_check()["stages"]
        self.job["stages"][role] = dict(job_id=self.job["job_id"], file=p.name, sha256=E.digest(p), meta=copy.deepcopy(self.meta[role]),
                                      inputs={d: prev[d]["receipt"] for d in E.DEP[role]})
    def all_stages(self):
        for role in E.ROLES:
            self.put(role)
    def blocked(self, role):
        self.assertEqual(self.run_check()["stages"][role]["state"], "bloqueada")
    def test_order(self):
        self.assertEqual(self.run_check()["next"], ["pauta"])
        self.put("pauta"); self.put("roteiro")
        self.assertEqual(self.run_check()["next"], ["narracao", "cenas"])
    def test_full_is_review_only(self):
        self.all_stages(); result = self.run_check()
        self.assertTrue(result["ready_for_private_review"]); self.assertFalse(result["upload_performed"])
    def test_no_data_no_history(self):
        self.history["available"] = False
        with self.assertRaisesRegex(ValueError, "histórico"): self.run_check()
    def test_wrong_channel(self):
        self.job["channel"] = "manga"
        with self.assertRaisesRegex(ValueError, "canal"): self.run_check()
    def test_public_request(self):
        self.job["visibility"] = "public"
        with self.assertRaisesRegex(ValueError, "privada"): self.run_check()
    def test_reused_topic(self):
        self.history["topic_keys"] = ["pixel:tema-01"]
        with self.assertRaisesRegex(ValueError, "tema repetido"): self.run_check()
    def test_reused_job(self):
        self.history["job_ids"] = ["amostra-01"]
        with self.assertRaisesRegex(ValueError, "execução repetida"): self.run_check()
    def test_reused_game(self):
        self.all_stages(); self.history["gameplay_ids"] = ["gameplay-demo"]
        self.blocked("cenas"); self.blocked("montagem")
    def test_reused_final(self):
        self.all_stages(); self.history["video_hashes"] = [self.job["stages"]["montagem"]["sha256"]]
        self.blocked("montagem"); self.blocked("agenda")
    def test_fake_or_modified_file(self):
        self.all_stages(); (self.root / "montagem.dat").write_text("alterado")
        self.blocked("montagem"); self.blocked("agenda")
    def test_stale_dependency(self):
        self.all_stages(); self.job["stages"]["pauta"]["meta"]["sources"].append("outra-fonte")
        self.blocked("roteiro"); self.blocked("agenda")
    def test_wrong_job(self):
        self.all_stages(); self.job["stages"]["narracao"]["job_id"] = "outra-execucao"
        self.blocked("narracao")
    def test_traversal(self):
        self.put("pauta"); self.job["stages"]["pauta"]["file"] = "../pauta.dat"
        self.blocked("pauta")
    def test_symlink(self):
        self.put("pauta")
        (self.root / "alias.dat").symlink_to(self.root / "pauta.dat")
        self.job["stages"]["pauta"]["file"] = "alias.dat"
        self.blocked("pauta")
    def test_two_voices(self):
        self.all_stages(); self.job["stages"]["narracao"]["meta"]["voice_tracks"] = 2
        self.blocked("narracao"); self.blocked("montagem")
    def test_unlicensed(self):
        self.all_stages(); self.job["stages"]["cenas"]["meta"]["rights_checked"] = False
        self.blocked("cenas")
    def test_short_horizontal(self):
        self.all_stages(); self.job["stages"]["shorts"]["meta"]["vertical"] = False
        self.blocked("shorts"); self.blocked("agenda")
    def test_thumbnail_without_review(self):
        self.all_stages(); self.job["stages"]["thumbnail"]["meta"]["reviewed"] = False
        self.blocked("thumbnail")
    def test_schedule_without_tz(self):
        self.all_stages(); self.job["stages"]["agenda"]["meta"]["scheduled_for"] = "2027-01-01T15:00:00"
        self.blocked("agenda")
    def test_schedule_public(self):
        self.all_stages(); self.job["stages"]["agenda"]["meta"]["visibility"] = "public"
        self.blocked("agenda")
    def test_cli_real_entry(self):
        self.all_stages()
        (self.root/"job.json").write_text(json.dumps(self.job))
        h=self.root/"history.json"; h.write_text(json.dumps(self.history))
        with patch.object(sys, "argv", ["esteira.py", str(self.root), str(h)]), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(E.main(),0)
        self.assertTrue(json.loads(out.getvalue())["ready_for_private_review"])
if __name__=="__main__": unittest.main()
