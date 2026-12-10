import math


# CONF

NC = 3
LE = 0.9

FTC = 0.0
FTCT = 1.0

# ERRO PROPOSITAL (material de estudo)
# False -> COMPORTAMENTO COM O ERRO (padrão):
#          toda célula já percorrida é vista como OBSTÁCULO e o
#          robô nunca volta por ela. Em um beco sem saída ele não
#          consegue recuar: nenhuma direção fica disponível e o
#          algoritmo repete a mesma análise para sempre (LOOP).
# True  -> RESOLUÇÃO: quando está sem saída, o robô volta pelas
#          células já usadas até encontrar uma nova saída.
VOLTAR_POR_CELULAS_USADAS = False

# Primeiro movimento fixo: o PRIMEIRO movimento do robô é sempre este
# (3 = Direita), desde que a célula vizinha esteja fisicamente livre.
# Use None para desligar e voltar ao comportamento normal.
PRIMEIRO_MOVIMENTO_FIXO = None

# Quantas vezes seguidas o robô pode ficar preso, sem se mover,
# antes de o programa declarar "LOOP INFINITO" e parar de simular.
# (A repetição é determinística: se a análise não mudou uma vez,
# nunca mais vai mudar.)
LIMITE_REPETICOES = 10

# Ordem em que as direções são testadas a partir do movimento ideal:
# o próprio ideal, depois a DIREITA (sentido horário, +1), depois a
# esquerda (-1), +2, -2, +3, -3 e, por último, a oposta.
ORDEM_DIREITA_PRIMEIRO = (0, 1, 7, 2, 6, 3, 5, 4)


def ordem_direita(movimento, ideal):
    """Posição do movimento na ordem 'direita primeiro' (0 = testado antes)."""
    return ORDEM_DIREITA_PRIMEIRO.index((movimento - ideal) % 8)

# Movimentos definidos no material
MOVIMENTOS = {
    1: (0, 1),       # Cima
    2: (1, 1),       # Diagonal superior direita
    3: (1, 0),       # Direita
    4: (1, -1),      # Diagonal inferior direita
    5: (0, -1),      # Baixo
    6: (-1, -1),     # Diagonal inferior esquerda
    7: (-1, 0),      # Esquerda
    8: (-1, 1)       # Diagonal superior esquerda
}

NOMES = {
    1: "Cima",
    2: "Diagonal superior direita",
    3: "Direita",
    4: "Diagonal inferior direita",
    5: "Baixo",
    6: "Diagonal inferior esquerda",
    7: "Esquerda",
    8: "Diagonal superior esquerda"
}


# FUN AUXILIARES

def normalizar_movimento(movimento):
    return ((movimento - 1) % 8) + 1


def distancia(a, b):
    return math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)


# CNAPa

class CNAPa:
    def __init__(self, ftct=FTCT, ftc=FTC):
        self.ftct = ftct
        self.ftc = ftc

    def analisar(self, mu, lamb):
        grau_certeza = mu - lamb
        grau_contradicao = mu + lamb - 1

        # Grau de Evidência Resultante
        mu_e = (grau_certeza + 1) / 2

        return {
            "gc": grau_certeza,
            "gct": grau_contradicao,
            "mu_e": mu_e
        }


# CNAPmax

class CNAPmax:
    def analisar(self, mu_a, mu_b):
        mu_e = (mu_a - mu_b + 1) / 2

        if mu_e >= 0.5:
            return mu_a

        return mu_b

    def analisar_rede(self, evidencias):
        if not evidencias:
            return 0.0

        resultado = evidencias[0]

        for evidencia in evidencias[1:]:
            resultado = self.analisar(resultado, evidencia)

        return resultado


# AMBIENTE

