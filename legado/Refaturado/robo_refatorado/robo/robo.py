"""Estado e deslocamento físico do robô."""

from .movimentos import MOVIMENTOS


class Robo:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.historico = [(x, y)]
        self.caminho = [(x, y)]
        self.visitados = {(x, y)}
        self.obstaculos_temporarios = set()

    @property
    def posicao(self):
        return self.x, self.y

    def mover(self, movimento, ambiente):
        dx, dy = MOVIMENTOS[movimento]
        nova_posicao = (self.x + dx, self.y + dy)
        if ambiente.tem_obstaculo(nova_posicao):
            return False
        self.x, self.y = nova_posicao
        self.historico.append(nova_posicao)
        return True

    def parar(self):
        print("Robô parado.")
