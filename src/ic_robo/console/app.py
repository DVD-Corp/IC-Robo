"""Versão de terminal do simulador.

Execute com:  python src/main.py --console

Toda a lógica vem de ic_robo.nucleo; aqui só existem entrada de dados
(input) e exibição em texto (print).
"""

import sys

from ..nucleo.ambiente import Ambiente
from ..nucleo.configuracao import LE, LIMITE_REPETICOES, NC
from ..nucleo.relatorios import formatar_analises, texto
from ..nucleo.simulacao import (LOOP_INFINITO, PRESO, RETROCESSO, SEM_CAMINHO,
                                BLOQUEADO, Simulacao)

LINHA = "=" * 55


# --------------------------------------------------------------------- mapa

def desenhar_mapa(ambiente, robo, destino):
    """Mapa em texto: R robô, D destino, # obstáculo, * rastro, . lida, ? desconhecida."""
    print("\nMAPA")
    print("R = Robô | D = Destino | # = Obstáculo")
    print("* = Rastro | . = Livre | ? = Desconhecida\n")

    rastro = set(robo.historico)  # set: consulta O(1) em vez de O(n) na lista
    for y in range(ambiente.limite, -ambiente.limite - 1, -1):
        linha = [f"{y:3} "]
        for x in range(-ambiente.limite, ambiente.limite + 1):
            posicao = (x, y)
            if posicao == robo.posicao:
                simbolo = "R"
            elif posicao == destino:
                simbolo = "D"
            elif posicao in ambiente.obstaculos:
                simbolo = "#"
            elif posicao in rastro:
                simbolo = "*"
            elif posicao in ambiente.evidencias:
                simbolo = "."
            else:
                simbolo = "?"
            linha.append(f"{simbolo:2}")
        print("".join(linha))
    print()


# ------------------------------------------------------------------ entradas

def receber_coordenada(mensagem, ambiente):
    """Pede X e Y inteiros até receber uma posição dentro do plano."""
    while True:
        print(f"\n{mensagem}")
        try:
            x = int(input("X: "))
            y = int(input("Y: "))
        except ValueError:
            print("Digite números inteiros.")
            continue

        if ambiente.posicao_valida((x, y)):
            return x, y
        print("Posição fora do mapa.")


def criar_obstaculos(ambiente, origem, destino):
    """Lê obstáculos no formato "X Y" (ou "X,Y") até o usuário digitar "fim"."""
    print("\nDigite obstáculos no formato X Y.")
    print('Digite "fim" para terminar.\n')

    while True:
        entrada = input("Obstáculo: ").strip()
        if entrada.lower() == "fim":
            break

        partes = entrada.replace(",", " ").split()
        if len(partes) != 2:
            print("Digite X Y.")
            continue

        try:
            posicao = (int(partes[0]), int(partes[1]))
        except ValueError:
            print("Coordenada inválida.")
            continue

        if not ambiente.posicao_valida(posicao):
            print("Fora do mapa.")
            continue

        if posicao in (origem, destino):
            print("Não coloque obstáculo na origem ou destino.")
            continue

        ambiente.adicionar_obstaculo(posicao)


# ---------------------------------------------------------------- simulação

def mostrar_resultado(resultado):
    """Imprime as análises e o desfecho de um passo."""
    print(texto(formatar_analises(resultado.analises)), end="")

    if resultado.tipo == SEM_CAMINHO:
        print("\nNão existe caminho disponível.")
    elif resultado.tipo in (PRESO, LOOP_INFINITO):
        print("\nROBÔ PRESO: todas as direções estão bloqueadas ou")
        print("já foram percorridas (células usadas = obstáculo).")
        print("Ele não pode voltar; repetindo a mesma análise "
              f"({resultado.repeticoes}/{LIMITE_REPETICOES}).")
        if resultado.tipo == LOOP_INFINITO:
            print("\nLOOP INFINITO: a análise não muda mais, o robô")
            print("ficaria repetindo este passo para sempre.")
    elif resultado.tipo == RETROCESSO:
        print("\nBeco sem saída.")
        print("Retrocedendo...")

    if resultado.tipo == BLOQUEADO:
        print("Movimento bloqueado.")


def main():
    """Fluxo completo: pede dados, simula e mostra a sequência de comandos."""
    # No Windows, com a saída redirecionada (pipe/arquivo), o padrão é cp1252,
    # que não tem as setas ↖ ↗ ↙ ↘ e derrubava o programa. UTF-8 resolve.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print(LINHA)
    print("ROBÔ COM LÓGICA PARACONSISTENTE")
    print(LINHA)
    print(f"""
NC = {NC}
LE = {LE}

8 ↖     ↑ 1     ↗ 2

7 ←    ROBÔ     → 3

6 ↙     ↓ 5     ↘ 4
""")

    ambiente = Ambiente()
    origem = receber_coordenada("ORIGEM", ambiente)
    destino = receber_coordenada("DESTINO", ambiente)

    if origem == destino:
        print("O robô já está no destino.")
        return

    criar_obstaculos(ambiente, origem, destino)

    sim = Simulacao(ambiente, origem, destino)
    desenhar_mapa(ambiente, sim.robo, destino)

    while not sim.terminou:
        print("\n" + LINHA)
        print(f"PASSO {sim.passos + 1}")
        print(f"Posição: {sim.robo.posicao}")
        print(f"Destino: {destino}")

        resultado = sim.passo()
        mostrar_resultado(resultado)

        # Só redesenha quando o robô realmente se moveu.
        if resultado.tipo != PRESO and not resultado.encerra:
            desenhar_mapa(ambiente, sim.robo, destino)

    if sim.chegou:
        print("\nDESTINO ALCANÇADO!")
        print(f"Movimentos: {len(sim.robo.historico) - 1}")
        print("Rastro:")
        print(sim.robo.historico)

    print("Sequência de comandos (ordem real de execução, origem → destino):")
    print(", ".join(map(str, sim.sequencia)) or "-")
    print("Robô parado.")


if __name__ == "__main__":
    main()
