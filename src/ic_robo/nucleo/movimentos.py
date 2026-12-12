"""Os 8 comandos de movimento e funções geométricas do plano cartesiano.

Convenção (ver docs/notas-estudo/Sequencia_de_Comandos.pdf):

        8 ↖   ↑ 1   ↗ 2
        7 ←  ROBÔ   → 3
        6 ↙   ↓ 5   ↘ 4

Os números crescem no sentido horário. Por isso "+1" significa girar 45° para
a direita e "-1" girar 45° para a esquerda.
"""

import math

# Comando -> deslocamento (dx, dy) de UMA célula.
MOVIMENTOS = {
    1: (0, 1),    # Cima
    2: (1, 1),    # Diagonal superior direita
    3: (1, 0),    # Direita
    4: (1, -1),   # Diagonal inferior direita
    5: (0, -1),   # Baixo
    6: (-1, -1),  # Diagonal inferior esquerda
    7: (-1, 0),   # Esquerda
    8: (-1, 1),   # Diagonal superior esquerda
}

# Dicionário inverso: deslocamento (dx, dy) -> comando.
# Evita percorrer MOVIMENTOS toda vez que precisamos descobrir o comando
# de um deslocamento (antes isso era feito com laços repetidos no código).
COMANDO_POR_DESLOCAMENTO = {delta: comando for comando, delta in MOVIMENTOS.items()}

NOMES = {
    1: "Cima",
    2: "Diagonal superior direita",
    3: "Direita",
    4: "Diagonal inferior direita",
    5: "Baixo",
    6: "Diagonal inferior esquerda",
    7: "Esquerda",
    8: "Diagonal superior esquerda",
}

# Ordem em que as direções são AVALIADAS a partir do movimento ideal:
# o ideal, depois ±45°, ±90°, ±135° e por último a direção oposta (180°).
DESVIOS_AVALIACAO = (0, +1, -1, +2, -2, +3, -3, +4)

# Ordem de DESEMPATE: em caso de empate total, a direita (sentido horário)
# ganha. Os valores são o desvio em relação ao ideal, módulo 8:
# 0 = ideal, 1 = +45°, 7 = -45°, 2 = +90°, 6 = -90°, 3, 5 e 4 = oposta.
ORDEM_DIREITA_PRIMEIRO = (0, 1, 7, 2, 6, 3, 5, 4)


def normalizar_movimento(movimento):
    """Mantém o comando no intervalo circular 1..8 (ex.: 9 -> 1, 0 -> 8)."""
    return ((movimento - 1) % 8) + 1


def ordem_direita(movimento, ideal):
    """Posição do movimento na ordem de desempate "direita primeiro".

    Retorna 0 para o próprio ideal; quanto menor o número, maior a prioridade.
    """
    return ORDEM_DIREITA_PRIMEIRO.index((movimento - ideal) % 8)


def distancia(a, b):
    """Distância euclidiana entre duas posições (x, y)."""
    return math.hypot(b[0] - a[0], b[1] - a[1])


def deslocar(posicao, movimento, passos=1):
    """Posição alcançada ao andar `passos` células na direção `movimento`."""
    dx, dy = MOVIMENTOS[movimento]
    return posicao[0] + dx * passos, posicao[1] + dy * passos


def comando_entre(origem, destino):
    """Comando (1..8) que leva de `origem` a uma célula VIZINHA `destino`.

    Retorna None se as células não forem vizinhas (ou forem iguais).
    """
    delta = (destino[0] - origem[0], destino[1] - origem[1])
    return COMANDO_POR_DESLOCAMENTO.get(delta)


def comando_ideal(posicao, destino):
    """Comando que aponta da `posicao` diretamente para o `destino`.

    Usa apenas o SINAL das diferenças em X e Y (-1, 0 ou +1), por isso sempre
    resulta em uma das 8 direções. Retorna 0 quando já está no destino.
    """
    dx = (destino[0] > posicao[0]) - (destino[0] < posicao[0])
    dy = (destino[1] > posicao[1]) - (destino[1] < posicao[1])
    return COMANDO_POR_DESLOCAMENTO.get((dx, dy), 0)


def reconstruir_rota(origem, comandos):
    """Aplica uma sequência de comandos a partir da origem.

    Retorna a lista de posições visitadas, começando pela própria origem.
    """
    rota = [origem]
    for comando in comandos:
        rota.append(deslocar(rota[-1], comando))
    return rota