class Ambiente:
    def __init__(self, limite=10):
        self.limite = limite
        self.obstaculos = set()

        # Mapa conhecido pelo robô
        self.evidencias = {}

    def posicao_valida(self, posicao):
        x, y = posicao

        return (
            -self.limite <= x <= self.limite
            and
            -self.limite <= y <= self.limite
        )

    def adicionar_obstaculo(self, posicao):
        if self.posicao_valida(posicao):
            self.obstaculos.add(posicao)
            return True

        return False

    def tem_obstaculo(self, posicao):
        return posicao in self.obstaculos

    def ler_celula(self, posicao):
        """
        Proposição:
        "Existe obstáculo na célula"

        0.0 = livre
        1.0 = obstáculo
        """

        if not self.posicao_valida(posicao):
            evidencia = 1.0

        elif self.tem_obstaculo(posicao):
            evidencia = 1.0

        else:
            evidencia = 0.0

        self.evidencias[posicao] = evidencia

        return evidencia

    def mostrar(self, robo, destino):
        print("\nMAPA")
        print("R = Robô | D = Destino | # = Obstáculo")
        print("* = Rastro | . = Livre | ? = Desconhecida\n")

        for y in range(self.limite, -self.limite - 1, -1):
            print(f"{y:3} ", end="")

            for x in range(-self.limite, self.limite + 1):
                posicao = (x, y)

                if posicao == robo.posicao:
                    simbolo = "R"

                elif posicao == destino:
                    simbolo = "D"

                elif posicao in self.obstaculos:
                    simbolo = "#"

                elif posicao in robo.historico:
                    simbolo = "*"

                elif posicao in self.evidencias:
                    simbolo = "."

                else:
                    simbolo = "?"

                print(f"{simbolo:2}", end="")

            print()

        print()


# ROBÔ
class Robo:
    def __init__(self, x, y):
        self.x = x
        self.y = y

        self.historico = [(x, y)]

        # Caminho atual para permitir retrocesso
        self.caminho = [(x, y)]

        # Histórico de posições visitadas
        self.visitados = {(x, y)}

        # Posições deixadas pelo robô, bloqueadas temporariamente até o destino
        self.obstaculos_temporarios = set()

    @property
    def posicao(self):
        return self.x, self.y

    def mover(self, movimento, ambiente):
        dx, dy = MOVIMENTOS[movimento]

        nova_posicao = (self.x + dx, self.y + dy)

        if not ambiente.posicao_valida(nova_posicao):
            return False

        if ambiente.tem_obstaculo(nova_posicao):
            return False

        self.x, self.y = nova_posicao

        self.historico.append(nova_posicao)

        return True

    def parar(self):
        print("Robô parado.")


# PLANEJADOR PARACONSISTENTE

