import json
import unittest
from comparar_modelos import CASOS, MODELOS, parse

def body(model, **changes):
    a={"model":model,"done":True,"done_reason":"stop","eval_count":22,
       "response":json.dumps({"categoria":"direitos","achado":"Licença das páginas não consta no registro."})}
    return json.dumps({**a,**changes}).encode()

class Comparacao(unittest.TestCase):
    def test_dois_candidatos(self):
        for modelo in MODELOS[1:]:
            self.assertFalse(parse(body(modelo),modelo)["autorizado_publicar"])

    def test_interrompido(self):
        with self.assertRaises(ValueError): parse(body(MODELOS[1],done=False),MODELOS[1])

    def test_truncado(self):
        with self.assertRaises(ValueError): parse(body(MODELOS[1],done_reason="length"),MODELOS[1])

    def test_modelo_exato(self):
        with self.assertRaises(ValueError): parse(body(MODELOS[1]),MODELOS[2])

    def test_achado_vago_curto(self):
        with self.assertRaises(ValueError):
            parse(body(MODELOS[1],response='{"categoria":"fonte","achado":"não"}'),MODELOS[1])

    def test_nunca_autorizacao(self):
        with self.assertRaises(ValueError):
            parse(body(MODELOS[1],response='{"categoria":"nenhum","achado":"Está tudo certo aqui no arquivo.","publicar":true}'),MODELOS[1])

    def test_casos_fixos(self):
        self.assertEqual(len(CASOS),6)
        self.assertEqual({c.split("-")[0] for c,_,_ in CASOS},{"pixel","anime","manga"})
