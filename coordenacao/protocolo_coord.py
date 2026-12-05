"""Contrato de leitura para a coordenação entre fábricas. Nunca publica."""
import argparse
import json
from datetime import date
from pathlib import Path
import re

CANAIS=('pixel','anime','manga')
YT=re.compile(r'[a-zA-Z0-9_-]{11}\Z')
PRIVADOS={'enviado_privado','reprovado_privado'}
FINAIS={'publicado','enviado','privado','renderizado','processado','rascunho'}|PRIVADOS
RESERVADOS={'produzindo','delegado_box'}

def classificar(canal,dia,ativo,github=None,box=None):
    if canal not in CANAIS or date.fromisoformat(dia).isoformat()!=dia or type(ativo) is not bool:
        raise ValueError('canal_data_ou_ativo_invalido')
    if github is not None:
        if not isinstance(github,dict) or github.get('canal')!=canal or github.get('data')!=dia:
            raise ValueError('status_do_canal_nao_confere')
        status=github.get('status')
        if isinstance(status,str) and status in FINAIS:
            if status in ({'publicado'}|PRIVADOS) and not YT.fullmatch(str(github.get('video',''))):
                return 'original_inconclusivo'
            return 'original_ja_processou'
        if status=='bloqueado':
            return 'original_inconclusivo'
    if box is not None:
        if not isinstance(box,dict) or not isinstance(box.get('data'),str) or box.get('canal')!=canal:
            return 'original_inconclusivo'
        bd=box['data']
        try:
            valid=date.fromisoformat(bd).isoformat()==bd
        except ValueError:
            valid=False
        if not valid or bd>dia:
            return 'original_inconclusivo'
        if bd==dia:
            ec,busy=box.get('ec'),box.get('box_produzindo')
            if type(ec) is not int or type(busy) is not bool:
                return 'original_inconclusivo'
            if busy or ec==1:
                return 'original_reservado'
            if ec in (0,3,4):
                return 'original_ja_processou'
            return 'original_inconclusivo'
    if github is not None:
        status=github.get('status')
        if (isinstance(status,str) and status in RESERVADOS) or ativo:
            return 'original_reservado'
        return 'original_inconclusivo'
    return 'original_reservado' if ativo else 'sem_registro_publico'

def load(path):
    if path is None:
        return None
    p=Path(path)
    if not p.is_file() or p.is_symlink():
        raise ValueError('arquivo_invalido')
    with p.open('rb') as f:
        raw=f.read(131073)
    if len(raw)>131072:raise ValueError('arquivo_grande')
    def unico(kv):
        d=dict(kv)
        if len(d)!=len(kv):raise ValueError('json_duplicado')
        return d
    return json.loads(raw,object_pairs_hook=unico)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--canal',required=True,choices=CANAIS)
    p.add_argument('--data',required=True)
    p.add_argument('--github');p.add_argument('--box');p.add_argument('--ativo',action='store_true')
    a=p.parse_args()
    try:st=classificar(a.canal,a.data,a.ativo,load(a.github),load(a.box))
    except (OSError,ValueError,TypeError,RecursionError):st='original_inconclusivo'
    print(json.dumps({'canal':a.canal,'data':a.data,'estado':st,'publicar_permitido':False}))
