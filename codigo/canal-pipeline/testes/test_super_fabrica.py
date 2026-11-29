"""Testes da super-fábrica (NB-15). Rodar: /home/box/canalenv/bin/python3 -m pytest -q testes/test_super_fabrica.py"""
import json, re, sys, types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "super")); sys.path.insert(0, str(ROOT / "etapas")); sys.path.insert(0, str(ROOT / "ia-local"))
import superfabrica as SF  # noqa: E402


def test_flag_formato_ligado_a_partir_de_29_11():
    # 29/11 16:19: o Vitor pediu o formato novo valendo já (anime, mangá e Pixel); antes disso, clássico
    assert SF.formato("anime", "2026-11-28") == "classico"
    assert SF.formato("manga", "2026-11-28") == "classico"
    assert SF.formato("anime", "2026-11-29") == "resumo"
    assert SF.formato("manga", "2026-12-05") == "resumo"
    assert SF.formato("pixel", "2026-12-01") == "resumo"
    assert SF.formato("canal-que-nao-existe", "2027-01-01") == "classico"


def test_janelas_protegidas():
    from datetime import datetime
    tz = SF.agora().tzinfo
    for hm, esperado in (("14:50", "14:45-15:30"), ("16:10", "16:00-17:30"), ("19:00", "18:00-19:30"), ("15:45", None), ("20:00", None)):
        h, m = map(int, hm.split(":"))
        assert SF.janela_protegida(datetime(2026, 11, 30, h, m, tzinfo=tz)) == esperado


def test_parametros_sempre_dentro_dos_limites():
    d = json.loads(SF.PAR.read_text(encoding="utf-8"))
    for canal, vals in d["valores"].items():
        for k, v in vals.items():
            assert SF.dentro_dos_limites(k, v, d["limites"]), (canal, k, v)
    assert not SF.dentro_dos_limites("parametro_desconhecido", 1, d["limites"])
    assert not SF.dentro_dos_limites("fala_sobre_trailer_max", 0.99, d["limites"])
    assert not SF.dentro_dos_limites("gancho", "clickbait", d["limites"])


def test_super_json_nao_afrouxa_travas():
    c = SF.conf()
    t = " ".join(c["travas_nunca_afrouxar"]).lower()
    for x in ("publica", "canal-dia", "ativo.json", "pr", "roblox", "gta 6", "ia", "voz do vitor", "apagar"):
        assert x in t, x
    # parâmetros ajustáveis não incluem nada de regra/trava
    lim = json.loads(SF.PAR.read_text(encoding="utf-8"))["limites"]
    assert not any(re.search(r"publi|trava|bloq|qc|token|ativo|regra|privad", k) for k in lim)


def test_propor_nunca_sai_dos_limites():
    import aprender as AP
    d = json.loads(SF.PAR.read_text(encoding="utf-8"))
    for canal in ("anime", "manga", "pixel"):
        par = dict(d["valores"][canal])
        for c in ({"ritmo_pps": 4.0, "duracao_s": 179, "fatos_flags": 9, "n_videos_analisados": 0},
                  {"ritmo_pps": 1.0, "duracao_s": 60, "views": 1000, "likes": 1}):
            for pr in AP.propor(c, par, d["limites"]):
                # o próprio aprender recusa o que sair dos limites; aqui conferimos que a regra já respeita
                assert SF.dentro_dos_limites(pr["chave"], pr["para"], d["limites"]), pr