class PlanejadorParaconsistente:
    def __init__(self, ambiente, destino, nc=NC, le=LE):
        self.ambiente = ambiente
        self.destino = destino

        self.nc = nc
        self.le = le

        self.cnapa = CNAPa()
        self.cnapmax = CNAPmax()

    # Descobre qual movimento aponta para o destino

    def movimento_ideal(self, posicao):
        x, y = posicao
        xd, yd = self.destino

        dx = (xd > x) - (xd < x)
        dy = (yd > y) - (yd < y)

        direcoes = {
            (0, 1): 1,
            (1, 1): 2,
            (1, 0): 3,
            (1, -1): 4,
            (0, -1): 5,
            (-1, -1): 6,
            (-1, 0): 7,
            (-1, 1): 8
        }

        return direcoes.get((dx, dy), 0)

    # Rede CNAPa

    def rede_cnapa(self, evidencias):
        if not evidencias:
            return 1.0

        resultado = evidencias[0]

        for evidencia in evidencias[1:]:
            resultado = self.cnapa.analisar(resultado, evidencia)["mu_e"]

        return resultado

    # Analisa NC células em uma direção

    def analisar_direcao(self, robo, movimento, considerar_rastro=True):
        dx, dy = MOVIMENTOS[movimento]

        evidencias = []
        coordenadas = []

        for passo in range(1, self.nc + 1):
            posicao = (robo.x + dx * passo, robo.y + dy * passo)

            coordenadas.append(posicao)

            evidencia = self.ambiente.ler_celula(posicao)

            # Células deixadas pelo robô recebem evidência alta
            # até que ele alcance o destino.
            if (
                considerar_rastro
                and
                posicao in robo.obstaculos_temporarios
                and
                posicao != self.destino
            ):
                evidencia = 1.0

            evidencias.append(evidencia)

            if posicao == self.destino:
                break

        maior = self.cnapmax.analisar_rede(evidencias)

        resultante = self.rede_cnapa(evidencias)

        return {
            "movimento": movimento,
            "coordenadas": coordenadas,
            "evidencias": evidencias,
            "maior": maior,
            "resultante": resultante,
            "livre": maior < self.le,
            "proxima": coordenadas[0]
        }

    # Escolhe a melhor direção

    def escolher_proximo_movimento(self, robo):
        ideal = self.movimento_ideal(robo.posicao)

        if ideal == 0:
            return None

        # Primeiro movimento do robô: sempre o movimento fixo (3 - Direita)
        if PRIMEIRO_MOVIMENTO_FIXO and len(robo.historico) == 1:
            analise = self.analisar_direcao(robo, PRIMEIRO_MOVIMENTO_FIXO)
            self.mostrar_analise(analise)
            if self.ambiente.ler_celula(analise["proxima"]) < 1.0:
                analise["tipo"] = "avanco"
                return analise

        # Ordem de tentativa:
        # ideal
        # ±1
        # ±2
        # ±3
        # oposta

        grupos = [
            [ideal],

            [
                normalizar_movimento(ideal + 1),
                normalizar_movimento(ideal - 1)
            ],

            [
                normalizar_movimento(ideal + 2),
                normalizar_movimento(ideal - 2)
            ],

            [
                normalizar_movimento(ideal + 3),
                normalizar_movimento(ideal - 3)
            ],

            [
                normalizar_movimento(ideal + 4)
            ]
        ]

        for grupo in grupos:
            candidatos = []

            for movimento in grupo:
                analise = self.analisar_direcao(robo, movimento)

                self.mostrar_analise(analise)

                if analise["livre"]:
                    candidatos.append(analise)

            if candidatos:
                # Menor evidência resultante
                # Depois, mais próximo do destino
                # Depois, DIREITA primeiro (ordem horária a partir do ideal)

                candidatos.sort(
                    key=lambda a: (
                        a["resultante"],

                        distancia(a["proxima"], self.destino),

                        ordem_direita(a["movimento"], ideal)
                    )
                )

                escolha = candidatos[0]

                escolha["tipo"] = "avanco"

                return escolha

        # Nenhuma direção disponível.
        #
        # ERRO PROPOSITAL: as células temporariamente bloqueadas valem como
        # obstáculo (evidência 1.0), então o robô não tem como voltar.
        # Ele fica parado e a análise se repete.
        #
        # Com VOLTAR_POR_CELULAS_USADAS = True ele retrocede
        # pelo caminho que já fez.

        if not VOLTAR_POR_CELULAS_USADAS:
            return {
                "movimento": None,
                "proxima": robo.posicao,
                "tipo": "preso"
            }

        if len(robo.caminho) > 1:
            anterior = robo.caminho[-2]

            dx = anterior[0] - robo.x
            dy = anterior[1] - robo.y

            for numero, direcao in MOVIMENTOS.items():
                if direcao == (dx, dy):

                    return {
                        "movimento": numero,
                        "proxima": anterior,
                        "tipo": "retrocesso"
                    }

        return None

    def mostrar_analise(self, analise):
        numero = analise["movimento"]

        print(f"\nMovimento {numero} - {NOMES[numero]}")

        print("Células:", analise["coordenadas"])

        print("Evidências:", analise["evidencias"])

        print("CNAPmax:", round(analise["maior"], 3))

        print("CNAPa:", round(analise["resultante"], 3))

        print("Situação:", "LIVRE" if analise["livre"] else "BLOQUEADA")


