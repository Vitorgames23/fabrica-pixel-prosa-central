import copy
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import auditar_stack as a

class Auditoria(unittest.TestCase):
    def setUp(self):
        self.base = {"schema": 1, "smoke_render": True, "ferramentas":
                     {n: {"estado": "ok", "versao": "1.0"} for n in a.ESSENCIAIS + ("node",)}}

    def test_nunca_autoriza_producao(self):
        res = a.comparar(self.base, self.base)
        self.assertEqual(res["estado"], "PRONTO_PARA_REGRESSAO")
        self.assertFalse(res["autoriza_producao"])

    def test_essencial_ausente_mesmo_sem_baseline(self):
        alt = copy.deepcopy(self.base)
        del alt["ferramentas"]["piper"]
        self.assertIn("piper:indisponivel", a.comparar(alt, alt)["problemas"])

    def test_perda_de_capacidade_opcional(self):
        alt = copy.deepcopy(self.base)
        alt["ferramentas"]["node"] = {"estado": "ausente"}
        self.assertEqual(a.comparar(self.base, alt)["estado"], "RETIDO")

    def test_smoke_ausente_retido(self):
        alt = {**self.base, "smoke_render": None}
        self.assertEqual(a.comparar(self.base, alt)["problemas"], ["smoke_render:nao_passou"])

    def test_compara_mudanca_sem_promover(self):
        alt = copy.deepcopy(self.base)
        alt["ferramentas"]["python"]["versao"] = "3.12"
        self.assertEqual(a.comparar(self.base, alt)["mudancas"], ["python"])

    def test_schema_booleano_rejeitado(self):
        with self.assertRaises(ValueError):
            a.comparar(self.base, {**self.base, "schema": True})

    def test_saida_cli_nao_divulga_caminho(self):
        with patch.object(a.shutil, "which", return_value="/privado/tool"), patch.object(
            a, "executar", return_value=SimpleNamespace(stdout="tool 1.2.3 token-secreto", stderr="")):
            self.assertEqual(a.cli(("tool", "--version")), {"estado": "ok", "versao": "1.2.3"})

    def test_falha_em_timeout(self):
        with patch.object(a.shutil, "which", return_value="/privado/tool"), patch.object(
            a, "executar", side_effect=a.subprocess.TimeoutExpired("tool", 1)):
            self.assertEqual(a.cli(("tool", "--version")), {"estado": "falha_na_sondagem"})

    def test_inventario_nao_chama_servicos_de_ia(self):
        self.assertEqual(set(a.IAS), {"chatgpt", "grok", "gemini", "ollama"})
        self.assertNotIn("chatgpt", a.COMANDOS)
        self.assertNotIn("grok", a.COMANDOS)
        self.assertNotIn("gemini", a.COMANDOS)
