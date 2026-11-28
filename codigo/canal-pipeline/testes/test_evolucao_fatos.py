"""Testes offline: afirmação 'X evoluiu para Y' só passa se estiver nos fatos."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def carregar_checador():
    path = ROOT / "bin/fabrica-checar-fatos"
    return SourceFileLoader("fabrica_checar_fatos", str(path)).load_module()


FATOS_29 = """
Winds e Waves são dois jogos da série principal Pokémon, previstos para o Nintendo Switch 2, com lançamento mundial em 2027.
O trailer oficial mostra um mundo aberto de vento, ilhas e oceano, com ecossistemas regionais.
Os três Pokémon iniciais são Browt (Pintinho-Feijão), Pombon (Filhote) e Gecqua (Lagartixa-d'Água).
Browt, Pombon e Gecqua são três Pokémon iniciais distintos; nenhum é evolução do outro (fonte: site oficial).
O trailer mostra formas de Pikachu chamadas Mr. Windychu e Ms. Wavychu.
A Pokémon Company diz para aguardar anúncios futuros.
"""


class TestEvolucao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = carregar_checador()

    def _ev(self, flags):
        return [t for fl in flags for t in fl.get("termos", []) if t.get("tipo") == "evolucao"]

    def test_hook_iniciais_nao_sao_evolucao(self):
        frases = ["Ae. Olha só, Browt e Pombon evoluíram para Gecqua!"]
        flags = self.m.achar_flags(frases, self.m.norm(FATOS_29))
        ev = self._ev(flags)
        self.assertTrue(ev, f"deveria flagar evolução inventada, flags={flags}")
        self.assertTrue(any(fl.get("hard") for fl in flags))

    def test_iniciais_nova_forma_sem_fonte(self):
        frases = ["Os três iniciais da região evoluíram para uma nova forma."]
        flags = self.m.achar_flags(frases, self.m.norm(FATOS_29))
        self.assertTrue(self._ev(flags), f"deveria flagar, flags={flags}")

    def test_evolucao_com_fonte_oficial(self):
        fatos = "o trailer oficial confirma que charmander evoluiu para charmeleon."
        frases = ["Charmander evoluiu para Charmeleon."]
        flags = self.m.achar_flags(frases, self.m.norm(fatos))
        self.assertFalse(self._ev(flags), f"relação apoiada não deveria flagar: {flags}")

    def test_desenvolveram_nao_e_evoluiu_para(self):
        frases = ["Os Pokémon da região desenvolveram ecossistemas distintos."]
        flags = self.m.achar_flags(frases, self.m.norm(FATOS_29))
        self.assertFalse(self._ev(flags), f"não deveria flagar 'desenvolveram': {flags}")

    def test_limites_qc_inalterados(self):
        self.assertEqual(self.m.MAX_HARD, 5)
        self.assertEqual(self.m.MAX_TOTAL, 8)


    def test_empresa_inventada_anunciou(self):
        frases = ["A Supercell anunciou a chegada de mais jogos Pokémon para 2027."]
        flags = self.m.achar_flags(frases, self.m.norm(FATOS_29))
        tipos = [t.get("tipo") for fl in flags for t in fl.get("termos", [])]
        self.assertIn("nome", tipos, f"deveria flagar Supercell, flags={flags}")
        self.assertTrue(any(fl.get("hard") for fl in flags))

    def test_pokemon_company_nos_fatos_nao_flagra(self):
        frases = ["A Pokémon Company diz para aguardar anúncios futuros sobre eles."]
        flags = self.m.achar_flags(frases, self.m.norm(FATOS_29))
        nomes = [t.get("termo") for fl in flags for t in fl.get("termos", []) if t.get("tipo") == "nome"]
        self.assertFalse(any("Pokémon Company" in (n or "") or "Company" in (n or "") for n in nomes), flags)

    def test_switch_sem_2_quando_fatos_tem_switch_2(self):
        frases = ["Ambos são lançamentos mundiais em 2027 para a plataforma Nintendo Switch."]
        flags = self.m.achar_flags(frases, self.m.norm(FATOS_29))
        eds = [t for fl in flags for t in fl.get("termos", []) if t.get("tipo") == "edicao"]
        self.assertTrue(eds, f"deveria flagar Nintendo Switch sem 2, flags={flags}")

    def test_switch_2_oficial_nao_flagra(self):
        frases = ["Os jogos saem só para Nintendo Switch 2, com lançamento mundial em 2027."]
        flags = self.m.achar_flags(frases, self.m.norm(FATOS_29))
        eds = [t for fl in flags for t in fl.get("termos", []) if t.get("tipo") == "edicao"]
        self.assertFalse(eds, f"Switch 2 oficial não deveria flagar: {flags}")


    def test_aviso_ninguem_confirmou_nao_flagra(self):
        frases = ["Repito: ninguém confirmou nada disso."]
        flags = self.m.achar_flags(frases, self.m.norm(FATOS_29))
        nomes = [t.get("termo") for fl in flags for t in fl.get("termos", []) if t.get("tipo") == "nome"]
        self.assertFalse(any("ninguém" in (n or "").lower() for n in nomes), flags)


if __name__ == "__main__":
    unittest.main()
