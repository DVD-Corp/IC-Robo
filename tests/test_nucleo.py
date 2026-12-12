"""Testes unitários do núcleo.  Rodar:  python -m unittest discover -s tests"""

import json
import os
import tempfile
import unittest

import contexto  # noqa: F401  (ajusta o sys.path)

from ic_robo.nucleo import cenarios
from ic_robo.nucleo.ambiente import Ambiente
from ic_robo.nucleo.logica_paraconsistente import CNAPa, CNAPmax
from ic_robo.nucleo.movimentos import (comando_entre, comando_ideal,
                                       normalizar_movimento, ordem_direita,
                                       reconstruir_rota)
from ic_robo.nucleo.reconstrucao import CONCLUIDO, NOVO_CICLO, ReconstrucaoPorCiclos
from ic_robo.nucleo.simulacao import LOOP_INFINITO, Simulacao


class TestMovimentos(unittest.TestCase):
    def test_normalizar_movimento_e_circular(self):
        self.assertEqual(normalizar_movimento(9), 1)
        self.assertEqual(normalizar_movimento(0), 8)
        self.assertEqual(normalizar_movimento(-1), 7)

    def test_comando_ideal_nas_8_direcoes(self):
        esperado = {(0, 5): 1, (5, 5): 2, (5, 0): 3, (5, -5): 4,
                    (0, -5): 5, (-5, -5): 6, (-5, 0): 7, (-5, 5): 8}
        for destino, comando in esperado.items():
            self.assertEqual(comando_ideal((0, 0), destino), comando)
        self.assertEqual(comando_ideal((2, 2), (2, 2)), 0)

    def test_comando_entre_vizinhas(self):
        self.assertEqual(comando_entre((0, 0), (1, 1)), 2)
        self.assertIsNone(comando_entre((0, 0), (2, 0)))

    def test_ordem_direita(self):
        # Ideal = 1: a direita (2) vem antes da esquerda (8); a oposta (5) por último.
        self.assertLess(ordem_direita(2, 1), ordem_direita(8, 1))
        self.assertEqual(ordem_direita(5, 1), 7)

    def test_reconstruir_rota(self):
        self.assertEqual(reconstruir_rota((0, 0), [3, 3, 1]), [(0, 0), (1, 0), (2, 0), (2, 1)])


class TestCNAPs(unittest.TestCase):
    def test_cnapa_valores_conhecidos(self):
        c = CNAPa()  # FTC = 0, FTCT = 1
        self.assertEqual(c.analisar(0, 1)["mu_e"], 0.0)
        self.assertEqual(c.analisar(1, 0)["mu_e"], 1.0)
        # μctr = 0 ou 1 não satisfaz vcic > μctr > vcpa -> indefinido (0,5).
        self.assertEqual(c.analisar(0, 0)["mu_e"], 0.5)
        self.assertEqual(c.analisar(1, 1)["mu_e"], 0.5)

    def test_cnapa_rede(self):
        c = CNAPa()
        self.assertEqual(c.analisar_rede([]), 1.0)
        self.assertEqual(c.analisar_rede([0]), 0)
        self.assertEqual(c.analisar_rede([0, 0, 0]), 0.75)  # ver Sugestoes_Melhoria.md

    def test_cnapa_rejeita_fora_do_intervalo(self):
        with self.assertRaises(ValueError):
            CNAPa().analisar(1.2, 0)
        with self.assertRaises(ValueError):
            CNAPa(ftc=-0.1)

    def test_cnapa_controle_acompanha_alteracao_de_fator(self):
        c = CNAPa()
        c.ftc = 0.5
        self.assertEqual(c.vcve, 0.75)

    def test_cnapmax_e_o_maior(self):
        m = CNAPmax()
        for a, b in [(0, 1), (1, 0), (0.3, 0.7), (0.5, 0.5)]:
            self.assertEqual(m.analisar(a, b), max(a, b))
        self.assertEqual(m.analisar_rede([0, 0.2, 1, 0]), 1)
        self.assertEqual(m.analisar_rede([]), 0.0)


