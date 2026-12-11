import unittest
from unittest.mock import patch
from parecer_duplo import DUPLA, consolidar, dupla

def parecer(m,c):
    return {"modelo":m,"categoria":c,"achado":"Registro do exemplo fictício para revisão.","autorizado_publicar":False}

class Dupla(unittest.TestCase):
    def test_acordo_nao_publica(self):
        r=consolidar({m:parecer(m,"direitos") for m in DUPLA})
        self.assertEqual(r["categoria_sugerida"],"direitos")
        self.assertTrue(r["revisao_humana"])
        self.assertFalse(r["autorizado_publicar"])

    def test_nenhum_nao_publica(self):
        r=consolidar({m:parecer(m,"nenhum") for m in DUPLA})
        self.assertEqual(r["estado"],"categoria_em_comum")
        self.assertTrue(r["revisao_humana"])
        self.assertFalse(r["autorizado_publicar"])

    def test_divergencia(self):
        r=consolidar({m:parecer(m,c) for m,c in zip(DUPLA,("direitos","audio"))})
        self.assertEqual(r["estado"],"parecer_divergente")
        self.assertIsNone(r["categoria_sugerida"])

    def test_ausencia(self):
        r=consolidar({DUPLA[0]:parecer(DUPLA[0],"fonte")})
        self.assertEqual(r["estado"],"parecer_incompleto")

    def test_exige_origens_distintas(self):
        r=consolidar({m:parecer(DUPLA[0],"direitos") for m in DUPLA})
        self.assertEqual(r["estado"],"parecer_incompleto")

    @patch("parecer_duplo.rodar",side_effect=[OSError(),parecer(DUPLA[1],"fonte")])
    def test_falha_chama_segundo(self,f):
        r=dupla("Texto fictício para verificar as duas rotas.")
        self.assertEqual(f.call_count,2)
        self.assertEqual(r["estado"],"parecer_incompleto")
        self.assertFalse(r["autorizado_publicar"])
