"""Simulacao: executa a navegação passo a passo, sem depender de interface.

Antes, o mesmo laço "decidir -> mover -> atualizar caminho" existia copiado
no console (main) e na interface (_passo). Agora as duas versões chamam
`Simulacao.passo()` e só cuidam de EXIBIR o resultado.

Exemplo de uso:

    ambiente = Ambiente()
    sim = Simulacao(ambiente, origem=(0, 0), destino=(5, 5))
    while not sim.terminou:
        resultado = sim.passo()
        print(resultado.tipo, resultado.movimento)
"""

from dataclasses import dataclass, field

from .configuracao import LIMITE_REPETICOES
from .planejador import AVANCO, PRESO, RETROCESSO, PlanejadorParaconsistente
from .robo import Robo

# Tipos de resultado de um passo, além de AVANCO / RETROCESSO / PRESO:
SEM_CAMINHO = "sem_caminho"        # planejador não encontrou movimento
LOOP_INFINITO = "loop_infinito"    # preso LIMITE_REPETICOES vezes seguidas
BLOQUEADO = "bloqueado"            # Robo.mover recusou o movimento
LIMITE_PASSOS = "limite_passos"    # atingiu max_passos

# Resultados que encerram a simulação.
TIPOS_FINAIS = {SEM_CAMINHO, LOOP_INFINITO, BLOQUEADO, LIMITE_PASSOS}


@dataclass
class ResultadoPasso:
    """O que aconteceu em um passo. Usado pelo console e pela interface."""

    tipo: str
    numero: int                     # número do passo (1, 2, 3...)
    posicao_anterior: tuple
    ideal: int = 0                  # movimento ideal calculado neste passo
    decisao: dict = None            # decisão devolvida pelo planejador
    analises: list = field(default_factory=list)  # análises das direções
    repeticoes: int = 0             # vezes seguidas que o robô ficou preso
    retorno_origem: bool = False    # True se o retrocesso é do retorno à origem

    @property
    def movimento(self):
        return self.decisao.get("movimento") if self.decisao else None

    @property
    def encerra(self):
        return self.tipo in TIPOS_FINAIS


class Simulacao:
    """Uma navegação da origem até o destino.

    Parâmetros:
        ambiente          -> Ambiente com os obstáculos.
        origem, destino   -> posições (x, y).
        bloqueios_ciclo   -> células proibidas (usado pela reconstrução).
        max_passos        -> None = sem limite (console); a GUI usa MAX_PASSOS.
        planejador_cls    -> permite trocar o planejador (útil em testes ou
                             para experimentar outra estratégia).
    """

    def __init__(self, ambiente, origem, destino, bloqueios_ciclo=(),
                 max_passos=None, limite_repeticoes=LIMITE_REPETICOES,
                 planejador_cls=PlanejadorParaconsistente):
        self.ambiente = ambiente
        self.origem = origem
        self.destino = destino
        self.max_passos = max_passos
        self.limite_repeticoes = limite_repeticoes

        self.robo = Robo(*origem)
        self.planejador = planejador_cls(ambiente, destino)
        self.planejador.bloqueios_ciclo = set(bloqueios_ciclo)
        ambiente.reiniciar_mapa_conhecido(origem)

        self.passos = 0
        self.repeticoes = 0
        self.sequencia = []        # comandos executados, em ordem real
        self.encerrada_por = None  # tipo do resultado que encerrou (ou None)

    @property
    def chegou(self):
        return self.robo.posicao == self.destino

    @property
    def terminou(self):
        return self.chegou or self.encerrada_por is not None

    def passo(self):
        """Decide e executa UM movimento. Retorna um ResultadoPasso."""
        robo = self.robo
        posicao_anterior = robo.posicao

        if self.max_passos is not None and self.passos >= self.max_passos:
            return self._encerrar(ResultadoPasso(LIMITE_PASSOS, self.passos, posicao_anterior))

        self.passos += 1
        ideal = self.planejador.movimento_ideal(robo.posicao)
        decisao = self.planejador.escolher_proximo_movimento(robo)
        resultado = ResultadoPasso(
            tipo=SEM_CAMINHO, numero=self.passos, posicao_anterior=posicao_anterior,
            ideal=ideal, decisao=decisao, analises=list(self.planejador.analises),
        )

        if decisao is None:
            return self._encerrar(resultado)

        if decisao["tipo"] == PRESO:
            self.repeticoes += 1
            resultado.repeticoes = self.repeticoes
            resultado.tipo = PRESO
            if self.repeticoes >= self.limite_repeticoes:
                resultado.tipo = LOOP_INFINITO
                return self._encerrar(resultado)
            return resultado

        self.repeticoes = 0
        resultado.tipo = decisao["tipo"]
        resultado.retorno_origem = self.planejador.retorno_origem_em_andamento

        if not robo.mover(decisao["movimento"], self.ambiente):
            resultado.tipo = BLOQUEADO
            return self._encerrar(resultado)

        self.sequencia.append(decisao["movimento"])

        # A célula que o robô deixou fica bloqueada até ele chegar ao destino.
        robo.obstaculos_temporarios.add(posicao_anterior)

        if decisao["tipo"] == RETROCESSO:
            robo.caminho.pop()
        else:
            robo.caminho.append(robo.posicao)
            robo.visitados.add(robo.posicao)

        if self.chegou:
            robo.obstaculos_temporarios.clear()

        return resultado

    def executar(self):
        """Roda até terminar e devolve a lista de resultados (útil em testes)."""
        resultados = []
        while not self.terminou:
            resultados.append(self.passo())
        return resultados

    def _encerrar(self, resultado):
        self.encerrada_por = resultado.tipo
        return resultado


__all__ = [
    "Simulacao", "ResultadoPasso", "AVANCO", "RETROCESSO", "PRESO",
    "SEM_CAMINHO", "LOOP_INFINITO", "BLOQUEADO", "LIMITE_PASSOS",
]
