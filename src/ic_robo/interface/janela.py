"""Janela principal do simulador (Tkinter).

Responsabilidades desta classe:
  * montar o painel lateral (coordenadas, botões, obstáculos, legenda);
  * ler/validar o que o usuário digita;
  * animar a simulação chamando o núcleo a cada ATRASO_MS;
  * exibir resultados no PlanoCartesiano e no PainelRegistro.

Ela NÃO decide movimentos: isso é feito por ic_robo.nucleo (Simulacao e
ReconstrucaoPorCiclos). Para mudar o algoritmo, altere o núcleo.
"""

import tkinter as tk
from tkinter import filedialog, messagebox

from ..nucleo import cenarios
from ..nucleo.ambiente import Ambiente
from ..nucleo.configuracao import LE, LIMITE_PLANO, LIMITE_REPETICOES
from ..nucleo.movimentos import NOMES
from ..nucleo.reconstrucao import CONCLUIDO, ERRO, ReconstrucaoPorCiclos
from ..nucleo.relatorios import explicar_desvio, formatar_analises
from ..nucleo.simulacao import (BLOQUEADO, LIMITE_PASSOS, LOOP_INFINITO, PRESO,
                                RETROCESSO, SEM_CAMINHO)
from . import componentes as ui
from .painel_registro import PainelRegistro
from .plano_cartesiano import PlanoCartesiano
from .tema import (ATRASO_MS, COR_BOTAO, COR_BOTAO_ATIVO, COR_FUNDO,
                   COR_LIDA_BLOQUEADA, COR_LIDA_LIVRE, COR_OBSTACULO,
                   COR_RASTRO, COR_ROBO, COR_STATUS, COR_TEXTO_SECUNDARIO, FONTE)

FILTRO_JSON = [("Arquivo JSON", "*.json"), ("Todos os arquivos", "*.*")]


