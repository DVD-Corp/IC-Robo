"""Ambiente: o plano cartesiano em células, com limites e obstáculos."""

from .configuracao import LIMITE_PLANO

# Graus de evidência para a proposição "Existe obstáculo na célula".
EVIDENCIA_LIVRE = 0.0
EVIDENCIA_OBSTACULO = 1.0


class Ambiente:
    """Plano de -limite a +limite em X e Y.

    Atributos:
        limite      -> metade do tamanho do plano (padrão: 10, ou seja 21x21).
        obstaculos  -> conjunto de posições (x, y) com obstáculo FÍSICO.
        evidencias  -> mapa conhecido pelo robô: posição -> última evidência
                       lida. Serve para o mapa do console diferenciar célula
                       "lida" de "desconhecida".
    """

    def __init__(self, limite=LIMITE_PLANO):
        self.limite = limite
        self.obstaculos = set()
        self.evidencias = {}

    def posicao_valida(self, posicao):
        """True se a posição está dentro do plano."""
        x, y = posicao
        return -self.limite <= x <= self.limite and -self.limite <= y <= self.limite

    def adicionar_obstaculo(self, posicao):
        """Adiciona um obstáculo. Retorna False se a posição estiver fora do plano."""
        if self.posicao_valida(posicao):
            self.obstaculos.add(posicao)
            return True
        return False

    def remover_obstaculo(self, posicao):
        """Remove um obstáculo (não faz nada se ele não existir)."""
        self.obstaculos.discard(posicao)

    def alternar_obstaculo(self, posicao):
        """Coloca um obstáculo se a célula estiver livre, ou remove se houver."""
        if posicao in self.obstaculos:
            self.remover_obstaculo(posicao)
        else:
            self.adicionar_obstaculo(posicao)

    def substituir_obstaculos(self, posicoes):
        """Troca todos os obstáculos atuais pelas posições informadas."""
        self.obstaculos.clear()
        for posicao in posicoes:
            self.adicionar_obstaculo(posicao)

    def tem_obstaculo(self, posicao):
        """True se existe obstáculo FÍSICO na posição."""
        return posicao in self.obstaculos

    def ler_celula(self, posicao):
        """Simula o sensoriamento de uma célula.

        Proposição: "Existe obstáculo na célula".
            0.0 = livre | 1.0 = obstáculo ou fora do plano (borda = parede)

        Também registra a leitura em `self.evidencias` (mapa conhecido).
        """
        if not self.posicao_valida(posicao) or self.tem_obstaculo(posicao):
            evidencia = EVIDENCIA_OBSTACULO
        else:
            evidencia = EVIDENCIA_LIVRE

        self.evidencias[posicao] = evidencia
        return evidencia

    def reiniciar_mapa_conhecido(self, origem):
        """Esquece as leituras anteriores; o robô só conhece a própria origem."""
        self.evidencias.clear()
        self.evidencias[origem] = EVIDENCIA_LIVRE
