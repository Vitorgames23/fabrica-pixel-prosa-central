#!/usr/bin/env python3
"""Dry-run da unificação das duas fábricas (T-0012). Sem rede, sem upload, sem tokens."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MA = ROOT / "multiagente"
sys.path.insert(0, str(MA))
import unificacao as U  # noqa: E402


def base(**kw):
    d = {
        "versao": 1,
        "agente": "chatgpt",
        "origem": "cloud-studio",
        "tipo": "revisao",
        "canal": "pixel",
        "data": "2026-11-29",
        "formato": "short",
        "estado": "em_revisao",
        "resumo": "Conferi o roteiro da teoria de hoje: três iniciais distintos, sem evoluir um no outro.",
        "tarefa": "T-0012",
        "evidencias": ["https://github.com/Vitorgames23/fabrica-pixel-prosa-central/blob/main/PROTOCOLO.md"],
        "bloqueios": [],
        "canal_dia": {"codigo": 4, "estado": "PRIVADO"},
        "criado_em": "2026-11-29T13:00:00-03:00",
    }
    d.update(kw)
    return d


class TestValidar(unittest.TestCase):
    def test_aceita_valido(self):
        ok, erros, s = U.validar_handoff(base())
        self.assertTrue(ok, erros)
        self.assertEqual(s["chave"], "pixel:2026-11-29:short")
        self.assertEqual(s["origem"], "cloud-studio")
        self.assertNotIn("studio.youtube.com", json.dumps(s))

    def test_envolve_acao_handoff(self):
        ok, erros, s = U.validar_handoff({"agente": "chatgpt", "acao": "handoff", "handoff": base()})
        self.assertTrue(ok, erros)
        self.assertEqual(s["agente"], "chatgpt")

    def test_recusa_segredo(self):
        ok, erros, s = U.validar_handoff(base(resumo="token " + "ya" + "29." + 'AHES6Zsecretovalormenor32charsXX'))
        self.assertFalse(ok)
        self.assertIsNone(s)
        self.assertTrue(any("segredo" in e for e in erros))

    def test_recusa_caminho_box(self):
        ok, erros, s = U.validar_handoff(base(resumo="vídeo em /home/box/tools/canal-pipeline/foo.mp4"))
        self.assertFalse(ok)
        self.assertIsNone(s)

    def test_recusa_mcp(self):
        ok, erros, s = U.validar_handoff(base(resumo="chame http://127.0.0.1:8795/mcp"))
        self.assertFalse(ok)
        self.assertIsNone(s)

    def test_recusa_url_repo_privado(self):
        ev = ["https://github.com/Vitorgames23/pixel-prosa-producao-privada/blob/main/interno.md"]
        ok, erros, s = U.validar_handoff(base(evidencias=ev))
        self.assertFalse(ok)
        self.assertIsNone(s)

    def test_recusa_studio(self):
        ev = ["https://studio.youtube.com/video/bHhbZo7XnFc/edit"]
        ok, erros, s = U.validar_handoff(base(evidencias=ev))
        self.assertFalse(ok)

    def test_recusa_tema_bloqueado(self):
        ok, erros, s = U.validar_handoff(base(resumo="teoria de GTA 6 no trailer"))
        self.assertFalse(ok)
        self.assertIsNone(s)

    def test_recusa_campo_extra(self):
        d = base()
        d["roteiro_completo"] = "texto longo"
        ok, erros, s = U.validar_handoff(d)
        self.assertFalse(ok)

    def test_recusa_midia(self):
        d = base()
        d["resumo"] = "anexo data:audio/wav;base64,AAAA"
        ok, erros, s = U.validar_handoff(d)
        self.assertFalse(ok)

    def test_nome_repo_auxiliar_pode_aparecer_no_resumo(self):
        ok, erros, s = U.validar_handoff(base(
            resumo="Teste ficou no repo auxiliar pixel-prosa-producao-privada; só metadados vêm para cá."
        ))
        self.assertTrue(ok, erros)


class TestDedupTrava(unittest.TestCase):
    def test_proposta_bloqueada_quando_privado(self):
        ok, _, s = U.validar_handoff(base(tipo="proposta", estado="proposto", canal_dia={"codigo": 4, "estado": "PRIVADO"}))
        self.assertTrue(ok)
        pode, msg = U.pode_registrar(s, ec=4, existentes=[])
        self.assertFalse(pode)
        self.assertIn("trava canal-dia", msg)

    def test_proposta_bloqueada_quando_github_cuida(self):
        ok, _, s = U.validar_handoff(base(tipo="proposta", estado="proposto", data="2026-11-30"))
        self.assertTrue(ok)
        pode, msg = U.pode_registrar(s, ec=5, existentes=[])
        self.assertFalse(pode)
        self.assertIn("GITHUB", msg)

    def test_proposta_livre_quando_pendente(self):
        ok, _, s = U.validar_handoff(base(tipo="proposta", estado="proposto", canal="anime",
                                          canal_dia={"codigo": 1, "estado": "PENDENTE"}))
        self.assertTrue(ok)
        pode, msg = U.pode_registrar(s, ec=1, existentes=[])
        self.assertTrue(pode, msg)

    def test_dedup_proposta_mesma_chave(self):
        ok, _, s1 = U.validar_handoff(base(tipo="proposta", estado="proposto", canal="anime",
                                           canal_dia={"codigo": 1, "estado": "PENDENTE"}))
        self.assertTrue(ok)
        pode, _ = U.pode_registrar(s1, ec=1, existentes=[])
        self.assertTrue(pode)
        ok, _, s2 = U.validar_handoff(base(tipo="proposta", estado="proposto", canal="anime",
                                           resumo="segunda proposta do mesmo short",
                                           canal_dia={"codigo": 1, "estado": "PENDENTE"},
                                           criado_em="2026-11-29T13:10:00-03:00"))
        self.assertTrue(ok)
        pode, msg = U.pode_registrar(s2, ec=1, existentes=[s1])
        self.assertFalse(pode)
        self.assertIn("duplicata", msg)

    def test_trava_e_por_canal_data_qualquer_formato(self):
        """Mesmo o longo fica travado se o dia do canal já tem PRIVADO/FEITO."""
        ok, _, s = U.validar_handoff(base(tipo="proposta", estado="proposto", formato="longo",
                                          canal_dia={"codigo": 4, "estado": "PRIVADO"}))
        self.assertTrue(ok)
        pode, msg = U.pode_registrar(s, ec=4, existentes=[])
        self.assertFalse(pode)
        self.assertIn("trava canal-dia", msg)

    def test_revisao_permitida_com_trava(self):
        ok, _, s = U.validar_handoff(base(tipo="revisao", estado="em_revisao"))
        self.assertTrue(ok)
        pode, msg = U.pode_registrar(s, ec=4, existentes=[])
        self.assertTrue(pode, msg)

    def test_dedup_revisao_igual(self):
        ok, _, s1 = U.validar_handoff(base(tipo="revisao", estado="em_revisao"))
        ok, _, s2 = U.validar_handoff(base(tipo="revisao", estado="em_revisao",
                                           resumo="mesmo estado de novo",
                                           criado_em="2026-11-29T13:20:00-03:00"))
        self.assertTrue(ok)
        pode, msg = U.pode_registrar(s2, ec=4, existentes=[s1])
        self.assertFalse(pode)
        self.assertIn("duplicata", msg)

    def test_revisao_pode_avancar_estado(self):
        ok, _, s1 = U.validar_handoff(base(tipo="revisao", estado="em_revisao"))
        ok, _, s2 = U.validar_handoff(base(tipo="revisao", estado="revisado_ok",
                                           resumo="passei a revisão: roteiro ok",
                                           criado_em="2026-11-29T13:25:00-03:00"))
        self.assertTrue(ok)
        pode, msg = U.pode_registrar(s2, ec=4, existentes=[s1])
        self.assertTrue(pode, msg)


class TestStoreDryRun(unittest.TestCase):
    def test_dry_run_nao_escreve(self):
        with tempfile.TemporaryDirectory() as td:
            store = Path(td)
            ok, _, s = U.validar_handoff(base())
            self.assertTrue(ok)
            r = U.registrar(s, store, ec=4, dry_run=True)
            self.assertTrue(r["ok"])
            self.assertTrue(r["dry_run"])
            self.assertFalse(r["escrito"])
            self.assertFalse((store / "indice.jsonl").exists())

    def test_escreve_e_exporta_publico(self):
        with tempfile.TemporaryDirectory() as td:
            store = Path(td)
            ok, _, s = U.validar_handoff(base())
            r = U.registrar(s, store, ec=4, dry_run=False)
            self.assertTrue(r["escrito"])
            pub = U.exportar_publico(store)
            self.assertEqual(len(pub["itens"]), 1)
            self.assertEqual(pub["itens"][0]["chave"], "pixel:2026-11-29:short")
            blob = json.dumps(pub)
            self.assertNotRegex(blob, r"ya29\.|GOCSPX-|github_pat_|/home/box")


class TestCaixa(unittest.TestCase):
    def test_acao_handoff_dry_run(self):
        with tempfile.TemporaryDirectory() as td:
            d = {"agente": "chatgpt", "acao": "handoff", "handoff": base()}
            r = U.aplicar_acao_handoff(d, Path(td), ec_por_canal={"pixel": 4}, dry_run=True)
            self.assertTrue(r["ok"])
            self.assertTrue(r["dry_run"])
            self.assertFalse(r["escrito"])

    def test_recusa_agente_grok_pela_caixa(self):
        with tempfile.TemporaryDirectory() as td:
            d = {"agente": "grok", "acao": "handoff", "handoff": base(agente="grok")}
            with self.assertRaises(ValueError):
                U.aplicar_acao_handoff(d, Path(td), dry_run=True)


class TestRetratoPainel(unittest.TestCase):
    def _estado(self, tmp: Path):
        (tmp / "canal-dia").mkdir(parents=True)
        (tmp / "canal-dia-box").mkdir()
        (tmp / "canal-dia" / "ATIVO.json").write_text(json.dumps({
            "_leia": "não alterar neste teste",
            "pixel": True, "anime": False, "manga": False,
            "a_partir_de": {"pixel": "2026-11-30"},
        }, ensure_ascii=False), encoding="utf-8")
        ativo_sha = (tmp / "canal-dia" / "ATIVO.json").read_bytes()
        (tmp / "canal-dia-box" / "pixel.json").write_text(json.dumps({
            "canal": "pixel", "data": "2026-11-29", "ec": 4,
            "msg": "pixel 2026-11-29: ENVIADO PRIVADO pelo box",
        }), encoding="utf-8")
        (tmp / "canal-dia-box" / "anime.json").write_text(json.dumps({
            "canal": "anime", "data": "2026-11-29", "ec": 1, "msg": "PENDENTE",
        }), encoding="utf-8")
        (tmp / "canal-dia-box" / "manga.json").write_text(json.dumps({
            "canal": "manga", "data": "2026-11-29", "ec": 1, "msg": "PENDENTE",
        }), encoding="utf-8")
        (tmp / "status.json").write_text(json.dumps({
            "data": "2026-11-29", "loop": {"rodando": True},
            "canais": [
                {"canal": "pixel", "codigo": 4, "estado": "ENVIADO PRIVADO (falta Público)"},
                {"canal": "anime", "codigo": 1, "estado": "PENDENTE"},
                {"canal": "manga", "codigo": 1, "estado": "PENDENTE"},
            ],
        }), encoding="utf-8")
        ok, _, s = U.validar_handoff(base())
        (tmp / "handoff.json").write_text(json.dumps({"itens": [s]}, ensure_ascii=False), encoding="utf-8")
        return ativo_sha

    def test_retrato_junta_as_duas(self):
        with tempfile.TemporaryDirectory() as td:
            estado = Path(td)
            sha = self._estado(estado)
            tarefas = {"tarefas": [
                {"id": "T-0012", "titulo": "Unificar operação editorial", "estado": "em_andamento"},
                {"id": "T-0004", "titulo": "Autorização do Vitor para MCP", "estado": "aberta"},
            ]}
            diario = [
                {"quando": "2026-11-29T13:00:00-03:00", "agente": "grok", "tipo": "teste",
                 "resumo": "dry-run da unificação passou", "tarefa": "T-0012"},
            ]
            r = U.retrato_fabricas(estado, "2026-11-29", tarefas=tarefas, diario=diario)
            ids = [f["id"] for f in r["fabricas"]]
            self.assertEqual(ids, ["original", "chatgpt-auxiliar"])
            self.assertTrue(r["fabricas"][0]["publica"])
            self.assertFalse(r["fabricas"][1]["publica"])
            orig = {c["canal"]: c for c in r["fabricas"][0]["canais"]}
            self.assertEqual(orig["pixel"]["executor"], "box")  # a_partir_de 30/11
            self.assertEqual(orig["pixel"]["estado"], "PRIVADO")
            self.assertFalse(orig["pixel"]["github_ativo_nesta_data"])
            # amanhã o Pixel seria do GitHub — consulta, sem mudar ATIVO
            r2 = U.retrato_fabricas(estado, "2026-11-30", tarefas=tarefas, diario=diario)
            orig2 = {c["canal"]: c for c in r2["fabricas"][0]["canais"]}
            self.assertEqual(orig2["pixel"]["executor"], "github-actions")
            self.assertTrue(orig2["pixel"]["github_ativo_nesta_data"])
            self.assertEqual(orig2["anime"]["executor"], "box")
            # ATIVO.json intacto
            self.assertEqual((estado / "canal-dia" / "ATIVO.json").read_bytes(), sha)
            # handoff do auxiliar aparece só no dia 29
            self.assertEqual(len(r["fabricas"][1]["handoffs_hoje"]), 1)
            self.assertEqual(len(r2["fabricas"][1]["handoffs_hoje"]), 0)
            self.assertEqual(r["quadro"]["em_andamento"], 1)
            blob = json.dumps(r)
            self.assertNotRegex(blob, r"ya29\.|GOCSPX-|github_pat_|/home/box|127\.0\.0\.1:8795")
            # o nome do repo auxiliar pode aparecer, mas não o URL
            self.assertNotIn("github.com/Vitorgames23/pixel-prosa-producao-privada", blob)


class TestPainelBuild(unittest.TestCase):
    def test_painel_dados_emite_fabricas(self):
        import importlib.util, shutil, subprocess
        repo = Path("/workspace/unificacao-fabricas-pr")
        script = repo / ".github/scripts/painel_dados.py"
        self.assertTrue(script.is_file())
        src = repo / "netlify/fabrica-app"
        self.assertTrue((src / "index.html").is_file())
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            estado = td / "estado"
            estado.mkdir()
            # reusa o montador do retrato
            aux = TestRetratoPainel()
            aux._estado(estado)
            out = td / "painel"
            r = subprocess.run(
                [sys.executable, str(script), "--src", str(src), "--estado", str(estado), "--out", str(out)],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(r.returncode, 0, r.stdout + "\n" + r.stderr)
            fab_p = out / "data" / "fabricas.json"
            self.assertTrue(fab_p.is_file(), r.stdout)
            fab = json.loads(fab_p.read_text(encoding="utf-8"))
            self.assertEqual([f["id"] for f in fab["fabricas"]], ["original", "chatgpt-auxiliar"])
            self.assertTrue(fab["fabricas"][0]["publica"])
            self.assertFalse(fab["fabricas"][1]["publica"])
            html = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="fabricas"', html)
            blob = fab_p.read_text(encoding="utf-8") + html
            self.assertNotRegex(blob, r"ya29\.|GOCSPX-|github_pat_|/home/box|127\.0\.0\.1:8795")
            # ATIVO.json do estado de entrada permanece igual
            self.assertIn("a_partir_de", (estado / "canal-dia" / "ATIVO.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
