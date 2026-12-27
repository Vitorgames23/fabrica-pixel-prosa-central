# -*- coding: utf-8 -*-
"""super-fabrica — orquestrador ÚNICO da fábrica (box + GitHub + ChatGPT + Ollama). NB-15, 29/11/2026.

  super-fabrica status [--data D] [--json]        visão única: canal-dia, formato do dia, ATIVO.json (leitura), Ollama, caixa, loops
  super-fabrica formato --canal C [--data D]      'resumo' ou 'classico' (flag com data de início em super/super.json)
  super-fabrica resumo --canal C --work DIR ...   formato resumo + análise (super/resumo.py)
  super-fabrica testar-resumo --canal C --de PASTA_TRABALHO [--nome N]
                                                  DRY-RUN isolado: copia as fontes oficiais, gera o vídeo e passa pelos MESMOS
                                                  portões da produção (regras fixas, blocklist, qc-video, QC final, pacote). Nunca envia.
  super-fabrica aprender --canal C --pasta P [--simular]   auto-aprimoramento de um vídeo
  super-fabrica ciclo                             (chamado pelo sync a cada 5 min) aprende com vídeos novos, fora das janelas
  super-fabrica conferir-repeticao --candidato JSON --fonte NOME ARQUIVO SHA ... (só leitura)
  super-fabrica testes                            roda testes/test_super_fabrica.py
Nomes antigos continuam valendo (são os mesmos programas) e também por aqui:
  dia=canal-dia  trava=canal-trava  canal=fabrica-canal  gameplay=rodar-gameplay  autonoma=fabrica-autonoma
  checar=fabrica-checar-fatos  qc=qc-video  pacote=canal-pacote  ia=ia-local  aprender-ia=ia-local-aprender
  status-antigo=fabrica-status  sync=sincronizar-github-ciclo  bloqueio=canal-bloqueio
Nada aqui publica; 'publicar' NÃO existe neste comando (só o fluxo travado de sempre publica)."""
from __future__ import annotations
import json, os, re, shutil, subprocess, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import superfabrica as SF  # noqa: E402

ROOT = SF.ROOT
B = ROOT / "bin"
PY = "/home/box/canalenv/bin/python3"
ALIAS = {"dia": B / "canal-dia", "trava": B / "canal-trava", "canal": B / "fabrica-canal", "gameplay": ROOT / "gameplay/rodar-gameplay",
         "autonoma": B / "fabrica-autonoma", "checar": B / "fabrica-checar-fatos", "qc": B / "qc-video", "pacote": B / "canal-pacote",
         "ia": B / "ia-local", "aprender-ia": B / "ia-local-aprender", "status-antigo": B / "fabrica-status",
         "sync": ROOT / "multiagente/sincronizar-github-ciclo", "bloqueio": B / "canal-bloqueio"}
TESTES = Path(os.environ.get("SUPER_TESTES", "/home/box/super-fabrica/testes"))
ENTREGA_TESTE = Path(os.environ.get("SUPER_ENTREGA_TESTE", "/workspace/entrega/super-fabrica-teste"))


