"""Planejador paraconsistente: decide o próximo movimento do robô.

Visão geral de UMA decisão (escolher_proximo_movimento):

  1. Se um "retorno à origem" estiver em andamento, continua voltando.
  2. Calcula o movimento IDEAL (o que aponta direto para o destino).
  3. Analisa as 8 direções (ideal, ±45°, ±90°, ±135°, oposta). Para cada uma:
       - lê as NC células à frente (evidência de obstáculo 0 ou 1);
       - CNAPmax -> maior evidência; se for < LE, a direção está LIVRE;
       - CNAPa   -> evidência resultante, usada para ordenar as livres.
  4. Entre as livres, escolhe pela ordem:
       menor CNAPa -> menor distância ao destino -> direita primeiro.
  5. Se nenhuma estiver livre (beco sem saída):
       - na 1ª vez, volta pelo caminho até a ORIGEM e bloqueia o ramo que falhou;
       - nas seguintes, recua uma célula por vez;
       - sem para onde recuar, o robô está PRESO.

Cada decisão é um dicionário com a chave "tipo":
    "avanco"     -> análise da direção escolhida (ver analisar_direcao)
    "retrocesso" -> {"movimento", "proxima", "tipo"}
    "preso"      -> {"movimento": None, "proxima": posição atual, "tipo"}
Retorna None quando o robô já está no destino.
"""

from .configuracao import LE, NC, PRIMEIRO_MOVIMENTO_FIXO
from .logica_paraconsistente import CNAPa, CNAPmax
from .movimentos import (DESVIOS_AVALIACAO, comando_entre, comando_ideal,
                         deslocar, distancia, normalizar_movimento,
                         ordem_direita)

AVANCO = "avanco"
RETROCESSO = "retrocesso"
PRESO = "preso"


