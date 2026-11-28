"""Testes offline de padrões de corrupção, sem chamar Ollama."""
import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def carregar():
    tree = ast.parse((ROOT / "ia-local/ialocal.py").read_text(encoding="utf-8"))
    f = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "corrupcao_roteiro")
    ns = {"re": re}
    exec(compile(ast.Module(body=[f], type_ignores=[]), "<guard>", "exec"), ns)
    return ns["corrupcao_roteiro"]

class TestIntegridade(unittest.TestCase):
    def test_quebrado(self):
        f = carregar()
        for texto in ["Olha 222:4:3.", "{doc {doc", "Olha 22222 pontos."]:
            with self.subTest(texto=texto):
                self.assertTrue(f(texto))
    def test_normal(self):
        f = carregar()
        for texto in ["Tem 22 pontos.", "O trailer dura 2:45.", "A versão 1.21 chegou.", "Ae. Olha só!"]:
            with self.subTest(texto=texto):
                self.assertFalse(f(texto))
    def test_numero_oficial(self):
        f = carregar()
        self.assertFalse(f("São 22222 pontos.", "O recorde oficial foi 22222 pontos."))
        self.assertTrue(f("São 22222 pontos.", "O recorde oficial foi 122222 pontos."))

if __name__ == "__main__":
    unittest.main()
