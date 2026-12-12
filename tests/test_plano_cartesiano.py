"""Testes do desenho em camadas do PlanoCartesiano (versão desktop).

O plano guarda em cache a grade, os eixos e os pontos das células. Estes
testes garantem que:
  1. desenhar aos poucos (com cache) dá o MESMO resultado que desenhar do
     zero, mesmo quando obstáculos mudam ou a janela é redimensionada;
  2. a ordem de sobreposição das camadas é sempre a correta.
"""

import unittest

import contexto  # noqa: F401

try:
    import tkinter as tk
    _raiz_teste = tk.Tk()
    _raiz_teste.destroy()
    TK_OK = True
except Exception:
    TK_OK = False

OPCOES = ("fill", "outline", "width", "dash", "arrow", "text")

# Ordem esperada, de baixo para cima.
POSICAO_CAMADA = {"grade": 0, "pontos": 1, "dinamico": 2, "eixos": 3, "topo": 4}


@unittest.skipUnless(TK_OK, "Tkinter indisponível")
class TestPlanoCartesiano(unittest.TestCase):
    def setUp(self):
        from ic_robo.sessao import SessaoSimulacao
        self.raiz = tk.Tk()
        self.raiz.withdraw()
        self.addCleanup(self.raiz.destroy)
        self.tamanho = [900, 800]
        self.sessao = SessaoSimulacao()
        ex = self.sessao.carregar_exemplo()
        self.sessao.iniciar(*map(str, (*ex["origem"], *ex["destino"])))

    def _novo_plano(self):
        from ic_robo.interface.plano_cartesiano import PlanoCartesiano
        plano = PlanoCartesiano(self.raiz, self.sessao.limite)
        # Simula uma janela visível com o tamanho desejado.
        plano.canvas.winfo_width = lambda: self.tamanho[0]
        plano.canvas.winfo_height = lambda: self.tamanho[1]
        return plano

    def _desenhar(self, plano):
        s = self.sessao
        plano.desenhar(s.ambiente, s.trilha, s.analises_passo, s.destino, s.robo_pos, 0.9)

    @staticmethod
    def _itens(canvas):
        return [(canvas.type(i), tuple(round(v, 6) for v in canvas.coords(i)),
                 tuple(canvas.itemcget(i, o) if o in canvas.itemconfigure(i) else None
                       for o in OPCOES))
                for i in canvas.find_all()]

    def test_cache_igual_a_desenhar_do_zero(self):
        incremental = self._novo_plano()
        for n in range(45):
            if n == 10:
                self.sessao.ambiente.obstaculos.add((8, 8))
            if n == 20:
                self.tamanho[:] = [640, 600]
            if n == 30:
                self.tamanho[:] = [10, 10]   # janela minúscula: limpa tudo
            if n == 31:
                self.tamanho[:] = [900, 800]
            self._desenhar(incremental)
            do_zero = self._novo_plano()
            self._desenhar(do_zero)
            with self.subTest(passo=n):
                self.assertEqual(self._itens(incremental.canvas), self._itens(do_zero.canvas))
            self.sessao.passo()

    def test_ordem_das_camadas(self):
        plano = self._novo_plano()
        for _ in range(30):
            self.sessao.passo()
            self._desenhar(plano)
        c = plano.canvas
        posicoes = []
        for item in c.find_all():
            tags = c.gettags(item)
            camada = max((POSICAO_CAMADA[t] for t in tags if t in POSICAO_CAMADA))
            posicoes.append(camada)
        self.assertEqual(posicoes, sorted(posicoes), "camadas fora de ordem")
        self.assertEqual(posicoes[-1], POSICAO_CAMADA["topo"])  # robô no topo


if __name__ == "__main__":
    unittest.main()
