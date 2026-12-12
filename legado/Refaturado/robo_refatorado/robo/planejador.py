"""Seleção de movimento baseada nas evidências e critérios da referência."""

from .configuracao import LE, NC
from .movimentos import MOVIMENTOS, distancia, normalizar_movimento, ordem_direita
from .rede_paraconsistente import CNAPa, CNAPmax


class PlanejadorParaconsistente:
    def __init__(self, ambiente, destino, nc=NC, le=LE):
        self.ambiente, self.destino = ambiente, destino
        self.nc, self.le = nc, le
        self.cnapa, self.cnapmax = CNAPa(), CNAPmax()
        self.retorno_origem_usado = False
        self.retorno_origem_em_andamento = False
        self.ramo_falho = None
        self.bloqueios_ciclo = set()
        self.analises = []

    def movimento_ideal(self, posicao):
        dx = (self.destino[0] > posicao[0]) - (self.destino[0] < posicao[0])
        dy = (self.destino[1] > posicao[1]) - (self.destino[1] < posicao[1])
        return next((numero for numero, delta in MOVIMENTOS.items() if delta == (dx, dy)), 0)

    def rede_cnapa(self, evidencias):
        resultado = evidencias[0] if evidencias else 1.0
        for evidencia in evidencias[1:]:
            resultado = self.cnapa.analisar(resultado, evidencia)["mu_e"]
        return resultado

    def analisar_direcao(self, robo, movimento, considerar_rastro=True):
        dx, dy = MOVIMENTOS[movimento]
        coordenadas, evidencias = [], []
        for passo in range(1, self.nc + 1):
            posicao = (robo.x + dx * passo, robo.y + dy * passo)
            coordenadas.append(posicao)
            evidencia = self.ambiente.ler_celula(posicao)
            if posicao != self.destino and ((considerar_rastro and posicao in robo.obstaculos_temporarios) or posicao in self.bloqueios_ciclo):
                evidencia = 1.0
            evidencias.append(evidencia)
            if posicao == self.destino:
                break
        maior = self.cnapmax.analisar_rede(evidencias)
        analise = {"movimento": movimento, "coordenadas": coordenadas,
                "evidencias": evidencias, "maior": maior,
                "resultante": self.rede_cnapa(evidencias), "livre": maior < self.le,
                "proxima": coordenadas[0]}
        return analise

    def mostrar_analise(self, analise):
        self.analises.append(analise)

    def escolher_proximo_movimento(self, robo):
        self.analises.clear()
        if self.retorno_origem_em_andamento:
            origem = robo.historico[0]
            if robo.posicao == origem:
                robo.obstaculos_temporarios.clear()
                robo.obstaculos_temporarios.add(origem)
                if self.ramo_falho is not None:
                    robo.obstaculos_temporarios.add(self.ramo_falho)
                robo.caminho[:] = [origem]
                robo.visitados = {origem}
                self.retorno_origem_em_andamento = False
            elif len(robo.caminho) > 1:
                anterior = robo.caminho[-2]
                delta = (anterior[0] - robo.x, anterior[1] - robo.y)
                movimento = next(n for n, d in MOVIMENTOS.items() if d == delta)
                return {"movimento": movimento, "proxima": anterior, "tipo": "retrocesso"}

        ideal = self.movimento_ideal(robo.posicao)
        if ideal == 0:
            return None
        grupos = [[ideal], [normalizar_movimento(ideal + 1), normalizar_movimento(ideal - 1)],
                  [normalizar_movimento(ideal + 2), normalizar_movimento(ideal - 2)],
                  [normalizar_movimento(ideal + 3), normalizar_movimento(ideal - 3)],
                  [normalizar_movimento(ideal + 4)]]
        for grupo in grupos:
            candidatos = []
            for movimento in grupo:
                analise = self.analisar_direcao(robo, movimento)
                self.mostrar_analise(analise)
                if analise["livre"]:
                    candidatos.append(analise)
            if candidatos:
                candidatos.sort(key=lambda a: (
                    a["resultante"], distancia(a["proxima"], self.destino),
                    ordem_direita(a["movimento"], ideal)))
                escolha = candidatos[0]
                escolha["tipo"] = "avanco"
                escolha["criterio_selecao"] = {
                    "prioridade": "menor desvio angular disponível",
                    "desempate": "CNAPa, distância ao destino, sentido horário",
                }
                return escolha
        if not self.retorno_origem_usado and len(robo.caminho) > 1:
            self.retorno_origem_usado = self.retorno_origem_em_andamento = True
            self.ramo_falho = robo.caminho[1]
        if len(robo.caminho) > 1:
            anterior = robo.caminho[-2]
            delta = (anterior[0] - robo.x, anterior[1] - robo.y)
            movimento = next(n for n, d in MOVIMENTOS.items() if d == delta)
            return {"movimento": movimento, "proxima": anterior, "tipo": "retrocesso"}
        return {"tipo": "preso"}