class TestAmbiente(unittest.TestCase):
    def test_borda_e_obstaculo_sao_bloqueio(self):
        amb = Ambiente(limite=2)
        amb.adicionar_obstaculo((1, 1))
        self.assertEqual(amb.ler_celula((3, 0)), 1.0)
        self.assertEqual(amb.ler_celula((1, 1)), 1.0)
        self.assertEqual(amb.ler_celula((0, 0)), 0.0)
        self.assertFalse(amb.adicionar_obstaculo((5, 5)))


class TestSimulacao(unittest.TestCase):
    def test_caminho_livre_em_linha_reta(self):
        sim = Simulacao(Ambiente(), (0, 0), (4, 0))
        sim.executar()
        self.assertTrue(sim.chegou)
        self.assertEqual(sim.sequencia, [3, 3, 3, 3])

    def test_desvia_de_parede(self):
        amb = Ambiente()
        for x in range(-1, 2):
            amb.adicionar_obstaculo((x, 4))
        sim = Simulacao(amb, (0, 0), (0, 8))
        sim.executar()
        self.assertTrue(sim.chegou)
        self.assertFalse(set(sim.robo.historico) & amb.obstaculos)

    def test_destino_cercado_termina_em_loop_infinito(self):
        amb = Ambiente()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (dx, dy) != (0, 0):
                    amb.adicionar_obstaculo((5 + dx, 5 + dy))
        sim = Simulacao(amb, (0, 0), (5, 5), limite_repeticoes=5)
        resultados = sim.executar()
        self.assertFalse(sim.chegou)
        self.assertEqual(resultados[-1].tipo, LOOP_INFINITO)

    def test_exemplo_taca_reconstroi_rota_valida(self):
        ex = cenarios.EXEMPLO_TACA
        amb = Ambiente()
        amb.substituir_obstaculos(ex["obstaculos"])
        rec = ReconstrucaoPorCiclos(amb, ex["origem"], ex["destino"])
        status = NOVO_CICLO
        while status == NOVO_CICLO:
            rec.simulacao.executar()
            self.assertTrue(rec.simulacao.chegou)
            status = rec.concluir_ciclo().status
        self.assertEqual(status, CONCLUIDO)
        self.assertEqual(rec.rota_final[0], ex["origem"])
        self.assertEqual(rec.rota_final[-1], ex["destino"])
        self.assertFalse(set(rec.rota_final) & amb.obstaculos)


class TestCenarios(unittest.TestCase):
    def _arquivo(self, conteudo):
        fd, caminho = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(conteudo)
        self.addCleanup(os.remove, caminho)
        return caminho

    def test_ida_e_volta(self):
        fd, caminho = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        self.addCleanup(os.remove, caminho)
        cenarios.salvar_obstaculos(caminho, {(1, 2), (-3, 4)}, 10)
        self.assertEqual(cenarios.carregar_obstaculos(caminho, 10), {(1, 2), (-3, 4)})

    def test_rejeita_invalidos(self):
        for dados in ({"obstaculos": [[1, True]]}, {"obstaculos": [[1, 2], [1, 2]]},
                      {"obstaculos": [[99, 0]]}, {"x": []}, [1, 2]):
            with self.assertRaises(cenarios.ErroCenario):
                cenarios.carregar_obstaculos(self._arquivo(json.dumps(dados)), 10)
        with self.assertRaises(cenarios.ErroCenario):
            cenarios.carregar_obstaculos(self._arquivo("{quebrado"), 10)

    def test_arquivo_exemplo_do_repositorio(self):
        caminho = contexto.SRC / "obstaculos.json"
        if not caminho.exists():
            self.skipTest("src/obstaculos.json não existe nesta branch")
        self.assertEqual(cenarios.carregar_obstaculos(caminho, 10), {(-1, 4), (0, 4), (1, 4)})


if __name__ == "__main__":
    unittest.main()
