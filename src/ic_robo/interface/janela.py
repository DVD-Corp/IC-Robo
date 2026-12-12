"""Janela principal do simulador (Tkinter).

Responsabilidades desta classe (apenas APRESENTAÇÃO):
  * montar o painel lateral (coordenadas, botões, obstáculos, legenda);
  * repassar cada clique/botão para a SessaoSimulacao;
  * mostrar o que a sessão devolve (registro, status, avisos);
  * redesenhar o PlanoCartesiano e agendar o próximo passo (ATRASO_MS).

A lógica de controle (validação, passos, ciclos, resumo) fica em
ic_robo/sessao.py e é a MESMA usada pela versão web (web/ponte.py).
"""

import tkinter as tk
from tkinter import filedialog, messagebox

from ..nucleo import cenarios
from ..nucleo.configuracao import LE, LIMITE_PLANO
from ..sessao import Aviso, SessaoSimulacao
from . import componentes as ui
from .painel_registro import PainelRegistro
from .plano_cartesiano import PlanoCartesiano
from .tema import (ATRASO_MS, COR_BOTAO, COR_BOTAO_ATIVO, COR_FUNDO,
                   COR_LIDA_BLOQUEADA, COR_LIDA_LIVRE, COR_OBSTACULO,
                   COR_RASTRO, COR_ROBO, COR_STATUS, COR_TEXTO_SECUNDARIO, FONTE)

FILTRO_JSON = [("Arquivo JSON", "*.json"), ("Todos os arquivos", "*.*")]


class InterfaceRobo:
    """Monta a janela e liga os widgets à SessaoSimulacao."""

    def __init__(self, root: tk.Tk, limite=LIMITE_PLANO):
        self.root = root
        root.title("Simulador de Robô - Plano Cartesiano")
        root.geometry("1260x880")
        root.minsize(900, 600)
        root.configure(bg=COR_FUNDO)

        self.limite = limite
        self.sessao = SessaoSimulacao(limite)
        self.job = None  # id do root.after() agendado

        self._criar_widgets()
        self.desenhar()

    # ------------------------------------------------------------ atalhos
    # Mantidos para quem já usava estes atributos (ex.: testes).

    @property
    def ambiente(self):
        return self.sessao.ambiente

    @property
    def trilha(self):
        return self.sessao.trilha

    @property
    def robo_pos(self):
        return self.sessao.robo_pos

    @property
    def executando(self):
        return self.sessao.executando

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

    # ------------------------------------------------------------- exibição

    def desenhar(self):
        s = self.sessao
        self.plano.desenhar(s.ambiente, s.trilha, s.analises_passo, s.destino, s.robo_pos, LE)

    def _msg(self, texto):
        """Atualiza a barra de status."""
        self.status.config(text=texto)

    def _aplicar(self, atualizacao):
        """Mostra uma Atualizacao da sessão e agenda o próximo passo, se houver."""
        if atualizacao.limpar_registro:
            self.registro.limpar()
        if atualizacao.linhas:
            self.registro.escrever_linhas(atualizacao.linhas)
        self.v_origem.set(self.sessao.rotulo_origem)
        self.v_destino.set(self.sessao.rotulo_destino)
        self.desenhar()
        if atualizacao.status is not None:
            self._msg(atualizacao.status)
        self.job = (self.root.after(ATRASO_MS, self._passo)
                    if atualizacao.continuar else None)

    @staticmethod
    def _avisar(aviso):
        messagebox.showwarning(aviso.titulo, aviso.mensagem)

    def _ler_xy(self, ex, ey):
        try:
            return self.sessao.ler_coordenada(ex.get(), ey.get())
        except Aviso as aviso:
            self._avisar(aviso)
            return None

    # ------------------------------------------------------------- obstáculos

    def _clique_plano(self, posicao):
        """Clique no plano: marca/desmarca obstáculo na célula."""
        if self.sessao.alternar_obstaculo(posicao):
            self.desenhar()

    def adicionar_obstaculo(self):
        p = self._ler_xy(self.e_ox, self.e_oy)
        if p is None:
            return
        try:
            self.sessao.adicionar_obstaculo(p)
        except Aviso as aviso:
            self._avisar(aviso)
            return
        self.desenhar()

    def remover_obstaculo(self):
        p = self._ler_xy(self.e_ox, self.e_oy)
        if p is not None:
            self.sessao.remover_obstaculo(p)
            self.desenhar()

    def limpar_obstaculos(self):
        self._aplicar(self.sessao.limpar_obstaculos())

    def carregar_exemplo(self):
        """Carrega o cenário da taça (beco sem saída)."""
        exemplo = self.sessao.carregar_exemplo()
        if exemplo is None:
            return
        valores = (*exemplo["origem"], *exemplo["destino"])
        for entrada, valor in zip(self._campos_coordenadas, valores):
            ui.preencher(entrada, valor)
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
            atualizacao = self.sessao.substituir_obstaculos(novos, self._posicoes_digitadas())
        except (cenarios.ErroCenario, Aviso) as erro:
            messagebox.showerror(erro.titulo, erro.mensagem)
            return
        self._aplicar(atualizacao)
        messagebox.showinfo("Importação concluída",
                            f"{len(novos)} obstáculo(s) importado(s).\n"
                            "A lista anterior foi substituída.")

    def _posicoes_digitadas(self):
        """Origem e destino digitados nos campos (ignora campos inválidos)."""
        posicoes = []
        for ex, ey in ((self.e_xo, self.e_yo), (self.e_xd, self.e_yd)):
            try:
                posicoes.append((int(ex.get()), int(ey.get())))
            except ValueError:
                pass
        return posicoes

    # --------------------------------------------------------------- execução

    def executar(self):
        """Botão Executar: valida os pontos e inicia a simulação em ciclos."""
        try:
            atualizacao = self.sessao.iniciar(*(e.get() for e in self._campos_coordenadas))
        except Aviso as aviso:
            self._avisar(aviso)
            return
        if atualizacao.continuar:
            # Primeiro passo imediato, como na versão original.
            self._aplicar_sem_agendar(atualizacao)
            self._passo()
        else:
            self._aplicar(atualizacao)

    def _aplicar_sem_agendar(self, atualizacao):
        atualizacao.continuar = False
        self._aplicar(atualizacao)

    def _passo(self):
        """Uma iteração da animação."""
        self._aplicar(self.sessao.passo())

    def parar(self):
        """Botão Parar: cancela o próximo passo agendado."""
        if self.job is not None:
            self.root.after_cancel(self.job)
            self.job = None
        self._aplicar(self.sessao.parar())

    def resetar(self):
        """Botão Resetar: limpa a execução (mantém os obstáculos)."""
        if self.job is not None:
            self.root.after_cancel(self.job)
            self.job = None
        for entrada in self._campos_coordenadas:
            entrada.delete(0, tk.END)
        self._aplicar(self.sessao.resetar())


def main():
    janela = tk.Tk()
    InterfaceRobo(janela)
    janela.mainloop()


if __name__ == "__main__":
    main()
