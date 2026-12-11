"""Mapa cartesiano, obstáculos físicos e evidências observadas."""


class Ambiente:
    def __init__(self, limite=None):
        self.limite = None
        self.obstaculos = set()
        self.evidencias = {}

    def posicao_valida(self, posicao):
        return len(posicao) == 2 and all(isinstance(valor, int) for valor in posicao)

    def adicionar_obstaculo(self, posicao):
        if self.posicao_valida(posicao):
            self.obstaculos.add(posicao)
            return True
        return False

    def tem_obstaculo(self, posicao):
        return posicao in self.obstaculos

    def ler_celula(self, posicao):
        evidencia = float(self.tem_obstaculo(posicao))
        self.evidencias[posicao] = evidencia
        return evidencia
