import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from cora import compare, diagnose

def clean(**extra):
    return dict(dict(pausas_protegidas_ms=[[500,900]], silencios_ms=[[570,790]],
           cortes_propostos_ms=[], faixas_voz_sha256=["a"*64], videos_anteriores_sha256=[],
           temas_anteriores=[], chave_tema="farm de cobre", video_sha256="b"*64,
           revisao_voz_na_mixagem="sem_duplicacao"), **extra)

def row(key, base, candidate, signals):
    return dict(id=key, grupo=key, base=base, candidato=candidate, esperado=signals)

def sample():
    silent=clean(silencios_ms=[[1200,1800]])
    double=clean(faixas_voz_sha256=["a"*64,"a"*64])
    repeated=clean(videos_anteriores_sha256=["b"*64])
    return [
        row("pausa_intencional",clean(cortes_propostos_ms=[[510,790]]),clean(),[]),
        row("silencio_acidental",silent,silent,["SILENCIO_NAO_JUSTIFICADO"]),
        row("voz_duplicada",double,double,["VOZ_DUPLICADA"]),
        row("video_repetido",repeated,repeated,["VIDEO_OU_TEMA_REPETIDO"]),
    ]

class Cora(unittest.TestCase):
    def test_protects_pause(self):
        self.assertEqual(diagnose(clean())["sinais"],[])
        self.assertIn("CORTE_EM_PAUSA_PROTEGIDA",diagnose(clean(cortes_propostos_ms=[[700,1000]]))["sinais"])

    def test_partial_overlap_does_not_hide_silence(self):
        self.assertIn("SILENCIO_NAO_JUSTIFICADO",diagnose(clean(silencios_ms=[[850,1100]]))["sinais"])

    def test_identical_tracks(self):
        self.assertIn("VOZ_DUPLICADA",diagnose(clean(faixas_voz_sha256=["a"*64]*2))["sinais"])

    def test_mix_review_uncertain(self):
        self.assertEqual(diagnose(clean(revisao_voz_na_mixagem="inconclusiva"))["acao"],"reter_para_revisao")

    def test_repeat_by_theme(self):
        self.assertIn("VIDEO_OU_TEMA_REPETIDO",diagnose(clean(temas_anteriores=[" FARM DE COBRE "]))["sinais"])

    def test_good_comparison_cannot_activate_or_publish(self):
        out=compare(sample())
        self.assertEqual(out["resultado"],"candidato_para_revisao")
        self.assertFalse(out["ativar_producao"])
        self.assertFalse(out["publicar"])

    def test_regression_retains(self):
        cases=sample()
        cases[2]["candidato"]=clean()
        out=compare(cases)
        self.assertEqual(out["regressoes"],["voz_duplicada"])
        self.assertEqual(out["resultado"],"reter")

    def test_incomplete_comparison_retains(self):
        self.assertEqual(compare(sample()[:1])["resultado"],"reter")

    def test_bad_input_fails_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json"
            p.write_text(json.dumps(clean(video_sha256="erro")),encoding="utf-8")
            cmd=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("cora.py")),"diagnostico",str(p)],capture_output=True)
            self.assertEqual(cmd.returncode,2)
            self.assertFalse(cmd.stdout)

    def test_cli_example(self):
        p=Path(__file__).with_name("exemplo.json")
        cmd=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("cora.py")),"comparar",str(p)],capture_output=True,check=True)
        self.assertEqual(json.loads(cmd.stdout)["resultado"],"candidato_para_revisao")