# ENTRADAS

def receber_coordenada(mensagem, ambiente):
    while True:
        print(f"\n{mensagem}")

        try:
            x = int(input("X: "))
            y = int(input("Y: "))

        except ValueError:
            print("Digite números inteiros.")
            continue

        posicao = (x, y)

        if ambiente.posicao_valida(posicao):
            return posicao

        print("Posição fora do mapa.")


def criar_obstaculos(ambiente, origem, destino):
    print("\nDigite obstáculos no formato X Y.")

    print('Digite "fim" para terminar.\n')

    while True:
        entrada = input("Obstáculo: ").strip()

        if entrada.lower() == "fim":
            break

        entrada = entrada.replace(",", " ")

        partes = entrada.split()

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


# (versão em console)

def main():
    print("=" * 55)

    print("ROBÔ COM LÓGICA PARACONSISTENTE")

    print("=" * 55)

    print(
        f"""
NC = {NC}
LE = {LE}
Voltar por células usadas = {VOLTAR_POR_CELULAS_USADAS}  (False = erro proposital)

8 ↖     ↑ 1     ↗ 2

7 ←    ROBÔ     → 3

6 ↙     ↓ 5     ↘ 4
"""
    )

    ambiente = Ambiente(limite=10)

    origem = receber_coordenada("ORIGEM", ambiente)

    destino = receber_coordenada("DESTINO", ambiente)

    if origem == destino:
        print("O robô já está no destino.")

        return

    criar_obstaculos(ambiente, origem, destino)

    robo = Robo(origem[0], origem[1])

    planejador = PlanejadorParaconsistente(ambiente, destino)

    ambiente.evidencias[origem] = 0.0

    ambiente.mostrar(robo, destino)

    passos = 0

    repeticoes = 0

    while robo.posicao != destino:
        passos += 1

        print("\n" + "=" * 55)

        print(f"PASSO {passos}")

        print(f"Posição: {robo.posicao}")

        print(f"Destino: {destino}")

        decisao = planejador.escolher_proximo_movimento(robo)

        if decisao is None:
            print("\nNão existe caminho disponível.")

            break

        if decisao["tipo"] == "preso":
            repeticoes += 1

            print("\nROBÔ PRESO: todas as direções estão bloqueadas ou")
            print("já foram percorridas (células usadas = obstáculo).")
            print("Ele não pode voltar; repetindo a mesma análise "
                  f"({repeticoes}/{LIMITE_REPETICOES}).")

            if repeticoes >= LIMITE_REPETICOES:
                print("\nLOOP INFINITO: a análise não muda mais, o robô")
                print("ficaria repetindo este passo para sempre.")

                break

            continue

        repeticoes = 0

        movimento = decisao["movimento"]

        if decisao["tipo"] == "retrocesso":
            print("\nBeco sem saída.")

            print("Retrocedendo...")

        posicao_anterior = robo.posicao

        if not robo.mover(movimento, ambiente):
            print("Movimento bloqueado.")

            break

        # A posição que o robô deixou fica temporariamente bloqueada.
        robo.obstaculos_temporarios.add(posicao_anterior)

        if decisao["tipo"] == "retrocesso":
            robo.caminho.pop()

        else:
            robo.caminho.append(robo.posicao)

            robo.visitados.add(robo.posicao)

        ambiente.mostrar(robo, destino)

    if robo.posicao == destino:
        # Remove os bloqueios temporários ao alcançar o destino.
        robo.obstaculos_temporarios.clear()

        print("\nDESTINO ALCANÇADO!")

        print(f"Movimentos: {len(robo.historico) - 1}")

        print("Rastro:")

        print(robo.historico)

    robo.parar()


if __name__ == "__main__":
    main()