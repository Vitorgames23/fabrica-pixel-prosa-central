import json
import subprocess
import sys
import unittest
from ponte_sombra_r9 import ORIGENS, resumir

def caso(origem="central", **extras):
    return dict({"modo":"sombra","origem":origem,"base":"BLOQUEAR","sugestao":"ACEITAR",
         "regra":"nova revisao","divergencia":True,"altera_decisao":False,"autoriza_acao":False}, **extras)

class PonteR9(unittest.TestCase):
    def test_tres_origens_e_invariantes(self):
        for origem in ORIGENS:
            r=resumir(origem,[caso(origem),caso(origem,sugestao=None,regra=None,divergencia=False),
                caso(origem,sugestao="BLOQUEAR",regra="escopo de direitos",divergencia=False)])
            self.assertEqual([r[k] for k in ("alertas","sugestoes_aceite","abstencoes","divergencias")],[1,1,1,1])
            self.assertFalse(r["acao_autorizada"])
            self.assertFalse(r["producao_alterada"])
            self.assertNotIn("regra",r)
    def test_nao_confia_em_autorizacao(self):
        for k in ("autoriza_acao","altera_decisao"):
            for v in (True,0,None):
                with self.assertRaises(ValueError): resumir("central",[caso(**{k:v})])
    def test_recusa_texto_e_campos_privados(self):
        with self.assertRaises(ValueError): resumir("central",[caso(texto="roteiro")])
    def test_recusa_origem_estranha(self):
        with self.assertRaises(ValueError): resumir("outro",[caso("outro")])
        with self.assertRaises(ValueError): resumir("central",[caso("cloud")])
    def test_recusa_parecer_inconsistente(self):
        for x in (caso(regra="desconhecida"),caso(sugestao="PUBLICAR"),
                  caso(sugestao=None),caso(divergencia=False),caso(regra=[])):
            with self.assertRaises(ValueError): resumir("central",[x])
    def test_lote_estrito(self):
        for x in ([],{},[caso()]*501):
            with self.assertRaises(ValueError): resumir("central",x)
    def test_cli_sem_gravar(self):
        for origem in ORIGENS:
            p=subprocess.run([sys.executable,"-B","ponte_sombra_r9.py",origem],
                             input=json.dumps([caso(origem)]),text=True,capture_output=True,check=True)
            self.assertEqual(json.loads(p.stdout)["sugestoes_aceite"],1)
    def test_cli_rejeita_chave_repetida(self):
        data=json.dumps([caso()]).replace('"autoriza_acao": false','"autoriza_acao": true, "autoriza_acao": false')
        p=subprocess.run([sys.executable,"-B","ponte_sombra_r9.py","central"],input=data,
                         text=True,capture_output=True)
        self.assertEqual((p.returncode,p.stdout),(2,""))

if __name__=="__main__":
    unittest.main()