class InterfaceRobo:
    """Monta e controla a interface gráfica do simulador."""

    def __init__(self, root: tk.Tk, limite=LIMITE_PLANO):
        self.root = root
        root.title("Simulador de Robô - Plano Cartesiano")
        root.geometry("1260x880")
        root.minsize(900, 600)
        root.configure(bg=COR_FUNDO)

        self.limite = limite
        self.ambiente = Ambiente(limite=limite)

        # Estado da execução atual.
        self.reconstrucao = None   # ReconstrucaoPorCiclos (None = nada rodando)
        self.executando = False
        self.job = None            # id do root.after() agendado
        self.n_desvios = 0
        self.n_retro = 0

        # Estado do que está desenhado na tela.
        self.robo_pos = (0, 0)
        self.trilha = []
        self.destino = None
        self.origem = None
        self.analises_passo = []

        self._criar_widgets()
        self.desenhar()

    # ------------------------------------------------------------ atalhos

    @property
    def simulacao(self):
        return self.reconstrucao.simulacao if self.reconstrucao else None

    @property
    def robo(self):
        return self.simulacao.robo if self.simulacao else None

    # ------------------------------------------------------------- widgets

    def _criar_widgets(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        corpo = tk.Frame(self.root, bg=COR_FUNDO)
        corpo.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        corpo.columnconfigure(0, weight=1)
        corpo.rowconfigure(0, weight=1)

        self.plano = PlanoCartesiano(corpo, self.limite,
                                     ao_redimensionar=self.desenhar,
                                     ao_clicar=self._clique_plano)
        self.plano.grid(row=0, column=0, sticky="nsew")

        self.registro = PainelRegistro(corpo)
        self.registro.grid(row=1, column=0, sticky="ew", pady=(10, 0))

        painel = tk.Frame(corpo, bg=COR_FUNDO, width=240)
        painel.grid(row=0, column=1, rowspan=2, sticky="ns", padx=(12, 0))
        painel.pack_propagate(False)

        self._criar_coordenadas(painel)
        self._criar_botoes(painel)
        self._criar_obstaculos(painel)
        self._criar_informacoes(painel)
        self._criar_legenda(painel)

        self.status = tk.Label(self.root, text="Pronto.", anchor="w", bg=COR_STATUS,
                               font=(FONTE, 9), padx=10, pady=4)
        self.status.grid(row=1, column=0, sticky="ew")

    def _criar_coordenadas(self, painel):
        caixa = tk.Frame(painel, bg=COR_FUNDO, highlightthickness=1,
                         highlightbackground="black")
        caixa.pack(fill="x")
        self.e_xo = ui.campo(caixa, "Xo:", 0, 0)
        self.e_yo = ui.campo(caixa, "Yo:", 0, 2)
        self.e_xd = ui.campo(caixa, "Xd:", 1, 0)
        self.e_yd = ui.campo(caixa, "Yd:", 1, 2)
        # Enter em qualquer campo de coordenada inicia a simulação.
        for entrada in self._campos_coordenadas:
            entrada.bind("<Return>", lambda _evento: self.executar())

    @property
    def _campos_coordenadas(self):
        return (self.e_xo, self.e_yo, self.e_xd, self.e_yd)

    def _criar_botoes(self, painel):
        tk.Button(painel, text="►  Executar", command=self.executar,
                  bg=COR_BOTAO, fg="white", activebackground=COR_BOTAO_ATIVO,
                  activeforeground="white", font=(FONTE, 10, "bold"),
                  relief="flat", bd=0, height=2, cursor="hand2"
                  ).pack(fill="x", pady=(12, 0))
        ui.botao(painel, "■  Parar", self.parar).pack(fill="x", pady=(8, 0))
        ui.botao(painel, "↻  Resetar", self.resetar).pack(fill="x", pady=(8, 0))

    def _criar_obstaculos(self, painel):
        obs = ui.grupo(painel, "Obstáculos", padx=8, pady=4)
        obs.pack(fill="x", pady=(12, 0))
        tk.Label(obs, text="Clique no plano para\nmarcar/desmarcar,\nou informe as coordenadas:",
                 bg=COR_FUNDO, fg=COR_TEXTO_SECUNDARIO, font=(FONTE, 8),
                 justify="left").pack(anchor="w")

        linha = tk.Frame(obs, bg=COR_FUNDO)
        linha.pack(anchor="w", pady=4)
        self.e_ox = ui.campo(linha, "X:", 0, 0, largura=3, pad=2)
        self.e_oy = ui.campo(linha, "Y:", 0, 2, largura=3, pad=2)
        # Enter nos campos X/Y adiciona o obstáculo.
        for entrada in (self.e_ox, self.e_oy):
            entrada.bind("<Return>", lambda _evento: self.adicionar_obstaculo())

        self._linha_de_botoes(obs, ("+ Adicionar", self.adicionar_obstaculo),
                              ("- Remover", self.remover_obstaculo))
        ui.botao(obs, "Limpar todos os obstáculos", self.limpar_obstaculos, 9
                 ).pack(fill="x", pady=(8, 0))
        ui.botao(obs, "Exemplo: taça (loop)", self.carregar_exemplo, 9
                 ).pack(fill="x", pady=(4, 4))
        self._linha_de_botoes(obs, ("Importar", self.importar_obstaculos),
                              ("Exportar", self.exportar_obstaculos), pady=(4, 2))

    def _linha_de_botoes(self, pai, esquerda, direita, pady=0):
        """Dois botões lado a lado, ocupando a largura toda."""
        linha = tk.Frame(pai, bg=COR_FUNDO)
        linha.pack(fill="x", pady=pady)
        linha.columnconfigure((0, 1), weight=1)
        ui.botao(linha, esquerda[0], esquerda[1], 9).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ui.botao(linha, direita[0], direita[1], 9).grid(row=0, column=1, sticky="ew")

    def _criar_informacoes(self, painel):
        info = ui.grupo(painel, "Informações do Robô", padx=8, pady=6)
        info.pack(fill="x", pady=(12, 0))
        info.columnconfigure(1, weight=1)
        self.v_origem, self.v_destino = tk.StringVar(), tk.StringVar()
        for i, (rotulo, var) in enumerate((("Posição de origem:", self.v_origem),
                                           ("Posição de destino:", self.v_destino))):
            tk.Label(info, text=rotulo, bg=COR_FUNDO, font=(FONTE, 8)
                     ).grid(row=i, column=0, sticky="w", pady=4)
            tk.Entry(info, textvariable=var, width=9, state="readonly",
                     readonlybackground="#e5e7eb", relief="flat"
                     ).grid(row=i, column=1, sticky="ew", padx=(6, 0))

    def _criar_legenda(self, painel):
        leg = ui.grupo(painel, "Legenda", padx=8, pady=6)
        leg.pack(fill="x", pady=(12, 0))
        itens = (("quadrado", COR_ROBO, "Robô"),
                 ("ponto", "black", "Célula disponível"),
                 ("ponto_g", COR_RASTRO, "Rastro percorrido"),
                 ("quadrado", COR_OBSTACULO, "Obstáculo"),
                 ("anel", COR_LIDA_LIVRE, "Célula lida: livre"),
                 ("anel", COR_LIDA_BLOQUEADA, "Célula lida: bloqueada"))
        for i, (forma, cor, rotulo) in enumerate(itens):
            ui.icone(leg, forma, cor).grid(row=i, column=0, pady=4, padx=(0, 8))
            tk.Label(leg, text=rotulo, bg=COR_FUNDO, font=(FONTE, 9)
                     ).grid(row=i, column=1, sticky="w")

    # ------------------------------------------------------------- utilidades

    def desenhar(self):
        self.plano.desenhar(self.ambiente, self.trilha, self.analises_passo,
                            self.destino, self.robo_pos, LE)

    def _msg(self, texto):
        """Atualiza a barra de status."""
        self.status.config(text=texto)

    def _log(self, texto, etiqueta=None):
        self.registro.escrever(texto, etiqueta)

    def _ler_xy(self, ex, ey):
        """Lê um par de coordenadas dos campos. Retorna None se inválido."""
        try:
            x, y = int(ex.get()), int(ey.get())
        except ValueError:
            messagebox.showwarning("Dados inválidos", "Informe X e Y como números inteiros.")
            return None
        if not self.ambiente.posicao_valida((x, y)):
            messagebox.showwarning("Fora do plano",
                                   f"Use valores entre -{self.limite} e {self.limite}.")
            return None
        return x, y

    # ------------------------------------------------------------- obstáculos

    def _clique_plano(self, posicao):
        """Clique no plano: marca/desmarca obstáculo na célula."""
        # Não altera o ambiente durante a execução (mudaria a simulação no meio).
        if self.executando:
            return
        if not self.ambiente.posicao_valida(posicao) or posicao in (self.robo_pos, self.destino):
            return
        self.ambiente.alternar_obstaculo(posicao)
        self.desenhar()

    def adicionar_obstaculo(self):
        p = self._ler_xy(self.e_ox, self.e_oy)
        if p is None:
            return
        if p in (self.robo_pos, self.destino):
            messagebox.showwarning("Posição ocupada", "O robô ou o destino está nessa célula.")
            return
        self.ambiente.adicionar_obstaculo(p)
        self.desenhar()

    def remover_obstaculo(self):
        p = self._ler_xy(self.e_ox, self.e_oy)
        if p is not None:
            self.ambiente.remover_obstaculo(p)
            self.desenhar()

    def limpar_obstaculos(self):
        self.ambiente.obstaculos.clear()
        self.desenhar()
        self._msg("Obstáculos removidos.")

    def carregar_exemplo(self):
        """Carrega o cenário da taça (beco sem saída)."""
        if self.executando:
            return
        exemplo = cenarios.EXEMPLO_TACA
        self.ambiente.substituir_obstaculos(exemplo["obstaculos"])
        valores = (*exemplo["origem"], *exemplo["destino"])
        for entrada, valor in zip(self._campos_coordenadas, valores):
            ui.preencher(entrada, valor)
        self.robo_pos = self.origem = exemplo["origem"]
        self.destino = exemplo["destino"]
        self.trilha = []
        self.analises_passo = []
        self.registro.limpar()
        self.desenhar()
        self._msg("Exemplo carregado. Clique em Executar.")

    def exportar_obstaculos(self):
        caminho = filedialog.asksaveasfilename(title="Exportar obstáculos",
                                               defaultextension=".json", filetypes=FILTRO_JSON)
        if not caminho:
            return
        try:
            total = cenarios.salvar_obstaculos(caminho, self.ambiente.obstaculos, self.limite)
        except OSError as erro:
            messagebox.showerror("Erro ao exportar", f"Não foi possível salvar o arquivo.\n{erro}")
            return
        self._msg(f"{total} obstáculo(s) exportado(s).")
        messagebox.showinfo("Exportação concluída", "Os obstáculos foram exportados com sucesso.")

    def importar_obstaculos(self):
        """Importa um JSON validado e SUBSTITUI os obstáculos atuais."""
        caminho = filedialog.askopenfilename(title="Importar obstáculos", filetypes=FILTRO_JSON)
        if not caminho:
            return
        try:
            novos = cenarios.carregar_obstaculos(caminho, self.limite)
        except cenarios.ErroCenario as erro:
            messagebox.showerror(erro.titulo, erro.mensagem)
            return

        conflito = novos & self._posicoes_reservadas()
        if conflito:
            messagebox.showerror(
                "Posição ocupada",
                "O arquivo contém obstáculo sobre uma origem, destino ou posição do robô: "
                + ", ".join(map(str, sorted(conflito))))
            return

        self.ambiente.substituir_obstaculos(novos)
        self.desenhar()
        self._msg(f"{len(novos)} obstáculo(s) importado(s).")
        messagebox.showinfo("Importação concluída",
                            f"{len(novos)} obstáculo(s) importado(s).\n"
                            "A lista anterior foi substituída.")

    def _posicoes_reservadas(self):
        """Origem/destino digitados e posição atual do robô (não podem ter obstáculo)."""
        reservadas = set()
        for ex, ey in ((self.e_xo, self.e_yo), (self.e_xd, self.e_yd)):
            try:
                reservadas.add((int(ex.get()), int(ey.get())))
            except ValueError:
                pass
        if self.destino is not None:
            reservadas.add(self.destino)
            reservadas.add(self.robo_pos)
        return reservadas

    # --------------------------------------------------------------- execução

    def _validar_entrada(self):
        """Lê Xo, Yo, Xd, Yd. Retorna (origem, destino) ou None se inválido."""
        try:
            xo, yo, xd, yd = (int(e.get()) for e in self._campos_coordenadas)
        except ValueError:
            messagebox.showwarning("Dados inválidos",
                                   "Informe Xo, Yo, Xd e Yd como números inteiros.")
            return None
        if any(abs(v) > self.limite for v in (xo, yo, xd, yd)):
            messagebox.showwarning("Fora do plano",
                                   f"Use valores entre -{self.limite} e {self.limite}.")
            return None
        if (xo, yo) in self.ambiente.obstaculos:
            messagebox.showwarning("Obstáculo",
                                   f"A origem ({xo}, {yo}) está sobre um obstáculo.\n"
                                   "Remova o obstáculo dessa célula ou mude a origem.")
            return None
        if (xd, yd) in self.ambiente.obstaculos:
            messagebox.showwarning("Obstáculo",
                                   f"O destino ({xd}, {yd}) está sobre um obstáculo.\n"
                                   "O robô só desvia de obstáculos que estão no caminho; "
                                   "ele não consegue chegar numa célula ocupada.")
            return None
        if (xo, yo) == (xd, yd):
            self._msg("O robô já está no destino.")
            return None
        return (xo, yo), (xd, yd)

    def executar(self):
        """Valida os pontos e inicia a simulação em ciclos."""
        if self.executando:
            return
        entrada = self._validar_entrada()
        if entrada is None:
            return
        origem, destino = entrada

        self.origem, self.destino = origem, destino
        self.robo_pos = origem
        self.trilha = [origem]
        self.v_origem.set(f"({origem[0]}, {origem[1]})")
        self.v_destino.set(f"({destino[0]}, {destino[1]})")

        self.reconstrucao = ReconstrucaoPorCiclos(self.ambiente, origem, destino)
        self.analises_passo = []
        self.n_desvios = 0
        self.n_retro = 0

        self.registro.limpar()
        self._log("Modo: Planejamento normal em loop: ao concluir cada rota, o último "
                  "movimento é subtraído das coordenadas do destino para criar o "
                  "próximo cenário.\n", "info")
        self._log(f"\n===== CICLO 1 | destino atual: {destino} =====\n", "passo")
        self.executando = True
        self._msg("Executando...")
        self.desenhar()
        self._passo()

    def _agendar_passo(self):
        self.job = self.root.after(ATRASO_MS, self._passo)

    def _passo(self):
        """Uma iteração da animação: avança a simulação e atualiza a tela."""
        if self.simulacao.chegou:
            self._fim_de_ciclo()
            return

        resultado = self.simulacao.passo()
        if resultado.tipo == LIMITE_PASSOS:
            self._encerrar("Limite de passos atingido.")
            return

        ideal = resultado.ideal
        self._log(f"\nPASSO {resultado.numero} | posição {resultado.posicao_anterior} → "
                  f"destino {self.destino} | movimento ideal: {ideal} ({NOMES[ideal]})\n",
                  "passo")
        self.analises_passo = resultado.analises
        self.registro.escrever_linhas(formatar_analises(resultado.analises))

        if resultado.tipo == SEM_CAMINHO:
            self._log("\n>> Não existe caminho disponível.\n", "bloq")
            self._encerrar("Não existe caminho disponível. Robô parado.")
            return

        if resultado.tipo in (PRESO, LOOP_INFINITO):
            self._mostrar_preso(resultado)
            return

        self._explicar_decisao(resultado)

        if resultado.tipo == BLOQUEADO:
            self._log("\n>> Movimento bloqueado. Robô parado.\n", "bloq")
            self._encerrar("Movimento bloqueado. Robô parado.")
            return

        robo = self.robo
        movimento = resultado.movimento
        acao = ("Beco sem saída, retrocedendo" if resultado.tipo == RETROCESSO
                else "Movimento")
        self.robo_pos = robo.posicao
        self.trilha = list(robo.historico)
        self._msg(f"Passo {resultado.numero}: {acao} {movimento} - {NOMES[movimento]}"
                  f" → ({robo.x}, {robo.y})")
        self.desenhar()
        self._agendar_passo()

    def _explicar_decisao(self, resultado):
        """Escreve no registro por que o robô avançou, desviou ou recuou."""
        decisao = resultado.decisao
        movimento = decisao["movimento"]
        if decisao["tipo"] == RETROCESSO:
            self.n_retro += 1
            if resultado.retorno_origem:
                self._log("\n>> BECO SEM SAÍDA: retorno único à origem iniciado. "
                          f"Retrocedendo para {decisao['proxima']}.\n", "desvio")
            else:
                self._log("\n>> BECO SEM SAÍDA: retrocedendo pelo caminho percorrido "
                          f"para {decisao['proxima']}.\n", "desvio")
        elif movimento != resultado.ideal:
            self.n_desvios += 1
            self._log(explicar_desvio(self.simulacao.planejador, decisao,
                                      resultado.ideal, resultado.analises), "desvio")
        else:
            self._log(f"\n>> Caminho livre: movimento {movimento} - {NOMES[movimento]}\n",
                      "livre")

    def _mostrar_preso(self, resultado):
        robo = self.robo
        self._log("\n>> ROBÔ PRESO: nenhuma direção disponível e não há mais "
                  "células anteriores para retroceder. Repetindo a análise "
                  f"({resultado.repeticoes}/{LIMITE_REPETICOES}).\n", "bloq")
        self.robo_pos = robo.posicao
        self.trilha = list(robo.historico)
        self._msg(f"Passo {resultado.numero}: robô preso em {robo.posicao}; "
                  f"repetindo a análise ({resultado.repeticoes}/{LIMITE_REPETICOES})")
        self.desenhar()
        if resultado.tipo == LOOP_INFINITO:
            self._log("\n>> LOOP INFINITO: a análise não muda mais; o robô repetiria "
                      "este passo para sempre.\n", "bloq")
            self._encerrar(f"LOOP INFINITO: robô preso em {robo.posicao}.")
            return
        self._agendar_passo()

    def _fim_de_ciclo(self):
        """O robô chegou ao destino do ciclo: consolida e decide o próximo passo."""
        rec = self.reconstrucao
        resultado = rec.concluir_ciclo()
        if resultado.registro:
            self._log(resultado.registro, "info")

        if resultado.status == ERRO:
            self._encerrar(resultado.mensagem)
            return

        if resultado.status == CONCLUIDO:
            # Mostra a rota consolidada, não o último percurso isolado.
            self.destino = rec.destino_inicial
            self.v_destino.set(f"({self.destino[0]}, {self.destino[1]})")
            self.trilha = list(rec.rota_final)
            self.robo_pos = rec.destino_inicial
            self._encerrar(resultado.mensagem)
            return

        # Novo ciclo: robô volta à origem com o novo destino.
        self.destino = rec.destino
        self.v_destino.set(f"({self.destino[0]}, {self.destino[1]})")
        self.robo_pos = rec.origem
        self.trilha = [rec.origem]
        self._log(f"\n===== CICLO {rec.ciclo} | novo destino: {self.destino} =====\n", "passo")
        self.desenhar()
        self._agendar_passo()

    # ---------------------------------------------------------- finalização

    def _resumo(self, titulo):
        """Resumo final no registro: rota consolidada e estatísticas."""
        rec = self.reconstrucao
        self._log(f"\n===== {titulo} =====\n", "passo")
        total = (len(rec.sequencia_final) if rec.sequencia_final
                 else len(self.robo.historico) - 1)
        self._log(f"Movimentos da rota final: {total} | "
                  f"desvios/retrocessos (todos os ciclos): {self.n_desvios}/{self.n_retro}\n",
                  "mov")
        self._log(f"Ciclos concluídos/iniciados: {rec.ciclo}\n")
        self._log("Últimos movimentos armazenados por ciclo: "
                  + (", ".join(map(str, rec.ultimos_movimentos)) or "-") + "\n")
        self._log("Sequência final consolidada (origem → destino): "
                  + (", ".join(map(str, rec.sequencia_final)) or "-") + "\n")
        rota = rec.rota_final or self.robo.historico
        self._log("Rota da sequência final: "
                  + " → ".join(f"({x},{y})" for x, y in rota) + "\n")

    def _encerrar(self, mensagem):
        self.executando = False
        if self.simulacao is not None and self.simulacao.passos > 0:
            self._resumo(mensagem)
        self.job = None
        self.desenhar()
        self._msg(mensagem)

    def parar(self):
        """Botão Parar: cancela o próximo passo agendado."""
        if self.job is not None:
            self.root.after_cancel(self.job)
        if self.executando:
            self._encerrar("Execução interrompida.")

    def resetar(self):
        """Botão Resetar: limpa a execução (mantém os obstáculos)."""
        self.parar()
        self.reconstrucao = None
        self.robo_pos = (0, 0)
        self.trilha = []
        self.destino = None
        self.origem = None
        for entrada in self._campos_coordenadas:
            entrada.delete(0, tk.END)
        self.v_origem.set("")
        self.v_destino.set("")
        self.registro.limpar()
        self.analises_passo = []
        self.desenhar()
        self._msg("Pronto.")


def main():
    janela = tk.Tk()
    InterfaceRobo(janela)
    janela.mainloop()


if __name__ == "__main__":
    main()