def arg(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


REGRAS_PY = r'''
import json, re, sys
from pathlib import Path
pasta, texto_p, tema = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
probs = []
texto = texto_p.read_text(encoding="utf-8") if texto_p.is_file() else ""
low = (texto + " " + tema).lower(); head = low[:800]
if not re.search(r"\b(ia|bot)\b", head): probs.append("sem abertura honesta (IA/bot) no começo")
if "limite" not in head: probs.append("sem aviso de atraso pelo limite do bot no começo")
d = json.loads((pasta / "publicar.json").read_text(encoding="utf-8")) if (pasta / "publicar.json").is_file() else {}
desc = " ".join(str(d.get(k) or "") for k in ("descricao_ptBR", "descricao_ptPT", "descricao_en", "descricao_es"))
dpt = str(d.get("descricao_ptBR") or "").lower()
if not re.search(r"\b(ia|bot)\b", dpt[:600]) or "limite" not in dpt[:600]: probs.append("descrição sem abertura honesta/aviso de limite")
if not re.search(r"https?://", desc): probs.append("sem crédito/link da fonte na descrição")
for t in ("faísca", "faisca", "free fire", "roblox", "anitube", "mangalivre", "union mangás", "animes online"):
    if t in desc.lower() + " " + low: probs.append("termo proibido: " + t)
if probs: print("REGRAS FALHOU: " + "; ".join(probs)); sys.exit(1)
print("REGRAS ok: abertura honesta + aviso de atraso, sem termos proibidos, crédito com link")
'''


def portoes(run: Path, canal: str, data: str) -> dict:
    """os MESMOS portões que o fabrica-canal usa antes de enviar (aqui só para dry-run; nada é enviado)."""
    env = dict(os.environ, CANAL=canal, FABRICA_NO_PUBLICAR="1")
    res = {}
    def r(nome, cmd, **kw):
        p = subprocess.run(cmd, capture_output=True, text=True, env=env, **kw)
        res[nome] = {"ok": p.returncode == 0, "exit": p.returncode, "saida": ((p.stdout or "") + (p.stderr or ""))[-1500:]}
        return p.returncode == 0
    r("preparar_pacote", [str(B / "fabrica-preparar-pacote"), str(run)])
    tema = (SF.jl(run / "_trabalho/roteiro.json", {}) or {}).get("tema", "")
    r("regras_fixas", [PY, "-c", REGRAS_PY, str(run), str(run / "narracao_ptBR.txt"), tema])
    r("blocklist", [str(B / "canal-bloqueio"), "pacote", str(run), "--data", data])
    vid = run / "short.mp4"
    r("qc_video", [str(B / "qc-video"), str(vid), "--outdir", str(run / "qc-autonomo")], timeout=1800)
    r("qc_final", [str(B / "fabrica-checar-fatos"), "final", "--pasta", str(run)], timeout=1800)
    r("pacote_validar", [str(B / "canal-pacote"), "validar", str(run), "--canal", canal])
    res["tudo_ok"] = all(v["ok"] for v in res.values() if isinstance(v, dict))
    SF.jw(run / "portoes.json", res)
    return res


def testar_resumo(a):
    canal = arg(a, "--canal"); de = Path(arg(a, "--de"))
    data = arg(a, "--data", date.today().isoformat())
    nome = arg(a, "--nome", f"{canal}-{data}")
    run = TESTES / nome; work = run / "_trabalho"
    work.joinpath("trailer").mkdir(parents=True, exist_ok=True)
    for f in ("trailer/trailer.mp4", "trailer/trailer.info.json", "fatos.txt", "fatos.json", "escolha.json"):
        s, d = de / f, work / f
        if s.is_file() and not d.exists():
            shutil.copy2(s, d)
    extra = [x for x in ("--sem-pesquisa", "--esperar-producao") if x in a]
    p = subprocess.run([PY, str(SF.SUPER / "resumo.py"), "--canal", canal, "--work", str(work), "--data", data] + extra)
    if p.returncode != 0:
        SF.diario(f"teste resumo {canal} ({nome}): resumo.py saiu com {p.returncode}")
        return p.returncode
    if "--esperar-producao" in a:
        SF.esperar_livre("portões (qc-video/QC final)")
    res = portoes(run, canal, data)
    ENTREGA_TESTE.mkdir(parents=True, exist_ok=True)
    dst = ENTREGA_TESTE / f"{nome}.mp4"
    if (run / "short.mp4").is_file() and not dst.exists():
        shutil.copy2(run / "short.mp4", dst)
    rs = SF.jl(work / "resumo.json", {}) or {}
    SF.diario(f"teste resumo {canal} ({nome}): {rs.get('dur_s')}s, trailer inteiro {rs.get('trailer_dur_s')}s, "
              f"{rs.get('n_videos_analisados')} vídeos analisados; portões: " + ", ".join(f"{k}={'ok' if v['ok'] else 'FALHOU'}" for k, v in res.items() if isinstance(v, dict)))
    print(json.dumps({k: (v["ok"] if isinstance(v, dict) else v) for k, v in res.items()}, ensure_ascii=False))
    print("vídeo:", dst if dst.exists() else run / "short.mp4")
    if "--aprender" in a:
        import aprender as AP
        reg = AP.aprender(str(run), canal, aplicar="--simular" not in a, chamar_ia=False)
        print("aprender:", json.dumps({k: reg[k] for k in ("propostas", "aplicadas", "recusadas")}, ensure_ascii=False)[:1500])
    return 0 if res["tudo_ok"] else 2


def ciclo(a):
    """chamado pelo sync (processo separado, não bloqueia): exporta o status único e aprende com vídeos novos."""
    import fcntl
    lk = open("/tmp/super-fabrica-ciclo.lock", "w")
    try:
        fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 0
    if "--sem-status" not in a:
        exportar_status()
    if "--so-status" in a:
        return 0
    ini = (SF.conf().get("aprendizado") or {}).get("a_partir_de") or "9999-12-31"
    if date.today().isoformat() < ini or "--sem-aprender" in a:
        return 0
    j = SF.janela_protegida()
    if j or SF.producao_ocupada():
        return 0
    import aprender as AP
    feitos = 0
    for canal, pasta in AP.pendentes():
        if SF.janela_protegida() or SF.producao_ocupada():
            break
        try:
            AP.aprender(pasta, canal, aplicar=True, chamar_ia=True); feitos += 1
        except Exception as e:
            SF.diario(f"ciclo: aprender {canal} {pasta} falhou ({type(e).__name__}: {str(e)[:120]})")
    if feitos:
        print(f"super-fabrica ciclo: {feitos} vídeo(s) analisado(s)")
    return 0


def exportar_status():
    """status único da super-fábrica no repo central (estado/super-fabrica.json + diário), lido pelo painel e pelo ChatGPT.
    Só dados públicos: estados, formatos, parâmetros e diário (sem tokens, sem mídia)."""
    try:
        clone = Path(SF.conf()["fonte_unica"]["repo_clone"])
        st = SF.status()
        st["parametros_historico"] = (SF.jl(SF.PAR, {}) or {}).get("historico", [])[-20:]
        st["formato_resumo"] = (SF.conf().get("formato_resumo") or {}).get("canais")
        st["aprendizado"] = SF.conf().get("aprendizado")
        if (clone / "estado").is_dir():
            SF.jw(clone / "estado/super-fabrica.json", st)
            if SF.DIARIO.is_file():
                linhas = SF.DIARIO.read_text(encoding="utf-8").splitlines()
                (clone / "estado/super-fabrica-diario.md").write_text("\n".join(linhas[:4] + linhas[4:][-300:]) + "\n", encoding="utf-8")
    except Exception as e:
        print(f"exportar_status: {type(e).__name__}: {e}")


def main(a):
    if not a or a[0] in ("-h", "--help", "ajuda"):
        print(__doc__); return 0
    cmd, rest = a[0], a[1:]
    if cmd == "conferir-repeticao":
        from regra_repeticao import main as conferir_repeticao
        return conferir_repeticao(rest)
    if cmd in ALIAS:
        os.execv(str(ALIAS[cmd]), [str(ALIAS[cmd])] + rest)
    if cmd == "status":
        st = SF.status(arg(rest, "--data"))
        if "--json" in rest:
            print(json.dumps(st, ensure_ascii=False, indent=1)); return 0
        print(f"SUPER-FÁBRICA — {st['agora']}  janela protegida: {st['janela_protegida'] or 'não'}  produção rodando: {'sim' if st['producao_ocupada'] else 'não'}")
        for c, v in st["canais"].items():
            print(f"  {c:6s} {v['estado']:9s} formato={v['formato']:8s} github={'sim' if v['github_ativo'] else 'não'}")
        print(f"  Ollama: {st['ollama']}  loops: produção {st['loops']['producao'] or 'PARADO'} · sync {st['loops']['sync'] or 'PARADO'}  caixa p/ ChatGPT: {st['caixa_para_chatgpt']}")
        return 0
    if cmd == "formato":
        print(SF.formato(arg(rest, "--canal"), arg(rest, "--data"))); return 0
    if cmd == "resumo":
        os.execv(PY, [PY, str(SF.SUPER / "resumo.py")] + rest)
    if cmd == "testar-resumo":
        return testar_resumo(rest)
    if cmd == "aprender":
        import aprender as AP
        reg = AP.aprender(arg(rest, "--pasta"), arg(rest, "--canal"), aplicar="--simular" not in rest, chamar_ia="--sem-ia" not in rest)
        print(json.dumps({k: reg[k] for k in ("propostas", "aplicadas", "recusadas", "vale_a_partir_de")}, ensure_ascii=False, indent=1)); return 0
    if cmd == "ciclo":
        return ciclo(rest)
    if cmd == "testes":
        return subprocess.run(["/home/box/tools/super-venv/bin/python", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(ROOT / "testes/test_super_fabrica.py")]).returncode
    print(f"comando desconhecido: {cmd}\n" + __doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
