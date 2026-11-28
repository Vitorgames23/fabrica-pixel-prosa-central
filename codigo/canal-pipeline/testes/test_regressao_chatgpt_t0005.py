"""Testes offline de T-0005/T-0001/T-0006; não acessam voz, rede ou produção."""
import ast
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]

def carregar_nos_fatos():
    tree = ast.parse((ROOT / "bin/fabrica-checar-fatos").read_text(encoding="utf-8"))
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name in {"norm", "nos_fatos"}]
    nodes += [n for n in tree.body if isinstance(n, ast.Assign)
              and any(isinstance(t, ast.Name) and t.id == "ALLOW" for t in n.targets)]
    ns = {"re": re}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<checador>", "exec"), ns)
    return ns["nos_fatos"]

class TestFatos(unittest.TestCase):
    def test_fragmentos(self):
        f = carregar_nos_fatos()
        self.assertFalse(f("222", "recorde de 22222 pontos"))
        self.assertFalse(f("2026", "codigo 12026"))
        self.assertFalse(f("1.2", "versao 11.20"))
        self.assertFalse(f("10/12", "data 10/13"))
    def test_exatos(self):
        f = carregar_nos_fatos()
        for termo in ("222", "2026", "1.2", "10/12"):
            with self.subTest(termo=termo):
                self.assertTrue(f(termo, "fonte confirma " + termo + "."))
    def test_nao_numerico(self):
        self.assertTrue(carregar_nos_fatos()("trailer", "fonte oficial"))

class TestPronuncia(unittest.TestCase):
    def test_hextris_config(self):
        c = json.loads((ROOT / "gameplay/jogos/hextris/config.json").read_text(encoding="utf-8"))
        self.assertEqual(dict(c["tts"])["Hextris"], "Héks tris")
        self.assertIn("Hextris", c["gancho"])
        self.assertIn("Hextris", c["titulo"]["pt-BR"])
    def test_marca(self):
        tree = ast.parse((ROOT / "gameplay/produzir_base.py").read_text(encoding="utf-8"))
        node = next(n for n in tree.body if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "TTS_PAIRS" for t in n.targets))
        ns = {"CFG": {}}
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<tts>", "exec"), ns)
        self.assertEqual(dict(ns["TTS_PAIRS"])["Pixel Prosa"], "Pixel Prosa")

if __name__ == "__main__":
    unittest.main()