class PlanejadorParaconsistente:
    """Escolhe movimentos usando CNAPmax (bloqueio) e CNAPa (preferência).

    Atributos públicos úteis para quem exibe a simulação:
        analises         -> análises das direções feitas na ÚLTIMA decisão,
                            na ordem em que foram avaliadas.
        bloqueios_ciclo  -> células proibidas pela reconstrução em ciclos
                            (ver nucleo/reconstrucao.py). Não são obstáculos
                            físicos, só restrições de planejamento.
        retorno_origem_em_andamento -> True enquanto o robô volta à origem.
    """

    def __init__(self, ambiente, destino, nc=NC, le=LE,
                 primeiro_movimento_fixo=PRIMEIRO_MOVIMENTO_FIXO):
        self.ambiente = ambiente
        self.destino = destino
        self.nc = nc
        self.le = le
        self.primeiro_movimento_fixo = primeiro_movimento_fixo

        self.cnapa = CNAPa()
        self.cnapmax = CNAPmax()

        # O retorno à origem só pode ser usado UMA vez por simulação.
        self.retorno_origem_usado = False
        self.retorno_origem_em_andamento = False
        # Primeira célula do ramo que levou ao beco sem saída.
        self.ramo_falho = None

        self.bloqueios_ciclo = set()
        self.analises = []

    # ------------------------------------------------------------------ util

    def movimento_ideal(self, posicao):
        """Comando que aponta direto para o destino (0 se já chegou)."""
        return comando_ideal(posicao, self.destino)

    def rede_cnapa(self, evidencias):
        """Evidência resultante da janela, pela rede de CNAPa encadeadas."""
        return self.cnapa.analisar_rede(evidencias)

    def _registrar_analise(self, analise):
        """Guarda a análise de uma direção para quem quiser exibi-la."""
        self.analises.append(analise)

    def _retroceder(self, robo):
        """Decisão de voltar uma célula pelo caminho ativo (ou None se impossível)."""
        if len(robo.caminho) < 2:
            return None

        anterior = robo.caminho[-2]
        movimento = comando_entre(robo.posicao, anterior)
        if movimento is None:
            return None

        return {"movimento": movimento, "proxima": anterior, "tipo": RETROCESSO}

    # --------------------------------------------------------------- análise

    def analisar_direcao(self, robo, movimento, considerar_rastro=True):
        """Lê as próximas NC células na direção `movimento`.

        Uma célula recebe evidência 1.0 (bloqueada) se: estiver fora do plano,
        tiver obstáculo físico, estiver no rastro temporário do robô ou nos
        bloqueios de ciclo. O destino nunca é bloqueado pelo rastro, e a
        leitura para ao alcançá-lo (não faz sentido olhar além do destino).

        Retorna um dicionário com:
            movimento, coordenadas, evidencias,
            maior      -> saída da CNAPmax (maior evidência da janela)
            resultante -> saída da rede de CNAPa
            livre      -> maior < LE
            proxima    -> primeira célula da janela (para onde o robô iria)
        """
        evidencias = []
        coordenadas = []

        for passo in range(1, self.nc + 1):
            posicao = deslocar(robo.posicao, movimento, passo)
            coordenadas.append(posicao)

            evidencia = self.ambiente.ler_celula(posicao)

            bloqueada_pelo_planejamento = (
                (considerar_rastro and posicao in robo.obstaculos_temporarios)
                or posicao in self.bloqueios_ciclo
            )
            if posicao != self.destino and bloqueada_pelo_planejamento:
                evidencia = 1.0

            evidencias.append(evidencia)

            if posicao == self.destino:
                break

        maior = self.cnapmax.analisar_rede(evidencias)

        return {
            "movimento": movimento,
            "coordenadas": coordenadas,
            "evidencias": evidencias,
            "maior": maior,
            "resultante": self.rede_cnapa(evidencias),
            "livre": maior < self.le,
            "proxima": coordenadas[0],
        }

    def chave_preferencia(self, analise, ideal):
        """Critério de ordenação das direções livres (menor = melhor).

        1º menor evidência resultante (CNAPa);
        2º menor distância da próxima célula ao destino;
        3º desempate pela direita (sentido horário).
        """
        return (
            analise["resultante"],
            distancia(analise["proxima"], self.destino),
            ordem_direita(analise["movimento"], ideal),
        )

    # --------------------------------------------------------------- decisão

    def _continuar_retorno_origem(self, robo):
        """Passo do retorno à origem. Retorna a decisão ou None se acabou."""
        origem = robo.historico[0]

        if robo.posicao == origem:
            # Chegou de volta: libera o rastro da 1ª tentativa, mas mantém
            # bloqueadas a origem e a primeira célula do ramo que falhou,
            # para o robô tentar um caminho diferente.
            robo.obstaculos_temporarios.clear()
            robo.obstaculos_temporarios.add(origem)
            if self.ramo_falho is not None:
                robo.obstaculos_temporarios.add(self.ramo_falho)
            robo.caminho[:] = [origem]
            robo.visitados = {origem}
            self.retorno_origem_em_andamento = False
            return None

        if len(robo.caminho) > 1:
            return self._retroceder(robo)

        self.retorno_origem_em_andamento = False
        return None

    def escolher_proximo_movimento(self, robo):
        """Decide o próximo movimento (ver docstring do módulo)."""
        self.analises = []

        if self.retorno_origem_em_andamento:
            decisao = self._continuar_retorno_origem(robo)
            if decisao is not None:
                return decisao

        ideal = self.movimento_ideal(robo.posicao)
        if ideal == 0:
            return None

        # Opção experimental: força o primeiro movimento (ver configuracao.py).
        if self.primeiro_movimento_fixo and len(robo.historico) == 1:
            analise = self.analisar_direcao(robo, self.primeiro_movimento_fixo)
            self._registrar_analise(analise)
            if self.ambiente.ler_celula(analise["proxima"]) < 1.0:
                analise["tipo"] = AVANCO
                return analise

        # Avalia TODAS as direções antes de decidir (a ordem só importa para
        # a exibição; a escolha é feita pela chave de preferência).
        candidatos = []
        for desvio in DESVIOS_AVALIACAO:
            analise = self.analisar_direcao(robo, normalizar_movimento(ideal + desvio))
            self._registrar_analise(analise)
            if analise["livre"]:
                candidatos.append(analise)

        if candidatos:
            # min() devolve o primeiro mínimo, igual a sorted(...)[0], porém
            # sem ordenar a lista inteira.
            escolha = min(candidatos, key=lambda a: self.chave_preferencia(a, ideal))
            escolha["tipo"] = AVANCO
            return escolha

        # Beco sem saída. Na primeira vez, inicia o retorno à origem.
        if not self.retorno_origem_usado and len(robo.caminho) > 1:
            self.retorno_origem_usado = True
            self.retorno_origem_em_andamento = True
            self.ramo_falho = robo.caminho[1]
            decisao = self._retroceder(robo)
            if decisao is not None:
                return decisao

        # Retorno à origem já usado: recua uma célula. A célula abandonada
        # continua no rastro temporário e não será escolhida de novo.
        decisao = self._retroceder(robo)
        if decisao is not None:
            return decisao

        return {"movimento": None, "proxima": robo.posicao, "tipo": PRESO}
