import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from revisao import auditar,Invalido,norm,trusted_json
NOW='2026-12-11T17:15:00-03:00'
D='23'*32

def candidate(**kw):
 c=dict(id='a',canal='pixel',formato='short',tipo='gameplay',obra='Quebra Luz',tema='Controle do Quique',titulo='A raquete muda tudo?',estado='pendente',mp4_sha256=D)
 c.update(kw)
 c['revisao']={k:dict(mp4_sha256=c['mp4_sha256'],status='conferido') for k in ('narração','direitos','imagem','legendas','render')}
 c['revisao']['narração'].update(vozes_principais=1,sobreposicao=False)
 return c

def row(**kw):
 return dict(candidate(id='b',obra='Labirinto',titulo='Qual é a saída?',tema='Menor Rota',estado='publicado',mp4_sha256='32'*32),**kw)

def invent(*rows):
 return [dict(schema=1,base=b,coletado_em=NOW,canais_confirmados=['pixel','anime','manga'],registros=list(rows) if b=='central' else []) for b in ('central','cloud','privada')]

class Audita(unittest.TestCase):
 def run_check(self,c=None,i=None,**k):
  return auditar(c if c is not None else candidate(), i if i is not None else invent(),k.get('now',NOW))
 def assertMotivo(self,codigo,c=None,i=None):
  a=self.run_check(c,i)
  self.assertEqual(a['estado'],'SEGURAR');self.assertIn(codigo,a['motivos'])
  self.assertFalse(any(a[k] for k in ('publicar_permitido','enviar_permitido','produzir_permitido')))
 def test_encaminha_sem_authorizar(self):
  a=self.run_check(i=invent(row()))
  self.assertEqual(a['estado'],'ENCAMINHAR_REVISAO_HUMANA');self.assertEqual(a['registros_checados'],1)
  self.assertFalse(a['publicar_permitido']);self.assertFalse(a['enviar_permitido'])
 def test_falta_inventarios(self): self.assertMotivo('BASES_FALTANDO',i=[])
 def test_historico_antigo(self):
  i=invent();i[0]['coletado_em']='2026-12-09T12:20:00Z';self.assertMotivo('HISTORICO_FORA_DA_JANELA',i=i)
 def test_historico_no_futuro(self):
  i=invent();i[0]['coletado_em']='2026-12-12T12:20:00Z';self.assertMotivo('HISTORICO_FORA_DA_JANELA',i=i)
 def test_canal_incompleto(self):
  i=invent();i[0]['canais_confirmados']=['pixel'];self.assertMotivo('COBERTURA_INCOMPLETA',i=i)
 def test_base_duplicada(self):
  i=invent();i[1]['base']=i[0]['base']
  with self.assertRaises(Invalido):self.run_check(i=i)
 def test_midia_outro_canal(self):self.assertMotivo('MESMO_VIDEO',i=invent(row(canal='anime',mp4_sha256=D,estado='privado')))
 def test_titulo_normalizado(self):self.assertMotivo('MESMO_TITULO',i=invent(row(titulo='  A RAQUETE muda tudo! ')))
 def test_mesma_pauta_outro_formato(self):self.assertMotivo('MESMA_PAUTA',i=invent(row(obra='quebra-luz',tema='controle do QUÍQUE',formato='longo')))
 def test_novo_titulo_mesmo_jogo(self):self.assertMotivo('MESMO_JOGO',i=invent(row(obra='quebra-luz',estado='pendente')))
 def test_dino_alias(self):
  for n in ('Chrome Dino','T-Rex Runner','Dinossauro do Chrome'):self.assertMotivo('DINO_PAUSADO',candidate(obra=n))
 def test_dino_filme_nao_e_jogo(self):self.assertEqual(self.run_check(candidate(obra='dino',canal='anime',tipo='analise'))['estado'],'ENCAMINHAR_REVISAO_HUMANA')
 def test_minecraft_pauta_analise_diferente(self):
  self.assertEqual(self.run_check(candidate(tipo='analise',obra='Minecraft Bedrock Edition'),invent(row(obra='minecraft',tipo='analise')))['estado'],'ENCAMINHAR_REVISAO_HUMANA')
 def test_cancelado_nao_reserva(self):self.assertEqual(self.run_check(i=invent(row(obra='quebra-luz',estado='cancelado')))['estado'],'ENCAMINHAR_REVISAO_HUMANA')
 def test_mesmo_id_conflitante(self):
  with self.assertRaises(Invalido):self.run_check(i=invent(row(),row(obra='Outros')))
 def test_registro_identico_na_mesma_base(self):self.assertEqual(self.run_check(i=invent(row(),row()))['registros_checados'],1)
 def test_direitos_ausentes(self):
  c=candidate();del c['revisao']['direitos'];self.assertMotivo('FALTA_DIREITOS',c)
 def test_imagem_pendente(self):
  c=candidate();c['revisao']['imagem']['status']='aguarda';self.assertMotivo('PENDENTE_IMAGEM',c)
 def test_revisao_de_outro_mp4(self):
  c=candidate();c['revisao']['render']['mp4_sha256']='aa'*32;self.assertMotivo('REVISAO_DE_OUTRO_ARQUIVO',c)
 def test_duas_vozes(self):
  c=candidate();c['revisao']['narração'].update(vozes_principais=2,sobreposicao=True);self.assertMotivo('VOZ_AUSENTE_OU_MULTIPLA',c);self.assertMotivo('SOBREPOSICAO_NAO_DESCARTADA',c)
 def test_vozes_bool_nao_conta(self):
  c=candidate();c['revisao']['narração']['vozes_principais']=True;self.assertMotivo('VOZ_AUSENTE_OU_MULTIPLA',c)
 def test_vocabulario_internacional(self):self.assertEqual(norm('  서울, 메밀꽃! '),norm('서울 메밀꽃'))
 def test_campos_duplicados_invalidos(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'dup';b=b'{"base":"a","base":"b"}';p.write_bytes(b)
   with self.assertRaises(Invalido):trusted_json(p,hashlib.sha256(b).hexdigest())
 def test_symlink_invalido(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a';p.write_bytes(b'{}');q=Path(d)/'b';q.symlink_to(p)
   with self.assertRaises(Invalido):trusted_json(q,hashlib.sha256(b'{}').hexdigest())
 def test_cli_mp4_diferente(self):
  with tempfile.TemporaryDirectory() as d:
   m=Path(d)/'ensaio.mp4';m.write_bytes(b'fixture');p=Path(d)/'c.json';p.write_text(json.dumps(candidate()))
   r=subprocess.run([sys.executable,'-B','revisao.py','--mp4',str(m),'--candidato',str(p),hashlib.sha256(p.read_bytes()).hexdigest(),'--agora',NOW],capture_output=True,text=True)
   self.assertEqual(r.returncode,2);self.assertIn('MP4_DIVERGENTE',r.stdout)
 def test_cli_arquivo_confirmado_nao_supre_historico(self):
  with tempfile.TemporaryDirectory() as d:
   m=Path(d)/'ensaio.mp4';m.write_bytes(b'fixture');p=Path(d)/'c.json';p.write_text(json.dumps(candidate(mp4_sha256=hashlib.sha256(b'fixture').hexdigest())))
   r=subprocess.run([sys.executable,'-B','revisao.py','--mp4',str(m),'--candidato',str(p),hashlib.sha256(p.read_bytes()).hexdigest(),'--agora',NOW],capture_output=True,text=True)
   self.assertEqual(r.returncode,3);self.assertIn('BASES_FALTANDO',r.stdout)
if __name__=='__main__':unittest.main()
