import math


# CONF

NC = 3
LE = 0.9

FTC = 0.0
FTCT = 1.0

# Compatibilidade com versões anteriores.
# O comportamento atual permite apenas um retorno controlado à origem,
# quando a primeira rota escolhida termina em beco sem saída.
VOLTAR_POR_CELULAS_USADAS = False

# Primeiro movimento fixo: o PRIMEIRO movimento do robô é sempre este
# (3 = Direita), desde que a célula vizinha esteja fisicamente livre.
# Use None para desligar e voltar ao comportamento normal.
PRIMEIRO_MOVIMENTO_FIXO = None

# Quantas vezes seguidas o robô pode ficar preso, sem se mover,
# antes de o programa declarar "LOOP INFINITO" e parar de simular.
# (A repetição é determinística: se a análise não mudou uma vez,
# nunca mais vai mudar.)
LIMITE_REPETICOES = 1000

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
    """Mantém o número de movimento dentro do intervalo circular de 1 a 8.
    
    Uso: Usada no próprio arquivo nas linhas 370, 371, 375, 376, 380, 381, 385.
    """
    return ((movimento - 1) % 8) + 1


def distancia(a, b):
    """Calcula a distância euclidiana entre duas coordenadas do plano.
    
    Uso: Usada no próprio arquivo nas linhas 409.
    """
    return math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)


# CNAPa

class CNAPa:
    """Implementa a análise paraconsistente CNAPa usada para combinar evidências.
    
    Uso: Usada no próprio arquivo nas linhas 260. Também é utilizada por interface_robo.py.
    """
    def __init__(self, ftct=FTCT, ftc=FTC):
        """Inicializa os atributos e estruturas necessários para a classe.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        self.ftct = ftct
        self.ftc = ftc

    def analisar(self, mu, lamb):
        """Executa a CNAPa conforme as equações (3.10) a (3.21) da tese.

        mu e lamb representam os graus de evidência favorável e contrário.
        S1 (mu_e) é o grau de evidência resultante após a condição de controle;
        S2 (phi_e) é o intervalo de evidência resultante.
        """
        if not 0.0 <= mu <= 1.0:
            raise ValueError("mu deve estar entre 0 e 1.")
        if not 0.0 <= lamb <= 1.0:
            raise ValueError("lamb deve estar entre 0 e 1.")
        if not 0.0 <= self.ftct <= 1.0:
            raise ValueError("ftct deve estar entre 0 e 1.")
        if not 0.0 <= self.ftc <= 1.0:
            raise ValueError("ftc deve estar entre 0 e 1.")

        # Equações (3.10) a (3.13): valores de controle.
        vcve = (1.0 + self.ftc) / 2.0
        vcfa = (1.0 - self.ftc) / 2.0
        vcic = (1.0 + self.ftct) / 2.0
        vcpa = (1.0 - self.ftct) / 2.0

        # Equações (3.14), (3.15), (3.17) e (3.19).
        grau_certeza = mu - lamb
        grau_contradicao = mu + lamb - 1.0
        mu_e_bruto = (grau_certeza + 1.0) / 2.0
        mu_ctr = (mu + lamb) / 2.0
        phi_e = 1.0 - abs(grau_contradicao)

        # Condição de controle da saída S1, conforme a página 67.
        condicao_controle = (
            vcic > mu_ctr > vcpa
            and (vcve <= mu_e_bruto or mu_e_bruto <= vcfa)
        )
        mu_e = mu_e_bruto if condicao_controle else 0.5

        return {
            "gc": grau_certeza,
            "gct": grau_contradicao,
            "mu_ctr": mu_ctr,
            "mu_e_bruto": mu_e_bruto,
            "phi_e": phi_e,
            "vcve": vcve,
            "vcfa": vcfa,
            "vcic": vcic,
            "vcpa": vcpa,
            "condicao_controle": condicao_controle,
            "s1": mu_e,
            "s2": phi_e,
            "mu_e": mu_e,
        }


# CNAPmax

class CNAPmax:
    """Compara evidências e calcula o maior valor resultante ao longo de uma rede.
    
    Uso: Usada no próprio arquivo nas linhas 261. Também é utilizada por interface_robo.py.
    """
    def analisar(self, mu_a, mu_b):
        """Executa a etapa de análise correspondente à classe e devolve seus resultados.
        
        Uso: Usada no próprio arquivo nas linhas 116, 294.
        """
        mu_e = (mu_a - mu_b + 1) / 2

        if mu_e >= 0.5:
            return mu_a

        return mu_b

    def analisar_rede(self, evidencias):
        """Combina sequencialmente as evidências recebidas pela rede CNAPmax.
        
        Uso: Usada no próprio arquivo nas linhas 329.
        """
        if not evidencias:
            return 0.0

        resultado = evidencias[0]

        for evidencia in evidencias[1:]:
            resultado = self.analisar(resultado, evidencia)

        return resultado


# AMBIENTE

class Ambiente:
    """Representa o plano cartesiano, seus limites, obstáculos e evidências conhecidas.
    
    Uso: Usada no próprio arquivo nas linhas 553. Também é utilizada por interface_robo.py.
    """
    def __init__(self, limite=10):
        """Inicializa os atributos e estruturas necessários para a classe.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        self.limite = limite
        self.obstaculos = set()

        # Mapa conhecido pelo robô
        self.evidencias = {}

    def posicao_valida(self, posicao):
        """Verifica se uma coordenada está dentro dos limites do plano.
        
        Uso: Usada no próprio arquivo nas linhas 141, 159, 234, 486, 518.
        """
        x, y = posicao

        return (
            -self.limite <= x <= self.limite
            and
            -self.limite <= y <= self.limite
        )

    def adicionar_obstaculo(self, posicao):
        """Adiciona ao ambiente o obstáculo informado nos campos da interface.
        
        Uso: Usada no próprio arquivo nas linhas 527.
        """
        if self.posicao_valida(posicao):
            self.obstaculos.add(posicao)
            return True

        return False

    def tem_obstaculo(self, posicao):
        """Informa se existe obstáculo físico na coordenada consultada.
        
        Uso: Usada no próprio arquivo nas linhas 162, 237.
        """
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
        """Desenha no terminal o mapa, o robô, o destino, obstáculos e rastro.
        
        Uso: Usada no próprio arquivo nas linhas 572, 645.
        """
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
    """Armazena a posição e os históricos do robô e executa deslocamentos válidos.
    
    Uso: Usada no próprio arquivo nas linhas 566. Também é utilizada por interface_robo.py.
    """
    def __init__(self, x, y):
        """Inicializa os atributos e estruturas necessários para a classe.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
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
        """Retorna as coordenadas atuais do robô.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        return self.x, self.y

    def mover(self, movimento, ambiente):
        """Calcula e executa um deslocamento se a nova posição estiver dentro do mapa e sem obstáculo físico.
        
        Uso: Usada no próprio arquivo nas linhas 626.
        """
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
        """Finaliza a execução do robô, exibindo a mensagem de parada.
        
        Uso: Usada no próprio arquivo nas linhas 662.
        """
        print("Robô parado.")


