import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from regra_repeticao import FONTES, avaliar, conferir_roteiro


class RegraComum(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.now=datetime.now(timezone.utc)
        self.proposta=dict(canal="pixel",segmento_id="obra:cap1",roteiro_sha="1"*64,
                           origem_sha="2"*64,mp4_sha="3"*64)

    def fonte(self,f,rows,stamp=None):
        payload=dict(schema=1,fonte=f,completo=True,canais=["pixel","anime","manga"],
                     gerado_em=(stamp or self.now).isoformat(),videos=rows)
        arq=Path(self.tmp.name)/f
        b=json.dumps(payload).encode()
        arq.write_bytes(b)
        return arq,hashlib.sha256(b).hexdigest()

    def test_trocar_titulo_e_canal_nao_libera(self):
        outro=dict(self.proposta,canal="anime",titulo="Outra manchete",roteiro_sha="a"*64,
                   origem_sha="b"*64,mp4_sha="c"*64)
        fs={"grok":self.fonte("grok",[outro])}
        r=avaliar(self.proposta,fs,self.now)
        self.assertEqual(r["estado"],"RETIDO_REPETIDO")
        self.assertFalse(r["publicar_permitido"])

    def test_fontes_ausentes_vencidas_ou_alteradas(self):
        foo,pin=self.fonte("grok",[])
        foo.write_text("{}")
        fs={"grok":(foo,pin),"historico_privado":self.fonte("historico_privado",[],self.now-timedelta(hours=25))}
        self.assertEqual(avaliar(self.proposta,fs,self.now)["fontes_pendentes"],list(FONTES))

    def test_historicos_validos_nao_liberam_publicacao(self):
        fs={f:self.fonte(f,[]) for f in FONTES}
        r=avaliar(self.proposta,fs,self.now)
        self.assertEqual(r["estado"],"SEM_REPETICAO_NOS_REGISTROS_CONFERIDOS")
        self.assertFalse(r["libera_producao"])
        self.assertFalse(r["publicar_permitido"])

    def test_pre_render_compara_texto_usado_de_verdade(self):
        txt="Texto de teste"
        outro=dict(self.proposta,canal="manga",segmento_id="obra:cap2",
                   roteiro_sha=hashlib.sha256(txt.encode()).hexdigest())
        p,h=self.fonte("grok",[outro])
        with self.assertRaisesRegex(ValueError,"RETIDO_REPETIDO"):
            conferir_roteiro({"short_segmento_id":"obra:cap3","short_origem_sha":"5"*64},txt,[("grok",p,h)],short=True)


if __name__=="__main__":
    unittest.main()
