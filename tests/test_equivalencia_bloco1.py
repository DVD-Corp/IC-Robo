"""Garante que o pacote ic_robo se comporta EXATAMENTE como o "Bloco 1".

O Bloco 1 (legado/Refaturado/Bloco 1/) é a versão de referência da qual o
pacote foi extraído. Estes testes rodam as duas versões nos mesmos cenários
aleatórios e comparam decisão por decisão. Se um teste falhar depois de uma
mudança proposital no algoritmo, atualize/remova este arquivo
conscientemente e registre a mudança no README.

São pulados automaticamente se a pasta do Bloco 1 não existir.
"""

import contextlib
import io
import random
import sys
import unittest

import contexto

PASTA_BLOCO1 = contexto.RAIZ / "legado" / "Refaturado" / "Bloco 1"

if PASTA_BLOCO1.exists():
    sys.path.insert(0, str(PASTA_BLOCO1))
    import robo_paraconsistente_bloco1 as ref
else:
    ref = None

from ic_robo.nucleo.ambiente import Ambiente
from ic_robo.nucleo.simulacao import Simulacao


def cenario_aleatorio(semente, densidade):
    rnd = random.Random(semente)
    origem = (rnd.randint(-10, 10), rnd.randint(-10, 10))
    destino = origem
    while destino == origem:
        destino = (rnd.randint(-10, 10), rnd.randint(-10, 10))
    obstaculos = {(rnd.randint(-10, 10), rnd.randint(-10, 10))
                  for _ in range(int(441 * densidade))} - {origem, destino}
    return origem, destino, obstaculos


def rodar_referencia(origem, destino, obstaculos, limite_repeticoes=50):
    """Reproduz o laço do main() do Bloco 1, sem input/print."""
    amb = ref.Ambiente(limite=10)
    for p in obstaculos:
        amb.adicionar_obstaculo(p)
    robo = ref.Robo(*origem)
    plan = ref.PlanejadorParaconsistente(amb, destino)
    analises = []
    plan.mostrar_analise = lambda a: analises.append(
        (a["movimento"], tuple(a["evidencias"]), a["maior"], a["resultante"]))
    amb.evidencias[origem] = 0.0
    eventos, repeticoes = [], 0
    while robo.posicao != destino:
        analises.clear()
        decisao = plan.escolher_proximo_movimento(robo)
        if decisao is None:
            eventos.append(("sem_caminho",))
            break
        if decisao["tipo"] == "preso":
            repeticoes += 1
            eventos.append(("preso", tuple(analises)))
            if repeticoes >= limite_repeticoes:
                break
            continue
        repeticoes = 0
        anterior = robo.posicao
        if not robo.mover(decisao["movimento"], amb):
            eventos.append(("bloqueado",))
            break
        robo.obstaculos_temporarios.add(anterior)
        if decisao["tipo"] == "retrocesso":
            robo.caminho.pop()
        else:
            robo.caminho.append(robo.posicao)
            robo.visitados.add(robo.posicao)
        eventos.append((decisao["tipo"], decisao["movimento"], robo.posicao, tuple(analises)))
    return eventos, robo.historico


def rodar_novo(origem, destino, obstaculos, limite_repeticoes=50):
    amb = Ambiente(limite=10)
    amb.substituir_obstaculos(obstaculos)
    sim = Simulacao(amb, origem, destino, limite_repeticoes=limite_repeticoes)
    eventos = []
    while not sim.terminou:
        r = sim.passo()
        analises = tuple((a["movimento"], tuple(a["evidencias"]), a["maior"], a["resultante"])
                         for a in r.analises)
        if r.tipo == "sem_caminho":
            eventos.append(("sem_caminho",))
        elif r.tipo in ("preso", "loop_infinito"):
            eventos.append(("preso", analises))
        elif r.tipo == "bloqueado":
            eventos.append(("bloqueado",))
        else:
            eventos.append((r.tipo, r.movimento, sim.robo.posicao, analises))
    return eventos, sim.robo.historico


@unittest.skipIf(ref is None, "Bloco 1 não encontrado nesta branch")
class TestEquivalenciaNucleo(unittest.TestCase):
    def test_cenarios_aleatorios(self):
        for semente in range(300):
            densidade = (0.05, 0.15, 0.3)[semente % 3]
            origem, destino, obstaculos = cenario_aleatorio(semente, densidade)
            with self.subTest(semente=semente):
                with contextlib.redirect_stdout(io.StringIO()):
                    esperado = rodar_referencia(origem, destino, obstaculos)
                self.assertEqual(rodar_novo(origem, destino, obstaculos), esperado)


def _tk_disponivel():
    try:
        import tkinter
        raiz = tkinter.Tk()
        raiz.destroy()
        return True
    except Exception:
        return False


@unittest.skipIf(ref is None or not _tk_disponivel(), "Bloco 1 ou Tkinter indisponível")
class TestEquivalenciaInterface(unittest.TestCase):
    """Roda as duas janelas (ocultas) e compara o registro e o estado final."""

    def _executar(self, classe, origem, destino, obstaculos, capturar):
        import tkinter as tk
        raiz = tk.Tk()
        raiz.withdraw()
        self.addCleanup(raiz.destroy)
        fila = []
        raiz.after = lambda _ms, funcao: fila.append(funcao) or "job"
        raiz.after_cancel = lambda _job: None
        app = classe(raiz)
        textos = capturar(app)
        app.ambiente.obstaculos.update(obstaculos)
        for entrada, valor in zip((app.e_xo, app.e_yo, app.e_xd, app.e_yd),
                                  (*origem, *destino)):
            entrada.insert(0, str(valor))
        with contextlib.redirect_stdout(io.StringIO()):
            app.executar()
            while fila:
                fila.pop(0)()
        return ("".join(textos), app.status["text"], list(app.trilha), app.robo_pos)

    @staticmethod
    def _capturar_referencia(app):
        textos = []
        original = app._log
        app._log = lambda t, tag=None: (textos.append(t), original(t, tag))
        return textos

    @staticmethod
    def _capturar_novo(app):
        textos = []
        original = app.registro.escrever_linhas
        app.registro.escrever_linhas = lambda linhas: (
            textos.extend(t for t, _ in linhas), original(linhas))
        return textos

    def test_interfaces_produzem_o_mesmo_registro(self):
        import interface_robo_bloco1 as gui_ref
        from ic_robo.interface.janela import InterfaceRobo

        # Rótulo corrigido de propósito: os contadores nunca eram zerados por ciclo.
        def normalizar(texto):
            return texto.replace("desvios/retrocessos do último ciclo",
                                 "desvios/retrocessos (todos os ciclos)")

        taca = (gui_ref.EXEMPLO_TACA["origem"], gui_ref.EXEMPLO_TACA["destino"],
                set(gui_ref.EXEMPLO_TACA["obstaculos"]))
        casos = [taca] + [cenario_aleatorio(s, 0.15) for s in range(25)]
        for i, (origem, destino, obstaculos) in enumerate(casos):
            with self.subTest(caso=i):
                esperado = self._executar(gui_ref.InterfaceRobo, origem, destino, obstaculos,
                                          self._capturar_referencia)
                obtido = self._executar(InterfaceRobo, origem, destino, obstaculos,
                                        self._capturar_novo)
                self.assertEqual(obtido[1:], esperado[1:])
                self.assertEqual(obtido[0], normalizar(esperado[0]))


if __name__ == "__main__":
    unittest.main()
