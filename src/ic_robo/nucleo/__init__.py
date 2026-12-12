"""Núcleo do robô: lógica pura, sem interface gráfica.

Importe daqui o que precisar, por exemplo:

    from ic_robo.nucleo import Ambiente, Simulacao

Mapa dos módulos (do mais básico ao mais alto nível):
    configuracao            parâmetros (NC, LE, FTC, FTCT, limites)
    movimentos              8 comandos, distâncias, direção ideal
    logica_paraconsistente  CNAPa e CNAPmax
    ambiente                plano, obstáculos e leitura de células
    robo                    posição e memórias do percurso
    planejador              escolha do próximo movimento
    simulacao               execução passo a passo
    reconstrucao            modo de reconstrução da rota em ciclos
    cenarios                exemplo da taça e JSON de obstáculos
    relatorios              textos explicativos (console e interface)
"""

from .ambiente import Ambiente
from .logica_paraconsistente import CNAPa, CNAPmax
from .movimentos import MOVIMENTOS, NOMES
from .planejador import PlanejadorParaconsistente
from .reconstrucao import ReconstrucaoPorCiclos
from .robo import Robo
from .simulacao import ResultadoPasso, Simulacao

__all__ = [
    "Ambiente", "CNAPa", "CNAPmax", "MOVIMENTOS", "NOMES",
    "PlanejadorParaconsistente", "ReconstrucaoPorCiclos", "Robo",
    "ResultadoPasso", "Simulacao",
]
