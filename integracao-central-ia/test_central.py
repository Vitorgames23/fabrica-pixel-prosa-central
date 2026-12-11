import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from central import analisar, entrada, relatorio, LIMITE


class Central(unittest.TestCase):
    def setUp(self):
        self.f = dict(id="t-1", canal="pixel", sha256="a"*64, areas=["fatos"])
        self.p = dict(id="t-1", canal="pixel", sha256="a"*64, area="fatos",
                      provedor="grok", resultado="ok", evidencia_sha256="b"*64)
        self.q = dict(self.p, provedor="gemini", evidencia_sha256="c"*64)

    def estado(self, *p):
        return analisar(self.f, list(p))["areas"]["fatos"]["estado"]

    def test_dois(self):
        self.assertEqual(self.estado(self.p, self.q), "dupla_revisao_declarada")
        self.assertFalse(analisar(self.f, [self.p, self.q])["autorizado_publicar"])

    def test_zero(self):
        self.assertEqual(self.estado(), "revisao_humana_necessaria")

    def test_um(self):
        self.assertEqual(self.estado(self.p), "revisao_humana_necessaria")

    def test_divergencia(self):
        self.assertEqual(self.estado(self.p, dict(self.q, resultado="corrigir")), "revisar_divergencia")

    def test_mesma_evidencia(self):
        self.assertEqual(self.estado(self.p, dict(self.q, evidencia_sha256="b"*64)), "revisao_humana_necessaria")

    def test_sem_evidencia(self):
        self.assertEqual(self.estado(self.p, dict(self.q, resultado="sem_evidencia")), "revisao_humana_necessaria")

    def test_duplicado(self):
        with self.assertRaises(ValueError):
            self.estado(self.p, self.p)

    def test_sha_de_outra_versao(self):
        with self.assertRaises(ValueError):
            self.estado(dict(self.p, sha256="e"*64))

    def test_outro_canal(self):
        with self.assertRaises(ValueError):
            self.estado(dict(self.p, canal="anime"))

    def test_provedor_fora_da_area(self):
        with self.assertRaises(ValueError):
            self.estado(dict(self.p, provedor="ollama"))

    def test_validacao_canal(self):
        with self.assertRaises(ValueError):
            analisar(dict(self.f, canal="qualquer"), [])

    def test_areas_repetidas(self):
        with self.assertRaises(ValueError):
            analisar(dict(self.f, areas=["fatos", "fatos"]), [])

    def test_campos_extras(self):
        with self.assertRaises(ValueError):
            self.estado(dict(self.p, token="nao-deve-ser-aceito"))

    def test_limite(self):
        with self.assertRaises(ValueError):
            entrada(b"x"*(LIMITE+1))

    def test_json_duplicado(self):
        with self.assertRaises(ValueError):
            entrada(b'{"a":1,"a":2}')

    def test_diagnostico(self):
        with patch("central.shutil.which", return_value=None):
            r = relatorio()
        self.assertFalse(r["ferramentas"]["ffmpeg"])
        self.assertEqual(len(r["provedores"]), 4)
        self.assertTrue(all(p["conexao"]=="nao_verificada" for p in r["provedores"].values()))
        self.assertFalse(r["rede"])

    def test_cli(self):
        r = subprocess.run([sys.executable, "-B", "central.py", "triagem"], input=json.dumps(
            {"ficha":self.f,"pareceres":[self.p,self.q]}), text=True,capture_output=True)
        self.assertEqual(r.returncode, 0)
        self.assertFalse(json.loads(r.stdout)["autorizado_publicar"])

    def test_cli_rejeita_sem_ficha(self):
        r = subprocess.run([sys.executable, "-B", "central.py", "triagem"], input='{}',
                           text=True,capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "")
