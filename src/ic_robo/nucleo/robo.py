"""Robo: posição atual e memórias do percurso."""

from .movimentos import deslocar


class Robo:
    """Estado do robô durante uma simulação.

    Atributos:
        x, y                    -> posição atual.
        historico               -> TODAS as posições por onde passou, em ordem
                                   (inclui idas e voltas). É o "rastro".
        caminho                 -> caminho ATIVO da origem até a posição atual.
                                   Funciona como uma pilha: avanço empilha,
                                   retrocesso desempilha.
        visitados               -> conjunto de posições já visitadas no caminho.
        obstaculos_temporarios  -> células que o robô deixou para trás. São
                                   tratadas como bloqueadas (evidência 1.0)
                                   até ele chegar ao destino, para não andar
                                   em círculos.
    """

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.historico = [(x, y)]
        self.caminho = [(x, y)]
        self.visitados = {(x, y)}
        self.obstaculos_temporarios = set()

    @property
    def posicao(self):
        """Posição atual como tupla (x, y)."""
        return self.x, self.y

    def mover(self, movimento, ambiente):
        """Anda uma célula na direção `movimento` (1..8).

        Retorna False (sem se mover) se a nova posição estiver fora do plano
        ou tiver obstáculo físico. Os obstáculos temporários NÃO impedem o
        movimento aqui: quem decide evitá-los é o planejador.
        """
        nova_posicao = deslocar(self.posicao, movimento)

        if not ambiente.posicao_valida(nova_posicao) or ambiente.tem_obstaculo(nova_posicao):
            return False

        self.x, self.y = nova_posicao
        self.historico.append(nova_posicao)
        return True
