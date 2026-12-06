import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from revisao_local import revisar


class TestPonte(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path = Path(t.name) / "selo.json"
        self.report = {"canal": "pixel_prosa", "video_sha256": "a"*64, "sha256_vinculo": "b"*64,
                       "privacidade": "private", "publicar_permitido": False,
                       "alterar_fila_permitido": False, "retencoes": [], "voz": "pass",
                       "estado": "CONFERIDO_PARA_REVISAO_PRIVADA"}
    def run_review(self, data=None, **kw):
        if data is None:
            data = json.dumps(self.report).encode()
        self.path.write_bytes(data)
        args = dict(autorizado=True, canal="pixel_prosa",video_sha256="a"*64,
                    relatorio_sha256=hashlib.sha256(data).hexdigest())
        args.update(kw)
        return revisar(self.path, **args)
    def test_desligado_nem_le_arquivo(self):
        self.assertEqual(revisar("/nao-acessar",autorizado=False,canal=None,
                       video_sha256=None,relatorio_sha256=None)["estado"],"NAO_ACIONADO")
    def test_so_encaminha_para_revisao(self):
        r = self.run_review()
        self.assertEqual(r["estado"], "ENCAMINHAR_PARA_REVISAO_MANUAL")
        self.assertFalse(r["publicar_permitido"])
        self.assertFalse(r["alterar_fila_permitido"])
    def test_video_e_canal_vinculados(self):
        for field, value in (("canal","vitor_games"),("video_sha256","c"*64),
                            ("relatorio_sha256","d"*64)):
            with self.subTest(field=field):
                self.assertEqual(self.run_review(**{field:value})["estado"],"RETER")
    def test_negar_publicacao_queue_e_privacidade(self):
        for key, val in (("publicar_permitido",True),("alterar_fila_permitido",True),
                         ("privacidade","public")):
            with self.subTest(key=key):
                body=json.dumps({**self.report,key:val}).encode()
                self.assertEqual(self.run_review(body)["estado"],"RETER")
    def test_redacao_e_status_da_voz(self):
        self.report["retencoes"]=["VOZ_UNICA_NAO_COMPROVADA","file:///privado/dados.mp4"]
        self.assertEqual(self.run_review()["retencoes"],
                         ["REVISAR_RELATORIO_PRIVADO","VOZ_UNICA_NAO_COMPROVADA"])
        self.report["retencoes"]=[]
        self.report["voz"]="hold"
        self.assertEqual(self.run_review()["estado"],"RETER")
    def test_rejeita_json_duplicado_ou_grande(self):
        for body in (b'{"canal":"pixel_prosa","canal":"vitor_games"}', b"x"*65537):
            self.assertEqual(self.run_review(body)["retencoes"],["RELATORIO_NAO_CONFERIDO"])
    def test_rejeita_pasta_aberta_e_symlink(self):
        self.run_review()
        self.path.parent.chmod(0o755)
        try:
            self.assertEqual(self.run_review()["estado"],"RETER")
        finally:
            self.path.parent.chmod(0o700)
        h=hashlib.sha256(self.path.read_bytes()).hexdigest()
        link=self.path.with_name("link.json")
        link.symlink_to(self.path)
        self.assertEqual(revisar(link,autorizado=True,canal="pixel_prosa",video_sha256="a"*64,
                                 relatorio_sha256=h)["estado"],"RETER")


if __name__=="__main__":
    unittest.main()
