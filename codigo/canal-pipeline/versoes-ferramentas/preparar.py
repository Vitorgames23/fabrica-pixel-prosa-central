#!/usr/bin/env python3
"""Monta candidato Linux x86_64 sem tocar na instalação existente."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import tarfile
import tempfile
from urllib.request import urlopen
from urllib.parse import urlparse
import zipfile

BASE = Path(__file__).resolve().parent
HOSTS = {'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com',
         'download.blender.org','dl.google.com'}
LIMIT = 1_000_000_000

def verificado(arq, esperado):
    if not re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', esperado):
        raise ValueError('checksum inválido')
    with arq.open('rb') as stream:
        atual = hashlib.file_digest(stream,'sha256' if len(esperado)==64 else 'sha1').hexdigest()
    if atual != esperado:
        raise ValueError('checksum diferente do manifesto')

def arquivo_seguro(nome):
    p=PurePosixPath(nome)
    if p.is_absolute() or '..' in p.parts or '\\' in nome:
        raise ValueError('caminho inválido no arquivo')
    return p

def copiar(s,d,modo=0o644):
    d.parent.mkdir(parents=True,exist_ok=True)
    with d.open('xb') as out:
        shutil.copyfileobj(s,out)
    d.chmod(modo)

def abrir(arq,dst,tipo,nomes):
    if tipo=='direct':
        with arq.open('rb') as src: copiar(src,dst/'bin'/nomes[0],0o755)
    elif tipo in ('tar-bin','tar-full'):
        with tarfile.open(arq) as tar:
            if tipo=='tar-full':
                tar.extractall(dst,filter='data')
            else:
                pedacos=[m for m in tar if m.isfile() and '/bin/' in m.name and arquivo_seguro(m.name).name in nomes]
                if {PurePosixPath(m.name).name for m in pedacos}!=set(nomes) or len(pedacos)!=len(nomes):
                    raise ValueError('faltam binários ou nomes duplicados')
                for m in pedacos:
                    with tar.extractfile(m) as e: copiar(e,dst/'bin'/PurePosixPath(m.name).name,0o755)
    elif tipo in ('godot','zip-full'):
        with zipfile.ZipFile(arq) as z:
            members=[m for m in z.infolist() if not m.is_dir()]
            if tipo=='godot':
                members=[m for m in members if arquivo_seguro(m.filename).name.startswith('Godot_v')]
                if len(members)!=1: raise ValueError('binário Godot ausente ou duplicado')
            for m in members:
                p=arquivo_seguro(m.filename)
                modo=(m.external_attr>>16)
                if modo & 0o170000 == 0o120000: raise ValueError('symlink não permitido no ZIP')
                dest=dst/'bin'/'godot' if tipo=='godot' else dst/p
                with z.open(m) as e: copiar(e,dest,0o755 if tipo=='godot' or modo&0o111 else 0o644)
    else:
        raise ValueError('tipo de artefato desconhecido')

def baixar(link,dst):
    u=urlparse(link)
    if u.scheme!='https' or u.hostname not in HOSTS: raise ValueError('origem não suportada')
    with urlopen(link,timeout=45) as resp, dst.open('xb') as out:
        final=urlparse(resp.geturl())
        if final.scheme!='https' or final.hostname not in HOSTS: raise ValueError('destino não suportado')
        total=0
        for block in iter(lambda:resp.read(1024*1024),b''):
            total+=len(block)
            if total>LIMIT: raise ValueError('download maior que o limite')
            out.write(block)

def main():
    m=json.loads((BASE/'versoes.json').read_text())
    p=argparse.ArgumentParser()
    p.add_argument('--destino',type=Path,required=True)
    p.add_argument('--componente',choices=sorted(m['artefatos']),required=True)
    a=p.parse_args()
    try:
        if platform.system()!='Linux' or platform.machine()!=m['arquitetura']:
            raise ValueError('candidato preparado apenas para Linux x86_64')
        if a.destino.exists() or a.destino.is_symlink(): raise ValueError('destino já existe; use uma pasta nova')
        url,sha,kind,names,version=m['artefatos'][a.componente]
        with tempfile.TemporaryDirectory(prefix='.pixel-candidato-',dir=a.destino.parent) as temp:
            root=Path(temp); arq=root/'pacote'; payload=root/'arquivos'; payload.mkdir()
            baixar(url,arq); verificado(arq,sha); abrir(arq,payload,kind,names)
            (payload/'candidato.json').write_text(json.dumps({'componente':a.componente,'versao':version,'arquivo_verificado':sha,'producao_ativa':False})+'\n')
            a.destino.mkdir()  # sem substituir uma pasta surgida enquanto baixava
            for child in payload.iterdir(): child.rename(a.destino/child.name)
        print(f'Candidato preparado: {a.componente} {version}. Nenhuma produção alterada.')
    except (OSError,ValueError,tarfile.TarError,zipfile.BadZipFile) as e:
        print(f'RETIDO: {e}')
        return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
