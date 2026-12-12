"""Convenções cartesianas de movimento do simulador."""

import math

MOVIMENTOS = {
    1: (0, 1), 2: (1, 1), 3: (1, 0), 4: (1, -1),
    5: (0, -1), 6: (-1, -1), 7: (-1, 0), 8: (-1, 1),
}
NOMES = {
    1: "Cima", 2: "Diagonal superior direita", 3: "Direita",
    4: "Diagonal inferior direita", 5: "Baixo",
    6: "Diagonal inferior esquerda", 7: "Esquerda",
    8: "Diagonal superior esquerda",
}


def normalizar_movimento(movimento):
    return ((movimento - 1) % 8) + 1


def distancia(posicao_a, posicao_b):
    return math.sqrt((posicao_b[0] - posicao_a[0]) ** 2
                     + (posicao_b[1] - posicao_a[1]) ** 2)


def ordem_direita(movimento, ideal):
    ordem = (0, 1, 7, 2, 6, 3, 5, 4)
    return ordem.index((movimento - ideal) % 8)
