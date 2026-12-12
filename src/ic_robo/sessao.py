"""SessaoSimulacao: o "controle" do simulador, sem depender de interface.

Tudo o que a janela precisa fazer quando o usuário clica em um botão está
aqui: validar entradas, mexer nos obstáculos, executar passos, montar o
texto do registro e a mensagem de status.

Quem usa:
    interface/janela.py  -> versão desktop (Tkinter)
    web/ponte.py         -> versão web (Pyodide, no navegador)

As interfaces só precisam:
    1. chamar os métodos desta classe;
    2. mostrar o que eles devolvem (uma `Atualizacao`);
    3. redesenhar o plano a partir dos atributos públicos
       (ambiente, trilha, analises_passo, destino, robo_pos);
    4. exibir avisos (`Aviso`) em uma caixa de diálogo.
"""

from dataclasses import dataclass, field

from .nucleo import cenarios
from .nucleo.ambiente import Ambiente
from .nucleo.configuracao import LIMITE_PLANO, LIMITE_REPETICOES
from .nucleo.movimentos import NOMES
from .nucleo.reconstrucao import CONCLUIDO, ERRO, ReconstrucaoPorCiclos
from .nucleo.relatorios import explicar_desvio, formatar_analises
from .nucleo.simulacao import (BLOQUEADO, LIMITE_PASSOS, LOOP_INFINITO, PRESO,
                               RETROCESSO, SEM_CAMINHO)

TEXTO_MODO = ("Modo: Planejamento normal em loop: ao concluir cada rota, o último "
              "movimento é subtraído das coordenadas do destino para criar o "
              "próximo cenário.\n")


class Aviso(Exception):
    """Problema que a interface deve mostrar ao usuário (ex.: caixa de diálogo)."""

    def __init__(self, titulo, mensagem):
        super().__init__(mensagem)
        self.titulo = titulo
        self.mensagem = mensagem


@dataclass
class Atualizacao:
    """O que a interface deve exibir depois de uma ação.

    linhas     -> pares (texto, etiqueta) para acrescentar ao registro
    status     -> nova mensagem da barra de status (None = manter)
    continuar  -> True se a interface deve agendar mais um passo
    limpar_registro -> True se o registro deve ser apagado ANTES das linhas
    """

    linhas: list = field(default_factory=list)
    status: str = None
    continuar: bool = False
    limpar_registro: bool = False


