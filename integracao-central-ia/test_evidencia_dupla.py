import unittest
from unittest.mock import Mock
from evidencia_dupla import revisar, objeto

class Evidencia(unittest.TestCase):
    def setUp(self):
        self.f={"id":"m-1","canal":"manga","sha256":"a"*64,"trecho":"Texto de ensaio","evidencias":{}}
        self.ia=Mock(return_value={"estado":"categoria_em_comum","categoria_sugerida":"fonte"})
    def add(self,key,estado,car="b"):
        self.f["evidencias"][key]={"estado":estado,"sha256_relatorio":None if estado=="pendente" else car*64,
                                     "sha256_versao":"a"*64}
    def runf(self):
        return revisar(self.f,consultar=self.ia)
    def test_consenso_errado_nao_troca_direitos_por_fonte(self):
        self.add("licenca_midias","problema")
        r=self.runf()
        self.assertEqual(r["problemas_registrados"],["direitos"])
        self.assertTrue(r["sugestao_conflita"])
        self.assertFalse(r["autorizado_publicar"])
    def test_sem_evidencias_nao_libera(self):
        r=self.runf()
        self.assertEqual(len(r["evidencias_pendentes"]),4)
        self.assertEqual(r["status"],"evidencias_pendentes")
    def test_problemas_multiplos(self):
        self.add("audio_final","problema")
        self.add("historico","problema","c")
        self.assertEqual(self.runf()["problemas_registrados"],["audio","duplicado"])
    def test_tudo_confirmado_exige_humano(self):
        for k,c in zip(("fonte_factual","licenca_midias","audio_final","historico"),"bcde"):
            self.add(k,"confirmado",c)
        r=self.runf()
        self.assertTrue(r["revisao_humana"])
        self.assertFalse(r["autorizado_publicar"])
    def test_outra_versao_nao_consulta_ia(self):
        self.add("audio_final","problema")
        self.f["sha256"]="d"*64
        with self.assertRaises(ValueError): self.runf()
        self.ia.assert_not_called()
    def test_reuso_relatorio(self):
        self.add("audio_final","problema")
        self.add("historico","problema")
        with self.assertRaises(ValueError): self.runf()
    def test_chaves_duplicadas(self):
        with self.assertRaises(ValueError): objeto([("id","um"),("id","dois")])
    def test_audio_pendente(self):
        self.add("audio_final","pendente")
        self.assertIn("audio",self.runf()["evidencias_pendentes"])
    def test_estado_invalido(self):
        self.add("audio_final","publicar")
        with self.assertRaises(ValueError): self.runf()
    def test_ia_indisponivel_mantem_problema(self):
        self.add("licenca_midias","problema")
        self.ia.return_value={"estado":"parecer_incompleto","categoria_sugerida":None}
        self.assertEqual(self.runf()["status"],"problema_registrado")
