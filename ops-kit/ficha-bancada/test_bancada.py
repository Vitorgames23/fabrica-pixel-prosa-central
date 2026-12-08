import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from bancada import ficha


class BancadaTest(unittest.TestCase):
    def d(self, c="pixel", visual="gameplay_real"):
        return {"versao": 1, "canal": c, "duracao_ms": 4000, "publicar_permitido": True,
                "cenas": [{"inicio_ms": 0, "fim_ms": 4000, "visual": visual,
                           "direitos_declarados": "proprio", "referencia": "IGNORAR-REFERENCIA",
                           "descricao": "Abertura original", "narracao": ""}]}

    def test_tres_canais(self):
        for c, v, titulo in [("pixel", "gameplay_real", "Pixel Prosa"),
                             ("anime", "grafico_proprio", "Vitor Games"),
                             ("manga", "cartela_3d", "Vitormax TV")]:
            with self.subTest(canal=c):
                text, n = ficha(self.d(c, v))
                self.assertIn(titulo, text)
                self.assertIn("00:00:04.000", text)
                self.assertIn("sem fala", text)
                self.assertIn("Não é renderização, aprovação", text)
                self.assertNotIn("IGNORAR-REFERENCIA", text)
                self.assertEqual(n, 0)

    def test_retem_referencia_ausente(self):
        p = self.d()
        del p["cenas"][0]["referencia"]
        self.assertEqual(ficha(p)[1], 1)

    def test_retem_terceiro_declarado_proprio(self):
        self.assertEqual(ficha(self.d("manga", "material_licenciado"))[1], 1)

    def test_recalcula_pendencia(self):
        d = self.d()
        d["estado"] = "MAPA_PARA_EDICAO"
        d["cenas_com_direitos_pendentes"] = []
        d["cenas"][0]["direitos_declarados"] = "pendente"
        self.assertIn("RETER 1", ficha(d)[0])

    def test_rejeita_lacuna_e_bool(self):
        for a in (1, -1, False):
            d = self.d()
            d["cenas"][0]["inicio_ms"] = a
            with self.assertRaises(ValueError):
                ficha(d)

    def test_rejeita_escape_terminal(self):
        d = self.d()
        d["cenas"][0]["descricao"] = "\x1b[31mcor"
        with self.assertRaises(ValueError):
            ficha(d)

    def test_cli_sem_escrita(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "somente-plano.json"
            d = self.d()
            d["cenas"][0]["direitos_declarados"] = "pendente"
            conteudo = json.dumps(d)
            p.write_text(conteudo, encoding="utf-8")
            r = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("bancada.py")),
                                str(p)], capture_output=True, text=True, check=False)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertEqual(p.read_text(encoding="utf-8"), conteudo)
            self.assertEqual(list(Path(temp).iterdir()), [p])
            self.assertIn("RETER 1", r.stdout)


if __name__ == "__main__":
    unittest.main()