# PLANEJADOR PARACONSISTENTE

class PlanejadorParaconsistente:
    """Analisa direções e escolhe o próximo movimento segundo os critérios do algoritmo.
    
    Uso: Usada no próprio arquivo nas linhas 568. Também é utilizada por interface_robo.py.
    """
    def __init__(self, ambiente, destino, nc=NC, le=LE):
        """Inicializa os atributos e estruturas necessários para a classe.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        self.ambiente = ambiente
        self.destino = destino

        self.nc = nc
        self.le = le

        self.cnapa = CNAPa()
        self.cnapmax = CNAPmax()

        # Controle do retorno inicial à origem. Após essa tentativa, o robô
        # ainda pode retroceder localmente pelo caminho em novos becos sem saída.
        self.retorno_origem_usado = False
        self.retorno_origem_em_andamento = False
        self.ramo_falho = None

        # Células que já integram o trecho final consolidado entre ciclos.
        # São restrições da reconstrução da rota, não obstáculos físicos.
        self.bloqueios_ciclo = set()

    # Descobre qual movimento aponta para o destino

    def movimento_ideal(self, posicao):
        """Identifica a direção que aponta diretamente da posição atual para o destino.
        
        Uso: Usada no próprio arquivo nas linhas 346.
        """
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
        """Combina as evidências de uma direção por meio da análise CNAPa.
        
        Uso: Usada no próprio arquivo nas linhas 331.
        """
        if not evidencias:
            return 1.0

        resultado = evidencias[0]

        for evidencia in evidencias[1:]:
            resultado = self.cnapa.analisar(resultado, evidencia)["mu_e"]

        return resultado

    # Analisa NC células em uma direção

    def analisar_direcao(self, robo, movimento, considerar_rastro=True):
        """Avalia as próximas NC células de uma direção, incluindo limites, obstáculos e rastro temporário.
        
        Uso: Usada no próprio arquivo nas linhas 353, 393.
        """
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
                posicao != self.destino
                and (
                    (considerar_rastro and posicao in robo.obstaculos_temporarios)
                    or posicao in self.bloqueios_ciclo
                )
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
        """Testa direções na ordem definida, compara candidatos e decide avanço, retrocesso ou condição de preso.
        
        Uso: Usada no próprio arquivo nas linhas 592.
        """
        # Se uma rota entrou em beco sem saída, retorna pelo caminho percorrido
        # até a origem. Esse recurso só pode ser utilizado uma vez.
        if self.retorno_origem_em_andamento:
            origem = robo.historico[0]
            if robo.posicao == origem:
                # Libera as demais células da primeira tentativa para permitir
                # uma rota alternativa, mas bloqueia a origem e o primeiro ramo
                # que levou ao beco sem saída, evitando repetir o ciclo.
                robo.obstaculos_temporarios.clear()
                robo.obstaculos_temporarios.add(origem)
                if self.ramo_falho is not None:
                    robo.obstaculos_temporarios.add(self.ramo_falho)
                robo.caminho[:] = [origem]
                robo.visitados = {origem}
                self.retorno_origem_em_andamento = False
            elif len(robo.caminho) > 1:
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
            else:
                self.retorno_origem_em_andamento = False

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

        # Avalia todas as direções antes de decidir.
        # A prioridade da direita é aplicada somente como desempate,
        # depois dos critérios paraconsistentes e da distância ao destino.
        candidatos = []

        for grupo in grupos:
            for movimento in grupo:
                analise = self.analisar_direcao(robo, movimento)
                self.mostrar_analise(analise)

                if analise["livre"]:
                    candidatos.append(analise)

        if candidatos:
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

        # Nenhuma direção disponível: se ainda não houve tentativa alternativa,
        # registra o primeiro ramo escolhido e retorna à origem uma única vez.
        if (not self.retorno_origem_usado and len(robo.caminho) > 1):
            self.retorno_origem_usado = True
            self.retorno_origem_em_andamento = True
            self.ramo_falho = robo.caminho[1]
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

        # Se a tentativa de retorno à origem já foi utilizada, ainda permite
        # retroceder uma célula pelo caminho atual sempre que surgir outro beco
        # sem saída. A célula abandonada permanece no conjunto temporário e,
        # portanto, não será escolhida novamente como avanço.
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

        return {
            "movimento": None,
            "proxima": robo.posicao,
            "tipo": "preso"
        }

    def mostrar_analise(self, analise):
        """Exibe os dados da análise de uma direção no terminal.
        
        Uso: Usada no próprio arquivo nas linhas 354, 395.
        """
        numero = analise["movimento"]

        print(f"\nMovimento {numero} - {NOMES[numero]}")

        print("Células:", analise["coordenadas"])

        print("Evidências:", analise["evidencias"])

        print("CNAPmax:", round(analise["maior"], 3))

        print("CNAPa:", round(analise["resultante"], 3))

        print("Situação:", "LIVRE" if analise["livre"] else "BLOQUEADA")


# ENTRADAS

def receber_coordenada(mensagem, ambiente):
    """Solicita uma coordenada inteira ao usuário e valida se está dentro do mapa.
    
    Uso: Usada no próprio arquivo nas linhas 555, 557.
    """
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
    """Recebe obstáculos informados no console e impede ocupar as posições de partida e destino.
    
    Uso: Usada no próprio arquivo nas linhas 564.
    """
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
    """Executa a versão de console: recebe pontos, configura o ambiente e simula o percurso.
    
    Uso: Usada no próprio arquivo nas linhas 666.
    """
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

    # Guarda os comandos reais na ordem cronológica de execução.
    seq_mov = []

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

        # Registra o comando somente depois de o movimento ser realizado.
        seq_mov.append(movimento)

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

    print("Sequência de comandos (ordem real de execução, origem → destino):")
    print(", ".join(map(str, seq_mov)) or "-")

    robo.parar()


if __name__ == "__main__":
    main()