class SessaoSimulacao:
    """Estado de uma tela do simulador (obstáculos + execução atual)."""

    def __init__(self, limite=LIMITE_PLANO):
        self.limite = limite
        self.ambiente = Ambiente(limite=limite)

        self.reconstrucao = None   # ReconstrucaoPorCiclos (None = nada rodando)
        self.executando = False
        self.n_desvios = 0
        self.n_retro = 0

        # O que deve ser desenhado.
        self.robo_pos = (0, 0)
        self.trilha = []
        self.destino = None
        self.origem = None
        self.analises_passo = []

        # Textos dos campos "Posição de origem/destino" do painel.
        self.rotulo_origem = ""
        self.rotulo_destino = ""

    # ---------------------------------------------------------------- atalhos

    @property
    def simulacao(self):
        return self.reconstrucao.simulacao if self.reconstrucao else None

    @property
    def robo(self):
        return self.simulacao.robo if self.simulacao else None

    # ---------------------------------------------------------- coordenadas

    def ler_coordenada(self, texto_x, texto_y):
        """Converte os textos digitados em (x, y). Lança Aviso se inválido."""
        try:
            x, y = int(texto_x), int(texto_y)
        except (TypeError, ValueError):
            raise Aviso("Dados inválidos", "Informe X e Y como números inteiros.") from None
        if not self.ambiente.posicao_valida((x, y)):
            raise Aviso("Fora do plano", f"Use valores entre -{self.limite} e {self.limite}.")
        return x, y

    # ------------------------------------------------------------- obstáculos

    def alternar_obstaculo(self, posicao):
        """Clique no plano. Retorna True se algo mudou."""
        # Não altera o ambiente durante a execução (mudaria a simulação no meio).
        if self.executando:
            return False
        if not self.ambiente.posicao_valida(posicao) or posicao in (self.robo_pos, self.destino):
            return False
        self.ambiente.alternar_obstaculo(posicao)
        return True

    def adicionar_obstaculo(self, posicao):
        if posicao in (self.robo_pos, self.destino):
            raise Aviso("Posição ocupada", "O robô ou o destino está nessa célula.")
        self.ambiente.adicionar_obstaculo(posicao)

    def remover_obstaculo(self, posicao):
        self.ambiente.remover_obstaculo(posicao)

    def limpar_obstaculos(self):
        self.ambiente.obstaculos.clear()
        return Atualizacao(status="Obstáculos removidos.")

    def carregar_exemplo(self):
        """Cenário da taça. Retorna o exemplo (para preencher os campos) ou None."""
        if self.executando:
            return None
        exemplo = cenarios.EXEMPLO_TACA
        self.ambiente.substituir_obstaculos(exemplo["obstaculos"])
        self.robo_pos = self.origem = exemplo["origem"]
        self.destino = exemplo["destino"]
        self.trilha = []
        self.analises_passo = []
        return exemplo

    def posicoes_reservadas(self, digitadas=()):
        """Células que não podem receber obstáculo: as digitadas + destino/robô."""
        reservadas = set(digitadas)
        if self.destino is not None:
            reservadas.add(self.destino)
            reservadas.add(self.robo_pos)
        return reservadas

    def substituir_obstaculos(self, novos, digitadas=()):
        """Importação: troca todos os obstáculos. Lança Aviso se houver conflito."""
        conflito = set(novos) & self.posicoes_reservadas(digitadas)
        if conflito:
            raise Aviso(
                "Posição ocupada",
                "O arquivo contém obstáculo sobre uma origem, destino ou posição do robô: "
                + ", ".join(map(str, sorted(conflito))))
        self.ambiente.substituir_obstaculos(novos)
        return Atualizacao(status=f"{len(novos)} obstáculo(s) importado(s).")

    # --------------------------------------------------------------- execução

    def _validar_entrada(self, textos):
        try:
            xo, yo, xd, yd = (int(t) for t in textos)
        except (TypeError, ValueError):
            raise Aviso("Dados inválidos",
                        "Informe Xo, Yo, Xd e Yd como números inteiros.") from None
        if any(abs(v) > self.limite for v in (xo, yo, xd, yd)):
            raise Aviso("Fora do plano", f"Use valores entre -{self.limite} e {self.limite}.")
        if (xo, yo) in self.ambiente.obstaculos:
            raise Aviso("Obstáculo",
                        f"A origem ({xo}, {yo}) está sobre um obstáculo.\n"
                        "Remova o obstáculo dessa célula ou mude a origem.")
        if (xd, yd) in self.ambiente.obstaculos:
            raise Aviso("Obstáculo",
                        f"O destino ({xd}, {yd}) está sobre um obstáculo.\n"
                        "O robô só desvia de obstáculos que estão no caminho; "
                        "ele não consegue chegar numa célula ocupada.")
        return (xo, yo), (xd, yd)

    def iniciar(self, xo, yo, xd, yd):
        """Botão Executar. Recebe os textos dos 4 campos. Lança Aviso se inválido."""
        if self.executando:
            return Atualizacao()
        origem, destino = self._validar_entrada((xo, yo, xd, yd))
        if origem == destino:
            return Atualizacao(status="O robô já está no destino.")

        self.origem, self.destino = origem, destino
        self.robo_pos = origem
        self.trilha = [origem]
        self.rotulo_origem = f"({origem[0]}, {origem[1]})"
        self.rotulo_destino = f"({destino[0]}, {destino[1]})"

        self.reconstrucao = ReconstrucaoPorCiclos(self.ambiente, origem, destino)
        self.analises_passo = []
        self.n_desvios = 0
        self.n_retro = 0
        self.executando = True

        return Atualizacao(
            linhas=[(TEXTO_MODO, "info"),
                    (f"\n===== CICLO 1 | destino atual: {destino} =====\n", "passo")],
            status="Executando...", continuar=True, limpar_registro=True)

    def passo(self):
        """Uma iteração da animação. A interface chama de novo se `continuar`."""
        if not self.executando:
            return Atualizacao()
        if self.simulacao.chegou:
            return self._fim_de_ciclo()

        resultado = self.simulacao.passo()
        if resultado.tipo == LIMITE_PASSOS:
            return self._encerrar("Limite de passos atingido.")

        ideal = resultado.ideal
        linhas = [(f"\nPASSO {resultado.numero} | posição {resultado.posicao_anterior} → "
                   f"destino {self.destino} | movimento ideal: {ideal} ({NOMES[ideal]})\n",
                   "passo")]
        self.analises_passo = resultado.analises
        linhas.extend(formatar_analises(resultado.analises))

        if resultado.tipo == SEM_CAMINHO:
            linhas.append(("\n>> Não existe caminho disponível.\n", "bloq"))
            return self._encerrar("Não existe caminho disponível. Robô parado.", linhas)

        robo = self.robo
        if resultado.tipo in (PRESO, LOOP_INFINITO):
            linhas.append(("\n>> ROBÔ PRESO: nenhuma direção disponível e não há mais "
                           "células anteriores para retroceder. Repetindo a análise "
                           f"({resultado.repeticoes}/{LIMITE_REPETICOES}).\n", "bloq"))
            self.robo_pos = robo.posicao
            self.trilha = list(robo.historico)
            if resultado.tipo == LOOP_INFINITO:
                linhas.append(("\n>> LOOP INFINITO: a análise não muda mais; o robô repetiria "
                               "este passo para sempre.\n", "bloq"))
                return self._encerrar(f"LOOP INFINITO: robô preso em {robo.posicao}.", linhas)
            return Atualizacao(
                linhas,
                f"Passo {resultado.numero}: robô preso em {robo.posicao}; "
                f"repetindo a análise ({resultado.repeticoes}/{LIMITE_REPETICOES})",
                continuar=True)

        linhas.append(self._explicar_decisao(resultado))

        if resultado.tipo == BLOQUEADO:
            linhas.append(("\n>> Movimento bloqueado. Robô parado.\n", "bloq"))
            return self._encerrar("Movimento bloqueado. Robô parado.", linhas)

        movimento = resultado.movimento
        acao = "Beco sem saída, retrocedendo" if resultado.tipo == RETROCESSO else "Movimento"
        self.robo_pos = robo.posicao
        self.trilha = list(robo.historico)
        return Atualizacao(
            linhas,
            f"Passo {resultado.numero}: {acao} {movimento} - {NOMES[movimento]}"
            f" → ({robo.x}, {robo.y})",
            continuar=True)

    def _explicar_decisao(self, resultado):
        """Linha do registro dizendo por que o robô avançou, desviou ou recuou."""
        decisao = resultado.decisao
        movimento = decisao["movimento"]
        if decisao["tipo"] == RETROCESSO:
            self.n_retro += 1
            if resultado.retorno_origem:
                return ("\n>> BECO SEM SAÍDA: retorno único à origem iniciado. "
                        f"Retrocedendo para {decisao['proxima']}.\n", "desvio")
            return ("\n>> BECO SEM SAÍDA: retrocedendo pelo caminho percorrido "
                    f"para {decisao['proxima']}.\n", "desvio")
        if movimento != resultado.ideal:
            self.n_desvios += 1
            return (explicar_desvio(self.simulacao.planejador, decisao,
                                    resultado.ideal, resultado.analises), "desvio")
        return (f"\n>> Caminho livre: movimento {movimento} - {NOMES[movimento]}\n", "livre")

    def _fim_de_ciclo(self):
        """O robô chegou ao destino do ciclo: consolida e decide o próximo passo."""
        rec = self.reconstrucao
        resultado = rec.concluir_ciclo()
        linhas = [(resultado.registro, "info")] if resultado.registro else []

        if resultado.status == ERRO:
            return self._encerrar(resultado.mensagem, linhas)

        if resultado.status == CONCLUIDO:
            # Mostra a rota consolidada, não o último percurso isolado.
            self.destino = rec.destino_inicial
            self.rotulo_destino = f"({self.destino[0]}, {self.destino[1]})"
            self.trilha = list(rec.rota_final)
            self.robo_pos = rec.destino_inicial
            return self._encerrar(resultado.mensagem, linhas)

        # Novo ciclo: o robô volta à origem com o novo destino.
        self.destino = rec.destino
        self.rotulo_destino = f"({self.destino[0]}, {self.destino[1]})"
        self.robo_pos = rec.origem
        self.trilha = [rec.origem]
        linhas.append((f"\n===== CICLO {rec.ciclo} | novo destino: {self.destino} =====\n",
                       "passo"))
        return Atualizacao(linhas, continuar=True)

    # ------------------------------------------------------------ finalização

    def _resumo(self, titulo):
        """Linhas do resumo final: rota consolidada e estatísticas."""
        rec = self.reconstrucao
        total = (len(rec.sequencia_final) if rec.sequencia_final
                 else len(self.robo.historico) - 1)
        rota = rec.rota_final or self.robo.historico
        return [
            (f"\n===== {titulo} =====\n", "passo"),
            (f"Movimentos da rota final: {total} | "
             f"desvios/retrocessos (todos os ciclos): {self.n_desvios}/{self.n_retro}\n", "mov"),
            (f"Ciclos concluídos/iniciados: {rec.ciclo}\n", None),
            ("Últimos movimentos armazenados por ciclo: "
             + (", ".join(map(str, rec.ultimos_movimentos)) or "-") + "\n", None),
            ("Sequência final consolidada (origem → destino): "
             + (", ".join(map(str, rec.sequencia_final)) or "-") + "\n", None),
            ("Rota da sequência final: "
             + " → ".join(f"({x},{y})" for x, y in rota) + "\n", None),
        ]

    def _encerrar(self, mensagem, linhas=None):
        linhas = list(linhas or [])
        self.executando = False
        if self.simulacao is not None and self.simulacao.passos > 0:
            linhas.extend(self._resumo(mensagem))
        return Atualizacao(linhas, mensagem)

    def parar(self):
        """Botão Parar."""
        if self.executando:
            return self._encerrar("Execução interrompida.")
        return Atualizacao()

    def resetar(self):
        """Botão Resetar: limpa a execução (mantém os obstáculos)."""
        self.parar()
        self.reconstrucao = None
        self.robo_pos = (0, 0)
        self.trilha = []
        self.destino = None
        self.origem = None
        self.analises_passo = []
        self.rotulo_origem = ""
        self.rotulo_destino = ""
        return Atualizacao(status="Pronto.", limpar_registro=True)
