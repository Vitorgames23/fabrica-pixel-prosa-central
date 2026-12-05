import unittest
from protocolo_coord import classificar

D='2026-12-05'
def gh(s, v=None):
    return {'canal':'anime','data':D,'status':s,'video':v,'nota':'não executar'}
def box(ec,busy=False,d=D):
    return {'canal':'anime','data':d,'ec':ec,'box_produzindo':busy}
def run(g=None,b=None,a=False):
    return classificar('anime',D,a,g,b)

class Ponte(unittest.TestCase):
    def test_privado_com_id_fica_retido_sem_publicar(self):
        for status in ('enviado_privado','reprovado_privado'):
            self.assertEqual(run(gh(status,'aBCdefGhi12')),'original_ja_processou')
            self.assertEqual(run(gh(status)),'original_inconclusivo')
    def test_delegado_e_produzindo_nao_sao_entregues(self):
        for status in ('delegado_box','produzindo'):
            self.assertEqual(run(gh(status)),'original_reservado')
    def test_bloqueado_nao_e_sucesso(self):
        self.assertEqual(run(gh('bloqueado'),box(0)),'original_inconclusivo')
    def test_box_tem_producao_e_mesmo_dia(self):
        self.assertEqual(run(b=box(4)),'original_ja_processou')
        self.assertEqual(run(b=box(3)),'original_ja_processou')
        self.assertEqual(run(b=box(1,True)),'original_reservado')
    def test_box_antigo_nao_conta_e_futuro_e_invalido(self):
        self.assertEqual(run(b=box(4,d='2026-12-04')),'sem_registro_publico')
        self.assertEqual(run(b=box(4,d='2026-12-06')),'original_inconclusivo')
    def test_sem_registro_nao_significa_producao(self):
        self.assertEqual(run(),'sem_registro_publico')
        self.assertEqual(run(a=True),'original_reservado')
    def test_metadado_malformado(self):
        self.assertEqual(run(b=box(True)),'original_inconclusivo')
        with self.assertRaises(ValueError):run({**gh('publicado'),'canal':'manga'})
    def test_id_real_para_publicado(self):
        self.assertEqual(run(gh('publicado','aBCdefGhi12')),'original_ja_processou')
        self.assertEqual(run(gh('publicado','fora de formato')),'original_inconclusivo')