def test_aprender_simulado_nao_mexe_em_nada(tmp_path, monkeypatch):
    import aprender as AP
    monkeypatch.setattr(SF, "SAIDA_SUPER", tmp_path / "sf"); monkeypatch.setattr(SF, "DIARIO", tmp_path / "sf/diario.md")
    antes = SF.PAR.read_bytes()
    run = tmp_path / "2026-11-30"; (run / "_trabalho").mkdir(parents=True)
    (run / "_trabalho/roteiro.json").write_text(json.dumps({"texto_narracao": "palavra " * 500, "formato": "resumo-analise"}), encoding="utf-8")
    (run / "_trabalho/voz.info.json").write_text(json.dumps({"dur_s": 100}), encoding="utf-8")
    reg = AP.aprender(str(run), "anime", aplicar=False, chamar_ia=False)
    assert SF.PAR.read_bytes() == antes
    assert reg["aplicadas"] == [] and reg["propostas"]          # 5 palavras/s -> propõe voz mais lenta, mas não aplica
    assert (tmp_path / "sf/diario.md").is_file()


def test_roteiro_resumo_tem_abertura_honesta_e_creditos(tmp_path):
    import resumo as R
    (tmp_path / "fatos.txt").write_text("Fatos extraídos da descrição/metadados oficiais (use SÓ isto; o que não estiver aqui é teoria):\nA hero fights.", encoding="utf-8")
    M = types.SimpleNamespace(sinopse=lambda d, o: ["A hero fights."], traduzir_sinopse=lambda f: "Um herói luta.",
                              SERVICO={"netflix anime": ("Netflix", "Assista só no lugar oficial, que é a Netflix.")})
    an = {"n_videos": 3, "ranking": ["animacao"], "geral": "positiva", "pos": 9, "neg": 1,
          "temas": {"animacao": {"videos": 3, "hits": 7, "pos": 5, "neg": 0}}}
    out = R.montar_roteiro(tmp_path, "anime", {}, {"canal_oficial": "Netflix Anime"}, "Obra X", an, {"gancho": "pergunta"}, M)
    txt = " ".join(out["intro"]).lower()
    assert "bot de ia" in txt and "podem atrasar" in txt and "limite" in txt
    assert out["intro"][-1].startswith("Agora, o trailer oficial inteiro")
    assert out["outro"][-1] == "Créditos na descrição."
    assert any("três" in f for f in out["analise"])            # número por extenso e verificável
    assert all(re.search(r"\d", f) is None for f in out["analise"])


def test_trailer_que_nao_cabe_inteiro_nao_e_cortado(tmp_path, monkeypatch):
    import resumo as R
    (tmp_path / "trailer").mkdir()
    (tmp_path / "trailer/trailer.mp4").write_bytes(b"x")
    (tmp_path / "trailer/trailer.info.json").write_text(json.dumps({"channel": "Netflix Anime", "id": "abcdefghijk"}), encoding="utf-8")
    (tmp_path / "fatos.json").write_text(json.dumps({"canal": "Netflix Anime"}), encoding="utf-8")
    monkeypatch.setattr(R, "dur", lambda p: 170.0)
    try:
        R.fontes_oficiais(tmp_path, "anime", {})
        assert False, "devia recusar"
    except R.NaoCabe:
        pass
    monkeypatch.setattr(R, "dur", lambda p: 95.0)
    assert R.fontes_oficiais(tmp_path, "anime", {})["T"] == 95.0


def test_trailer_de_canal_nao_oficial_e_recusado(tmp_path, monkeypatch):
    import resumo as R
    (tmp_path / "trailer").mkdir(); (tmp_path / "trailer/trailer.mp4").write_bytes(b"x")
    (tmp_path / "trailer/trailer.info.json").write_text(json.dumps({"channel": "Canal Qualquer"}), encoding="utf-8")
    (tmp_path / "fatos.json").write_text(json.dumps({"canal": "Netflix Anime"}), encoding="utf-8")
    monkeypatch.setattr(R, "dur", lambda p: 60.0)
    try:
        R.fontes_oficiais(tmp_path, "anime", {}); assert False
    except SystemExit:
        pass


def test_cli_aliases_existem_e_nao_ha_publicar():
    import cli
    for k, p in cli.ALIAS.items():
        assert Path(p).is_file(), (k, p)
    assert "publicar" not in cli.ALIAS
    assert "yt-publicar" not in (ROOT / "super/cli.py").read_text(encoding="utf-8")


