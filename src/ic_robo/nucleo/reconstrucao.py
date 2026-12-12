"""Reconstrução da rota em ciclos (modo usado pela interface gráfica).

Ideia: em vez de confiar no rastro de UMA navegação (que pode ter idas e
voltas), a rota final é montada de trás para frente.

  Ciclo 1: navega de O até D. Guarda o ÚLTIMO movimento m1 (a aresta que
           entrou em D) e define o novo destino D1 = D - m1.
  Ciclo 2: navega de O até D1. Guarda m2 e define D2 = D1 - m2.
  ...      até que o novo destino seja a própria origem O.

Rota final = [mk, ..., m2, m1] (ordem inversa dos ciclos).

Cada destino já consolidado vira um "bloqueio de ciclo" para os ciclos
seguintes, impedindo que a rota passe duas vezes pela mesma célula.

Esta classe não sabe nada de Tkinter: a interface só chama
`concluir_ciclo()` quando a simulação atual chega ao destino e exibe o
resultado.
"""

from dataclasses import dataclass

from .configuracao import MAX_PASSOS
from .movimentos import MOVIMENTOS, NOMES, comando_entre, reconstruir_rota
from .simulacao import Simulacao

# Estados devolvidos por concluir_ciclo().
NOVO_CICLO = "novo_ciclo"
CONCLUIDO = "concluido"
ERRO = "erro"


@dataclass
class ResultadoCiclo:
    status: str          # NOVO_CICLO, CONCLUIDO ou ERRO
    mensagem: str = ""   # mensagem final (CONCLUIDO/ERRO)
    registro: str = ""   # texto explicativo do ciclo, para o log


class ReconstrucaoPorCiclos:
    """Coordena vários ciclos de Simulacao até reconstruir a rota final."""

    def __init__(self, ambiente, origem, destino, max_passos=MAX_PASSOS,
                 max_ciclos=MAX_PASSOS):
        self.ambiente = ambiente
        self.origem = origem
        self.destino_inicial = destino
        self.destino = destino          # destino do ciclo atual
        self.max_passos = max_passos
        self.max_ciclos = max_ciclos

        self.ciclo = 1
        self.ultimos_movimentos = []    # último movimento de cada ciclo
        self.destinos_consolidados = set()
        self.sequencia_final = []       # comandos da origem ao destino inicial
        self.rota_final = []            # posições da rota final

        self.simulacao = self._nova_simulacao()

    def _nova_simulacao(self):
        return Simulacao(self.ambiente, self.origem, self.destino,
                         bloqueios_ciclo=self.destinos_consolidados,
                         max_passos=self.max_passos)

    def concluir_ciclo(self):
        """Chamar quando `self.simulacao.chegou` for True.

        Consolida o último movimento do ciclo e prepara o próximo ciclo,
        ou finaliza a reconstrução (com sucesso ou erro).
        """
        robo = self.simulacao.robo
        robo.obstaculos_temporarios.clear()

        if not self.simulacao.sequencia:
            return ResultadoCiclo(ERRO, "Ciclo concluído sem movimento registrado.")

        # Usa a última aresta do CAMINHO ATIVO, e não o último comando bruto
        # (que pode ser um retrocesso): ela é a entrada real no destino.
        if len(robo.caminho) < 2 or robo.caminho[-1] != self.destino:
            return ResultadoCiclo(
                ERRO,
                "Ciclo concluído sem predecessor válido no caminho ativo; "
                "não é possível atualizar o destino com segurança.")

        predecessor = robo.caminho[-2]
        ultimo_movimento = comando_entre(predecessor, self.destino)
        if ultimo_movimento is None:
            return ResultadoCiclo(
                ERRO, "A última aresta do caminho não corresponde a um movimento válido.")

        dx, dy = MOVIMENTOS[ultimo_movimento]
        self.ultimos_movimentos.append(ultimo_movimento)
        self.destinos_consolidados.add(self.destino)
        novo_destino = predecessor
        registro = (
            f"\n>> CICLO {self.ciclo} concluído. Último movimento: "
            f"{ultimo_movimento} ({NOMES[ultimo_movimento]}), deslocamento ({dx}, {dy}).\n"
            f"   Atualização do destino: {self.destino} - ({dx}, {dy}) = {novo_destino}.\n")

        if novo_destino == self.origem:
            return self._finalizar(registro)

        # Proteções: não iniciar um ciclo inválido nem repetir para sempre.
        if novo_destino in self.destinos_consolidados:
            return ResultadoCiclo(
                ERRO,
                f"Reconstrução interrompida: o próximo destino {novo_destino} "
                "já pertence ao trecho final consolidado. Isso indica repetição "
                "de célula e impediria a progressão da rota.", registro)

        if (not self.ambiente.posicao_valida(novo_destino)
                or novo_destino in self.ambiente.obstaculos
                or self.ciclo >= self.max_ciclos):
            return ResultadoCiclo(
                ERRO,
                f"Loop interrompido: próximo destino {novo_destino} é inválido "
                "ou o limite de ciclos foi atingido.", registro)

        self.ciclo += 1
        self.destino = novo_destino
        self.simulacao = self._nova_simulacao()
        return ResultadoCiclo(NOVO_CICLO, registro=registro)

    def _finalizar(self, registro):
        """Monta a rota final e valida se ela é coerente."""
        self.sequencia_final = list(reversed(self.ultimos_movimentos))
        self.rota_final = reconstruir_rota(self.origem, self.sequencia_final)

        if self.rota_final[-1] != self.destino_inicial:
            return ResultadoCiclo(
                ERRO,
                "Loop encerrado, mas a sequência armazenada não recompôs "
                "o destino inicial. Verifique os movimentos dos ciclos.", registro)

        colisoes = set(self.rota_final[1:]) & self.ambiente.obstaculos
        if colisoes:
            return ResultadoCiclo(
                ERRO,
                "Rota reconstruída inválida: contém obstáculo(s) físico(s) "
                f"nas posições {sorted(colisoes)}.", registro)

        if len(self.rota_final) != len(set(self.rota_final)):
            return ResultadoCiclo(
                ERRO, "Rota reconstruída inválida: contém posições repetidas.", registro)

        self.destino = self.destino_inicial
        return ResultadoCiclo(
            CONCLUIDO,
            f"Loop concluído: {self.ciclo} ciclos. Sequência final consolidada.",
            registro)
