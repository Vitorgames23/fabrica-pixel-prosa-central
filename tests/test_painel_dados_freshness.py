import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".github" / "scripts"))
import painel_dados


class PainelStatusFreshnessTests(unittest.TestCase):
    def test_stale_box_is_not_reported_as_live(self):
        today = painel_dados.hoje()
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            (state / "status.json").write_text(json.dumps({
                "data": "2026-12-03",
                "quando": "2026-12-03T00:39:08-03:00",
                "loop": {"rodando": True},
                "canais": [{"canal": "pixel", "estado": "PENDENTE", "codigo": 1}],
            }), encoding="utf-8")
            result = painel_dados.retrato(state, today, {"dias": []})
        self.assertIsNone(result["loops"]["producao"])
        self.assertTrue(all(x["estado"] == "NÃO CONFIRMADO" for x in result["canais"]))
        self.assertIn("não confirmada", result["mensagem"])
        self.assertEqual(result["atualizado"], "2026-12-03T00:39:08-03:00")

    def test_fresh_box_status_remains_visible(self):
        today = painel_dados.hoje()
        now = datetime.now(painel_dados.BRT).isoformat(timespec="seconds")
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            (state / "status.json").write_text(json.dumps({
                "data": today,
                "quando": now,
                "loop": {"rodando": True},
                "canais": [{"canal": "pixel", "estado": "PENDENTE", "codigo": 1}],
            }), encoding="utf-8")
            result = painel_dados.retrato(state, today, {"dias": []})
        self.assertIs(result["loops"]["producao"], True)
        self.assertEqual(result["canais"][0]["estado"], "PENDENTE")
        self.assertIn("Loops da fábrica rodando", result["mensagem"])

    def test_timezone_naive_timestamp_is_not_trusted(self):
        self.assertFalse(painel_dados.status_box_fresco(
            {"data": painel_dados.hoje(), "quando": datetime.now().isoformat()},
            painel_dados.hoje()
        ))


if __name__ == "__main__":
    unittest.main()