def test_super_nao_le_segredos_nem_mexe_em_ativo():
    for f in (ROOT / "super").glob("*.py"):
        s = f.read_text(encoding="utf-8")
        assert not re.search(r"token_(pixel|anime|manga)|client_secret|NETLIFY_AUTH_TOKEN|IA_CHAT_SENHA", s), f
        assert "yt-enviar" not in s and "yt-publicar" not in s, f
        assert not re.search(r"ATIVO\.json['\"]?\)?\.write|os\.remove|unlink\(|rmtree", s), f


def test_limite_duracao_respeita_perfil_do_canal():
    # o teto do formato resumo nunca passa do perfil (o mesmo que o canal-pacote valida) nem de 178 s
    for c in ("anime", "manga", "pixel"):
        lim = SF.limite_duracao(c)
        assert lim <= 178
    assert SF.limite_duracao("anime") <= 150


def test_analise_ignora_video_de_outro_trailer():
    import resumo as R
    of, o = "Hollow Knight: Silksong - Release Trailer", "Hollow Knight: Silksong"
    assert R.outro_trailer("Hollow Knight: Silksong Sea of Sorrow - Launch Trailer REACTION", of, o)
    assert R.outro_trailer("Honest Game Trailers | Hollow Knight Silksong", of, o)
    assert not R.outro_trailer("Hollow Knight: Silksong RELEASE TRAILER Reaction!", of, o)
    assert not R.outro_trailer("The Ultimate Hollow Knight: Silksong Release Date Trailer Analysis", of, o)
    assert not R.outro_trailer("SAKAMOTO DAYS Season 2 Official Trailer Reaction", "SAKAMOTO DAYS Season 2 | Official Trailer | Netflix", "SAKAMOTO DAYS Season 2")


def test_plataformas_nao_viram_personagens():
    import resumo as R
    for w in ("steam", "xbox", "nintendo", "playstation", "release", "game"):
        assert w in R.NAO_PERSONAGEM


def test_palavras_nunca_passam_do_fim_do_audio(monkeypatch):
    import resumo as R
    monkeypatch.setattr(R, "dur", lambda p: 12.6)
    ws = [{"w": "Créditos", "a": 10.0, "b": 12.2}, {"w": "na", "a": 12.2, "b": 13.6}, {"w": "descrição.", "a": 13.6, "b": 15.1}]
    out = R._cabe_no_audio(ws, Path("x.mp3"))
    assert max(w["b"] for w in out) <= 12.6
    assert [w["w"] for w in out] == ["Créditos", "na", "descrição."]
    assert R._cabe_no_audio([{"w": "ok", "a": 0.0, "b": 1.0}], Path("x.mp3"))[0]["b"] == 1.0


def test_parametros_respeitam_vigencia_e_canal(tmp_path, monkeypatch):
    p = tmp_path / "parametros.json"
    d = {"valores": {"anime": {"n_fontes": 6}, "pixel": {"n_fontes": 4}},
         "historico": [
             {"canal": "anime", "vale_a_partir_de": "2026-11-30",
              "mudancas": [{"chave": "n_fontes", "de": 4, "para": 5}]},
             {"canal": "anime", "vale_a_partir_de": "2026-12-01",
              "mudancas": [{"chave": "n_fontes", "de": 5, "para": 6}]}]}
    p.write_text(json.dumps(d), encoding="utf-8")
    monkeypatch.setattr(SF, "PAR", p)
    antes = p.read_bytes()
    assert SF.parametros("anime", "2026-11-29")["n_fontes"] == 4
    assert SF.parametros("anime", "2026-11-30")["n_fontes"] == 5
    assert SF.parametros("anime", "2026-12-01")["n_fontes"] == 6
    assert SF.parametros("pixel", "2026-11-29")["n_fontes"] == 4
    assert p.read_bytes() == antes
