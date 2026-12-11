import json
import unittest
from unittest.mock import patch
from revisao_ollama import revisar, MODEL


class RevisaoOllama(unittest.TestCase):
    def simular(self, **extras):
        obj = dict(model=MODEL, done=True, eval_count=14,
                   response='{"achado":"Dados insuficientes para confirmar a fonte","decisao":"revisar"}')
        obj.update(extras)
        m = patch("revisao_ollama.http.client.HTTPConnection")
        conn = m.start()
        self.addCleanup(m.stop)
        r = conn.return_value.getresponse.return_value
        r.status = 200
        r.read.return_value = json.dumps(obj).encode()
        return conn

    def test_parecer_nao_publica(self):
        conn = self.simular()
        r = revisar(21434, "Texto de ensaio")
        self.assertFalse(r["autorizado_publicar"])
        self.assertEqual(r["decisao"], "revisar")
        conn.assert_called_once_with("127.0.0.1", 21434, timeout=30)

    def test_resposta_interrompida(self):
        self.simular(done=False)
        with self.assertRaises(ValueError):
            revisar(21434, "Texto de ensaio")

    def test_modelo_diferente(self):
        self.simular(model="outro")
        with self.assertRaises(ValueError):
            revisar(21434, "Texto de ensaio")

    def test_inferencia_sem_tokens(self):
        self.simular(eval_count=0)
        with self.assertRaises(ValueError):
            revisar(21434, "Texto de ensaio")

    def test_nao_aceita_aprovacao(self):
        self.simular(response='{"achado":"ok","decisao":"publicar"}')
        with self.assertRaises(ValueError):
            revisar(21434, "Texto de ensaio")

    def test_resposta_sem_achado(self):
        self.simular(response='{"achado":" ","decisao":"revisar"}')
        with self.assertRaises(ValueError):
            revisar(21434, "Texto de ensaio")

    def test_rejeita_texto_longo(self):
        with self.assertRaises(ValueError):
            revisar(21434, "a"*2001)

    def test_rejeita_porta_invalida(self):
        with self.assertRaises(ValueError):
            revisar(20, "Texto de ensaio")
