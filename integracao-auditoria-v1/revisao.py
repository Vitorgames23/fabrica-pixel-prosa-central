"""Triagem local das três bases. Sem fila, rede, credenciais ou publicação."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import argparse
import hashlib
import hmac
import json
import re
import sys
import unicodedata

BASES = frozenset(('central', 'cloud', 'privada'))
CANAIS = frozenset(('pixel', 'anime', 'manga'))
FORMATOS = frozenset(('short', 'longo'))
TIPOS = frozenset(('gameplay', 'analise', 'recap', 'noticia'))
ESTADOS = frozenset(('privado', 'publicado', 'pendente', 'cancelado'))
PENDENCIAS = frozenset(('narração', 'direitos', 'imagem', 'legendas', 'render'))
MAX_JSON = 4 * 1024 * 1024
MAX_REGISTROS = 5000
RE_SHA = re.compile(r'[a-f0-9]{64}\Z')
RE_ID = re.compile(r'[a-zA-Z0-9_-]{1,80}\Z')
ALIASES = {
    'dinosaur game': 'dino',
    'dino chrome': 'dino',
    'dinossauro do chrome': 'dino',
    'chrome dino': 'dino',
    't rex runner': 'dino',
    't rex': 'dino',
    'chrome dinosaur': 'dino',
    'minecraft java edition': 'minecraft',
    'minecraft bedrock edition': 'minecraft',
}
class Invalido(ValueError):
    pass

def require(ok, code):
    if not ok:
        raise Invalido(code)

def norm(value):
    require(isinstance(value, str) and 0 < len(value) <= 280, 'TEXTO_INVALIDO')
    # Normalização estável para títulos e identificadores editoriais dos canais.
    raw = unicodedata.normalize('NFKD', value.casefold())
    raw = ''.join(ch for ch in raw if not unicodedata.combining(ch))
    val = ' '.join(''.join(ch if ch.isalnum() else ' ' for ch in raw).split())
    require(bool(val), 'TEXTO_SEM_CHAVE')
    return val

def obra(value):
    v = norm(value)
    return ALIASES.get(v, v)

def sha(value):
    require(isinstance(value, str) and RE_SHA.fullmatch(value), 'SHA_INVALIDO')
    return value

def ident(value):
    require(isinstance(value, str) and RE_ID.fullmatch(value), 'ID_INVALIDO')
    return value

def enum(value, values, err):
    require(isinstance(value, str) and value in values, err)
    return value

def instant(value):
    require(isinstance(value, str) and len(value) <= 40, 'DATA_INVALIDA')
    try:
        d = datetime.fromisoformat(value)
        require(d.tzinfo is not None, 'DATA_SEM_FUSO')
        return d.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise Invalido('DATA_INVALIDA') from exc

def object_pairs(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, 'CAMPO_REPETIDO')
        out[k] = v
    return out

def trusted_json(file, expected_sha):
    sha(expected_sha)
    p = Path(file)
    require(p.absolute() == p.resolve() and p.is_file(), 'ENTRADA_NAO_REGULAR')
    with p.open('rb') as f:
        b = f.read(MAX_JSON + 1)
    require(len(b) <= MAX_JSON, 'ENTRADA_GRANDE')
    require(hmac.compare_digest(hashlib.sha256(b).hexdigest(), expected_sha), 'HASH_DIVERGENTE')
    try:
        return json.loads(b.decode('utf-8'), object_pairs_hook=object_pairs)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise Invalido('JSON_INVALIDO') from exc

def media_hash(file):
    p = Path(file)
    require(p.absolute() == p.resolve() and p.is_file() and p.suffix.lower()=='.mp4', 'MP4_NAO_REGULAR')
    require(0 < p.stat().st_size <= 2 * 1024**3, 'MP4_TAMANHO_INVALIDO')
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def reg(r):
    require(isinstance(r, dict), 'REGISTRO_INVALIDO')
    a = {k:r.get(k) for k in ('id','canal','formato','tipo','obra','tema','titulo','estado','mp4_sha256')}
    ident(a['id'])
    enum(a['canal'], CANAIS, 'CANAL_INVALIDO')
    enum(a['formato'], FORMATOS, 'FORMATO_INVALIDO')
    enum(a['tipo'], TIPOS, 'TIPO_INVALIDO')
    enum(a['estado'], ESTADOS, 'ESTADO_INVALIDO')
    a['obra'], a['tema'], a['titulo'] = obra(a['obra']), norm(a['tema']), norm(a['titulo'])
    if a['mp4_sha256'] is not None:
        sha(a['mp4_sha256'])
    return a

def provas(candidate, digest):
    out = set()
    p = candidate.get('revisao')
    if not isinstance(p, dict):
        return {'REVISAO_AUSENTE'}
    for campo in PENDENCIAS:
        item = p.get(campo)
        if not isinstance(item, dict):
            out.add('FALTA_'+campo.upper());continue
        if item.get('mp4_sha256') != digest:
            out.add('REVISAO_DE_OUTRO_ARQUIVO'); continue
        if item.get('status') != 'conferido':
            out.add('PENDENTE_'+campo.upper())
    voz = p.get('narração')
    if isinstance(voz, dict):
        if type(voz.get('vozes_principais')) is not int or voz['vozes_principais'] != 1:
            out.add('VOZ_AUSENTE_OU_MULTIPLA')
        if voz.get('sobreposicao') is not False:
            out.add('SOBREPOSICAO_NAO_DESCARTADA')
    return out

def auditar(candidate, inventarios, agora):
    c = reg(candidate)
    require(c['estado']=='pendente','CANDIDATO_NAO_PENDENTE')
    sha(c['mp4_sha256'])
    agora = instant(agora)
    require(isinstance(inventarios,list) and len(inventarios)<=len(BASES),'INVENTARIOS_INVALIDOS')
    motivos = set()
    fontes = set()
    checados = 0
    duplicatas = []
    if c['canal']=='pixel' and c['tipo']=='gameplay' and c['obra']=='dino':
        motivos.add('DINO_PAUSADO')
    for i in inventarios:
        require(isinstance(i,dict) and type(i.get('schema')) is int and i['schema']==1,'INVENTARIO_INVALIDO')
        base = enum(i.get('base'),BASES,'BASE_INVALIDA')
        require(base not in fontes,'BASE_DUPLICADA')
        fontes.add(base)
        data = instant(i.get('coletado_em'))
        if data>agora+timedelta(minutes=5) or agora-data>timedelta(hours=36):
            motivos.add('HISTORICO_FORA_DA_JANELA')
        complete_channels = i.get('canais_confirmados')
        require(isinstance(complete_channels,list),'COBERTURA_INVALIDA')
        for canal in complete_channels:
            enum(canal,CANAIS,'CANAL_INVALIDO')
        require(len(set(complete_channels))==len(complete_channels),'COBERTURA_DUPLICADA')
        if set(complete_channels)!=CANAIS:
            motivos.add('COBERTURA_INCOMPLETA')
        rs = i.get('registros')
        require(isinstance(rs,list) and len(rs)<=MAX_REGISTROS,'REGISTROS_INVALIDOS')
        ids = {}
        for raw in rs:
            row = reg(raw)
            old = ids.get(row['id'])
            if old is not None:
                require(old==row,'REGISTRO_CONFLITANTE')
                continue
            ids[row['id']] = row
            if row['estado']=='cancelado':
                continue
            checados += 1
            igual = set()
            if c['mp4_sha256']==row['mp4_sha256']:
                igual.add('MESMO_VIDEO')
            if c['titulo']==row['titulo']:
                igual.add('MESMO_TITULO')
            if c['obra']==row['obra'] and c['tema']==row['tema']:
                igual.add('MESMA_PAUTA')
            if c['tipo']==row['tipo']=='gameplay' and c['obra']==row['obra']:
                igual.add('MESMO_JOGO')
            if igual:
                motivos.update(igual)
                duplicatas.append({'base':base,'id':row['id'],'sinais':sorted(igual)})
    if fontes!=BASES:
        motivos.add('BASES_FALTANDO')
    motivos.update(provas(candidate,c['mp4_sha256']))
    return {
        'schema':1,'estado':'SEGURAR' if motivos else 'ENCAMINHAR_REVISAO_HUMANA',
        'bases_conferidas':sorted(fontes),'registros_checados':checados,'motivos':sorted(motivos),
        'total_correspondencias':len(duplicatas),
        'correspondencias':sorted(duplicatas,key=lambda a:(a['base'],a['id']))[:30],
        'publicar_permitido':False,'produzir_permitido':False,'enviar_permitido':False,
    }

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidato',nargs=2,required=True,metavar=('JSON','SHA256'))
    p.add_argument('--mp4',required=True,help='cópia privada do vídeo final')
    p.add_argument('--inventario',nargs=2,action='append',default=[],metavar=('JSON','SHA256'))
    p.add_argument('--agora',required=True,help='ISO 8601 com fuso, conferido pelo operador')
    a=p.parse_args(argv)
    try:
        require(len(a.inventario)<=3,'INVENTARIOS_INVALIDOS')
        candidate=trusted_json(*a.candidato)
        require(isinstance(candidate,dict),'CANDIDATO_INVALIDO')
        require(hmac.compare_digest(media_hash(a.mp4), sha(candidate.get('mp4_sha256'))),'MP4_DIVERGENTE')
        result=auditar(candidate,[trusted_json(*i) for i in a.inventario],a.agora)
    except (Invalido,OSError,RuntimeError) as exc:
        reason=str(exc) if isinstance(exc,Invalido) else 'ENTRADA_INDISPONIVEL'
        print(json.dumps({'estado':'ENTRADA_INVALIDA','motivos':[reason],'publicar_permitido':False,'produzir_permitido':False,'enviar_permitido':False}))
        return 2
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 3 if result['estado']=='SEGURAR' else 0
if __name__=='__main__':
    sys.exit(main())
