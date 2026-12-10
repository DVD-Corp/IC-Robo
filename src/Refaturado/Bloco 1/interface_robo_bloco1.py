"""
!Simulador de Robô - Plano Cartesiano (Tkinter)
Usa o algoritmo paraconsistente de robo_paraconsistente.py (mesma pasta).
Execute:  python interface_robo.py
"""

import io
import json
import tkinter as tk
from contextlib import redirect_stdout
from tkinter import filedialog, messagebox

from robo_paraconsistente_bloco1 import (Ambiente, Robo, PlanejadorParaconsistente,
                                  NOMES, MOVIMENTOS, LE, distancia, ordem_direita,
                                  VOLTAR_POR_CELULAS_USADAS, LIMITE_REPETICOES)

# Cenário de estudo: "taça" aberta para baixo. O robô começa dentro dela e o destino
# fica atrás da parede de cima. Com o erro proposital ele entra em LOOP.
EXEMPLO_TACA = {
    "origem": (0, 0),
    "destino": (0, 6),
    "obstaculos": ([(x, 3) for x in range(-3, 4)]
                   + [(-3, y) for y in range(-1, 3)]
                   + [(3, y) for y in range(-1, 3)]),
}


class PlanejadorGUI(PlanejadorParaconsistente):
    """Mesmo planejador do algoritmo; só guarda as análises para a interface mostrar."""

    def __init__(self, *args, **kwargs):
        """Inicializa os atributos e estruturas necessários para a classe.
        
        Uso: Usada no próprio arquivo nas linhas 31.
        """
        super().__init__(*args, **kwargs)
        self.analises = []

    def mostrar_analise(self, analise):
        """Exibe os dados da análise de uma direção no terminal.
        
        Uso: Usada no próprio arquivo nas linhas 36.
        """
        self.analises.append(analise)
        super().mostrar_analise(analise)

# aparência
COR_FUNDO = "#eef1f5"
COR_CANVAS = "#fafafa"
COR_GRADE = "#e3e6eb"
COR_ROBO = "#a21caf"
COR_RASTRO = "#d9a8e6"
COR_OBSTACULO = "#e11d48"
COR_BOTAO = "#2f6fed"
COR_STATUS = "#dfe3ea"

LIMITE = 10        # plano de -10 a +10 em X e Y
ATRASO_MS = 150    # tempo entre os passos do robô
MAX_PASSOS = 2000  # segurança contra laços infinitos


class InterfaceRobo:
    """Monta e controla a interface gráfica do simulador de robô.
    
    Uso: Usada no próprio arquivo nas linhas 632.
    """
    def __init__(self, root: tk.Tk):
        """Inicializa os atributos e estruturas necessários para a classe.
        
        Uso: Usada no próprio arquivo nas linhas 31.
        """
        self.root = root
        root.title("Simulador de Robô - Plano Cartesiano")
        root.geometry("1260x880")
        root.minsize(900, 600)
        root.configure(bg=COR_FUNDO)

        self.limite = LIMITE
        self.ambiente = Ambiente(limite=LIMITE)
        self.robo = None
        self.planejador = None
        self.passos = 0
        self.analises_passo = []
        self.n_desvios = 0
        self.n_retro = 0
        self.repeticoes = 0
        self.seq_mov = []
        self.job = None
        self.executando = False
        self.robo_pos = (0, 0)
        self.trilha: list[tuple[int, int]] = []
        self.destino = None
        self.destino_inicial = None
        self.origem = None
        # Guarda o último movimento de cada ciclo. Ao final, a lista será
        # invertida para reconstruir o trajeto contínuo da origem ao destino inicial.
        self.ultimos_movimentos_loops = []
        # Destinos já consolidados como parte do trecho final da rota.
        # Eles não podem ser reutilizados como células intermediárias nos
        # ciclos seguintes, pois isso inverteria o sentido da reconstrução.
        self.destinos_consolidados = set()
        self.sequencia_final = []
        self.rota_final = []
        self._geo = (0, 0, 1)  # (ox, oy, tamanho da célula)

        self._criar_widgets()
        self.desenhar()

    # widgets
    def _criar_widgets(self):
        """Cria os painéis, campos, botões, canvas e demais componentes da interface.
        
        Uso: Usada no próprio arquivo nas linhas 78.
        """
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        corpo = tk.Frame(self.root, bg=COR_FUNDO)
        corpo.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        corpo.columnconfigure(0, weight=1)
        corpo.rowconfigure(0, weight=1)

        # --- canvas (plano cartesiano)
        self.canvas = tk.Canvas(corpo, bg=COR_CANVAS, highlightthickness=1,
                                highlightbackground="black")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda e: self.desenhar())
        self.canvas.bind("<Button-1>", self._clique_canvas)

        # --- painel com os cálculos das células (CNAPmax / CNAPa)
        calc = tk.LabelFrame(corpo, text="Cálculos das células (CNAPmax / CNAPa)",
                             bg=COR_FUNDO, font=("Segoe UI", 9, "bold"), padx=6, pady=4)
        calc.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        calc.columnconfigure(0, weight=1)
        self.log = tk.Text(calc, height=11, wrap="none", font=("Consolas", 9),
                           bg="white", relief="solid", bd=1, state="disabled")
        sb = tk.Scrollbar(calc, command=self.log.yview)
        self.log.config(yscrollcommand=sb.set)
        self.log.grid(row=0, column=0, sticky="ew")
        sb.grid(row=0, column=1, sticky="ns")
        self.log.tag_configure("passo", background="#dbeafe", font=("Consolas", 9, "bold"))
        self.log.tag_configure("mov", font=("Consolas", 9, "bold"))
        self.log.tag_configure("livre", foreground="#15803d")
        self.log.tag_configure("bloq", foreground="#b91c1c")
        self.log.tag_configure("desvio", foreground=COR_ROBO, font=("Consolas", 9, "bold"))
        self.log.tag_configure("info", foreground="#6b7280")

        # painel lateral
        painel = tk.Frame(corpo, bg=COR_FUNDO, width=240)
        painel.grid(row=0, column=1, rowspan=2, sticky="ns", padx=(12, 0))
        painel.pack_propagate(False)

        # coordenadas
        caixa = tk.Frame(painel, bg=COR_FUNDO, highlightthickness=1,
                         highlightbackground="black")
        caixa.pack(fill="x")
        self.e_xo = self._campo(caixa, "Xo:", 0, 0)
        self.e_yo = self._campo(caixa, "Yo:", 0, 2)
        self.e_xd = self._campo(caixa, "Xd:", 1, 0)
        self.e_yd = self._campo(caixa, "Yd:", 1, 2)

        # Enter nos campos de coordenadas inicia a simulação.
        for campo in (self.e_xo, self.e_yo, self.e_xd, self.e_yd):
            campo.bind("<Return>", lambda evento: self.executar())

        # botões
        tk.Button(painel, text="►  Executar", command=self.executar,
                  bg=COR_BOTAO, fg="white", activebackground="#2559c4",
                  activeforeground="white", font=("Segoe UI", 10, "bold"),
                  relief="flat", bd=0, height=2, cursor="hand2"
                  ).pack(fill="x", pady=(12, 0))
        self._botao(painel, "■  Parar", self.parar).pack(fill="x", pady=(8, 0))
        self._botao(painel, "↻  Resetar", self.resetar).pack(fill="x", pady=(8, 0))

        # obstáculos
        obs = tk.LabelFrame(painel, text="Obstáculos", bg=COR_FUNDO,
                            font=("Segoe UI", 9, "bold"), padx=8, pady=4)
        obs.pack(fill="x", pady=(12, 0))
        tk.Label(obs, text="Clique no plano para\nmarcar/desmarcar,\nou informe as coordenadas:",
                 bg=COR_FUNDO, fg="#6b7280", font=("Segoe UI", 8),
                 justify="left").pack(anchor="w")
        linha = tk.Frame(obs, bg=COR_FUNDO)
        linha.pack(anchor="w", pady=4)
        self.e_ox = self._campo(linha, "X:", 0, 0, largura=3, pad=2)
        self.e_oy = self._campo(linha, "Y:", 0, 2, largura=3, pad=2)

        # Enter nos campos X/Y adiciona o obstáculo informado.
        for campo in (self.e_ox, self.e_oy):
            campo.bind("<Return>", lambda evento: self.adicionar_obstaculo())

        bts = tk.Frame(obs, bg=COR_FUNDO)
        bts.pack(fill="x")
        bts.columnconfigure((0, 1), weight=1)
        self._botao(bts, "+ Adicionar", self.adicionar_obstaculo, 9).grid(
            row=0, column=0, sticky="ew", padx=(0, 4))
        self._botao(bts, "- Remover", self.remover_obstaculo, 9).grid(
            row=0, column=1, sticky="ew")
        self._botao(obs, "Limpar todos os obstáculos", self.limpar_obstaculos, 9
                    ).pack(fill="x", pady=(8, 0))
        self._botao(obs, "Exemplo: taça (loop)", self.carregar_exemplo, 9
                    ).pack(fill="x", pady=(4, 4))

        # IMPORTAÇÃO E EXPORTAÇÃO DE OBSTÁCULOS
        # Esta seção fica isolada para facilitar futuras alterações nesse recurso.
        io_obs = tk.Frame(obs, bg=COR_FUNDO)
        io_obs.pack(fill="x", pady=(4, 2))
        io_obs.columnconfigure((0, 1), weight=1)
        self._botao(io_obs, "Importar", self.importar_obstaculos, 9).grid(
            row=0, column=0, sticky="ew", padx=(0, 4))
        self._botao(io_obs, "Exportar", self.exportar_obstaculos, 9).grid(
            row=0, column=1, sticky="ew")

        # informações do robô
        info = tk.LabelFrame(painel, text="Informações do Robô", bg=COR_FUNDO,
                             font=("Segoe UI", 9, "bold"), padx=8, pady=6)
        info.pack(fill="x", pady=(12, 0))
        info.columnconfigure(1, weight=1)
        self.v_origem, self.v_destino = tk.StringVar(), tk.StringVar()
        for i, (txt, var) in enumerate((("Posição de origem:", self.v_origem),
                                        ("Posição de destino:", self.v_destino))):
            tk.Label(info, text=txt, bg=COR_FUNDO, font=("Segoe UI", 8)
                     ).grid(row=i, column=0, sticky="w", pady=4)
            tk.Entry(info, textvariable=var, width=9, state="readonly",
                     readonlybackground="#e5e7eb", relief="flat"
                     ).grid(row=i, column=1, sticky="ew", padx=(6, 0))

        # legenda
        leg = tk.LabelFrame(painel, text="Legenda", bg=COR_FUNDO,
                            font=("Segoe UI", 9, "bold"), padx=8, pady=6)
        leg.pack(fill="x", pady=(12, 0))
        for i, (forma, cor, txt) in enumerate((
                ("quadrado", COR_ROBO, "Robô"),
                ("ponto", "black", "Célula disponível"),
                ("ponto_g", COR_RASTRO, "Rastro percorrido"),
                ("quadrado", COR_OBSTACULO, "Obstáculo"),
                ("anel", "#16a34a", "Célula lida: livre"),
                ("anel", "#b91c1c", "Célula lida: bloqueada"))):
            self._icone(leg, forma, cor).grid(row=i, column=0, pady=4, padx=(0, 8))
            tk.Label(leg, text=txt, bg=COR_FUNDO, font=("Segoe UI", 9)
                     ).grid(row=i, column=1, sticky="w")

        # barra de status
        self.status = tk.Label(self.root, text="Pronto.", anchor="w", bg=COR_STATUS,
                               font=("Segoe UI", 9), padx=10, pady=4)
        self.status.grid(row=1, column=0, sticky="ew")

    def _campo(self, pai, rotulo, linha, coluna, largura=5, pad=8):
        """Cria um campo de entrada com seu rótulo e posicionamento na janela.
        
        Uso: Usada no próprio arquivo nas linhas 125, 126, 127, 128, 148, 149.
        """
        tk.Label(pai, text=rotulo, bg=COR_FUNDO, font=("Segoe UI", 9)
                 ).grid(row=linha, column=coluna, padx=(pad + 2, 2), pady=pad)
        e = tk.Entry(pai, width=largura, justify="center", relief="solid", bd=1)
        e.grid(row=linha, column=coluna + 1, padx=(0, pad), pady=pad)
        return e

    def _botao(self, pai, texto, comando, fonte=10):
        """Cria um botão padronizado e associa sua ação.
        
        Uso: Usada no próprio arquivo nas linhas 136, 137, 153, 155, 157, 159.
        """
        return tk.Button(pai, text=texto, command=comando, bg="white",
                         activebackground="#f3f4f6", relief="solid", bd=1,
                         font=("Segoe UI", fonte), pady=6, cursor="hand2")

    def _icone(self, pai, forma, cor):
        """Desenha um pequeno ícone decorativo ou funcional no canvas indicado.
        
        Uso: Usada no próprio arquivo nas linhas 187.
        """
        c = tk.Canvas(pai, width=18, height=18, bg=COR_FUNDO, highlightthickness=0)
        if forma == "quadrado":
            c.create_rectangle(1, 1, 17, 17, fill=cor, outline=cor)
        elif forma == "ponto":
            c.create_oval(7, 7, 11, 11, fill=cor, outline=cor)
        elif forma == "anel":
            c.create_oval(3, 3, 15, 15, outline=cor, width=2)
        else:
            c.create_oval(5, 5, 13, 13, fill=cor, outline=cor)
        return c

    # log dos cálculos
    def _log(self, texto, tag=None):
        """Acrescenta uma mensagem ao painel de registro, aplicando a categoria visual informada.
        
        Uso: Usada no próprio arquivo nas linhas 247, 449, 468, 480, 487, 497, 508, 512, 514, 521, 591, 592 e em outras chamadas..
        """
        self.log.config(state="normal")
        self.log.insert(tk.END, texto, tag)
        if int(self.log.index("end-1c").split(".")[0]) > 4000:   # limita o tamanho
            self.log.delete("1.0", "1000.0")
        self.log.see(tk.END)
        self.log.config(state="disabled")

    def _log_limpar(self):
        """Limpa o conteúdo do painel de registro.
        
        Uso: Usada no próprio arquivo nas linhas 393, 445, 621.
        """
        self.log.config(state="normal")
        self.log.delete("1.0", tk.END)
        self.log.config(state="disabled")

    def _log_bloco(self, texto):
        """Escreve a saída do algoritmo colorindo as linhas principais."""
        for linha in texto.splitlines(True):
            if linha.startswith("Movimento "):
                tag = "mov"
            elif linha.startswith("Situação: LIVRE"):
                tag = "livre"
            elif linha.startswith("Situação: BLOQUEADA"):
                tag = "bloq"
            elif linha.startswith("Nenhuma direção livre"):
                tag = "desvio"
            else:
                tag = None
            self._log(linha, tag)

    # desenho
    def _para_tela(self, x, y):
        """Converte coordenadas cartesianas em coordenadas de pixels do canvas.
        
        Uso: Usada no próprio arquivo nas linhas 278, 285, 290, 297, 309, 325, 329.
        """
        ox, oy, cs = self._geo
        return ox + x * cs, oy - y * cs

    def desenhar(self):
        """Redesenha grade, células, rastro, obstáculos, análises, destino e robô.
        
        Uso: Usada no próprio arquivo nas linhas 79, 95, 343, 365, 371, 375, 394, 452, 495, 542, 603, 623.
        """
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 20 or h < 20:
            return
        L = self.limite
        cs = min(w, h) / (2 * L + 1 + 4)   # +4: margem para eixos e rótulos
        ox, oy = w / 2, h / 2              # plano sempre centralizado
        self._geo = (ox, oy, cs)
        meia = (L + 0.5) * cs

        # linhas da grade (bordas das células)
        for i in range(-L, L + 2):
            p = (i - 0.5) * cs
            c.create_line(ox + p, oy - meia, ox + p, oy + meia, fill=COR_GRADE)
            c.create_line(ox - meia, oy + p, ox + meia, oy + p, fill=COR_GRADE)

        # bolinhas no centro das células disponíveis
        r = max(1.6, cs * 0.07)
        for x in range(-L, L + 1):
            for y in range(-L, L + 1):
                if (x, y) in self.ambiente.obstaculos:
                    continue
                px, py = self._para_tela(x, y)
                c.create_oval(px - r, py - r, px + r, py + r, fill="black", outline="")

        # rastro (percurso): linha ligando as posições + pontos
        if len(self.trilha) > 1:
            pts = []
            for x, y in self.trilha:
                pts.extend(self._para_tela(x, y))
            c.create_line(*pts, fill=COR_RASTRO, width=max(2, cs * 0.12),
                          capstyle=tk.ROUND, joinstyle=tk.ROUND)
        rr = cs * 0.17
        for x, y in self.trilha:
            px, py = self._para_tela(x, y)
            c.create_oval(px - rr, py - rr, px + rr, py + rr,
                          fill=COR_RASTRO, outline="")

        # obstáculos
        m = cs * 0.08
        for x, y in self.ambiente.obstaculos:
            px, py = self._para_tela(x, y)
            c.create_rectangle(px - cs / 2 + m, py - cs / 2 + m,
                               px + cs / 2 - m, py + cs / 2 - m,
                               fill=COR_OBSTACULO, outline="")

        # células lidas no último passo (verde = livre, vermelho = bloqueada)
        if self.analises_passo:
            ra = cs * 0.30
            for a in self.analises_passo:
                for pos, ev in zip(a["coordenadas"], a["evidencias"]):
                    if not self.ambiente.posicao_valida(pos):
                        continue
                    px, py = self._para_tela(*pos)
                    cor = "#b91c1c" if ev >= LE else "#16a34a"
                    c.create_oval(px - ra, py - ra, px + ra, py + ra,
                                  outline=cor, width=2)

        # eixos
        ext = (L + 1.4) * cs
        c.create_line(ox - ext, oy, ox + ext, oy, width=2, arrow=tk.BOTH,
                      arrowshape=(10, 12, 4))
        c.create_line(ox, oy + ext, ox, oy - ext, width=2, arrow=tk.BOTH,
                      arrowshape=(10, 12, 4))
        c.create_text(ox + ext + cs * 0.6, oy, text="X", font=("Segoe UI", 11, "bold"))
        c.create_text(ox, oy - ext - cs * 0.6, text="Y", font=("Segoe UI", 11, "bold"))

        # destino (contorno) e robô
        if self.destino is not None:
            dx, dy = self._para_tela(*self.destino)
            c.create_rectangle(dx - cs / 2 + m, dy - cs / 2 + m,
                               dx + cs / 2 - m, dy + cs / 2 - m,
                               outline=COR_ROBO, dash=(3, 2), width=2)
        rx, ry = self._para_tela(*self.robo_pos)
        s = cs * 0.28
        c.create_rectangle(rx - s, ry - s, rx + s, ry + s, fill=COR_ROBO, outline="")

    # obstáculos
    def _clique_canvas(self, ev):
        """Converte o clique no canvas em coordenada e alterna um obstáculo nessa célula.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        ox, oy, cs = self._geo
        x, y = round((ev.x - ox) / cs), round((oy - ev.y) / cs)
        if abs(x) > self.limite or abs(y) > self.limite or (x, y) in (self.robo_pos, self.destino):
            return
        if (x, y) in self.ambiente.obstaculos:
            self.ambiente.obstaculos.discard((x, y))
        else:
            self.ambiente.adicionar_obstaculo((x, y))
        self.desenhar()

    def _ler_xy(self, ex, ey):
        """Lê e valida um par de coordenadas dos campos da interface.
        
        Uso: Usada no próprio arquivo nas linhas 358, 368.
        """
        try:
            x, y = int(ex.get()), int(ey.get())
        except ValueError:
            messagebox.showwarning("Dados inválidos", "Informe X e Y como números inteiros.")
            return None
        if abs(x) > self.limite or abs(y) > self.limite:
            messagebox.showwarning("Fora do plano",
                                   f"Use valores entre -{self.limite} e {self.limite}.")
            return None
        return x, y

    def adicionar_obstaculo(self):
        """Adiciona ao ambiente o obstáculo informado nos campos da interface.
        
        Uso: Usada no próprio arquivo nas linhas 342, 364, 384.
        """
        p = self._ler_xy(self.e_ox, self.e_oy)
        if p is None:
            return
        if p in (self.robo_pos, self.destino):
            messagebox.showwarning("Posição ocupada", "O robô ou o destino está nessa célula.")
            return
        self.ambiente.adicionar_obstaculo(p)
        self.desenhar()

    def remover_obstaculo(self):
        """Remove do ambiente o obstáculo indicado nos campos da interface.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        p = self._ler_xy(self.e_ox, self.e_oy)
        if p is not None:
            self.ambiente.obstaculos.discard(p)
            self.desenhar()

    def limpar_obstaculos(self):
        """Remove todos os obstáculos físicos configurados no ambiente.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        self.ambiente.obstaculos.clear()
        self.desenhar()
        self._msg("Obstáculos removidos.")

    def carregar_exemplo(self):
        """Carrega o cenário da taça (beco sem saída) para estudar o erro."""
        if self.executando:
            return
        self.ambiente.obstaculos.clear()
        for p in EXEMPLO_TACA["obstaculos"]:
            self.ambiente.adicionar_obstaculo(p)
        for e, v in zip((self.e_xo, self.e_yo, self.e_xd, self.e_yd),
                        (*EXEMPLO_TACA["origem"], *EXEMPLO_TACA["destino"])):
            e.delete(0, tk.END)
            e.insert(0, str(v))
        self.robo_pos = EXEMPLO_TACA["origem"]
        self.origem = EXEMPLO_TACA["origem"]
        self.destino = EXEMPLO_TACA["destino"]
        self.trilha = []
        self.analises_passo = []
        self._log_limpar()
        self.desenhar()
        self._msg("Exemplo carregado. Clique em Executar.")

    # IMPORTAÇÃO E EXPORTAÇÃO DE OBSTÁCULOS
    # O arquivo JSON contém somente os obstáculos físicos do ambiente.
    # Obstáculos temporários do percurso do robô não são exportados.

    def exportar_obstaculos(self):
        """Salva os obstáculos físicos atuais em um arquivo JSON."""
        caminho = filedialog.asksaveasfilename(
            title="Exportar obstáculos",
            defaultextension=".json",
            filetypes=[("Arquivo JSON", "*.json"), ("Todos os arquivos", "*.*")]
        )
        if not caminho:
            return

        dados = {
            "limite": self.limite,
            "obstaculos": [list(p) for p in sorted(self.ambiente.obstaculos)]
        }
        try:
            with open(caminho, "w", encoding="utf-8") as arquivo:
                json.dump(dados, arquivo, ensure_ascii=False, indent=4)
            self._msg(f"{len(dados['obstaculos'])} obstáculo(s) exportado(s).")
            messagebox.showinfo("Exportação concluída",
                                "Os obstáculos foram exportados com sucesso.")
        except OSError as erro:
            messagebox.showerror("Erro ao exportar",
                                 f"Não foi possível salvar o arquivo.\\n{erro}")

    def importar_obstaculos(self):
        """Importa um JSON validado e substitui os obstáculos físicos atuais."""
        caminho = filedialog.askopenfilename(
            title="Importar obstáculos",
            filetypes=[("Arquivo JSON", "*.json"), ("Todos os arquivos", "*.*")]
        )
        if not caminho:
            return

        try:
            with open(caminho, "r", encoding="utf-8") as arquivo:
                dados = json.load(arquivo)
        except (OSError, json.JSONDecodeError) as erro:
            messagebox.showerror("Erro ao importar",
                                 f"Não foi possível ler o arquivo JSON.\\n{erro}")
            return

        # Valida todo o conteúdo antes de substituir os obstáculos atuais.
        if not isinstance(dados, dict) or not isinstance(dados.get("obstaculos"), list):
            messagebox.showerror("Arquivo inválido",
                                 "O JSON deve conter uma lista chamada 'obstaculos'.")
            return

        novos_obstaculos = set()
        for item in dados["obstaculos"]:
            if (not isinstance(item, (list, tuple)) or len(item) != 2
                    or any(type(valor) is not int for valor in item)):
                messagebox.showerror(
                    "Arquivo inválido",
                    "Cada obstáculo deve possuir duas coordenadas inteiras: [x, y]."
                )
                return
            x, y = item
            if abs(x) > self.limite or abs(y) > self.limite:
                messagebox.showerror(
                    "Coordenada inválida",
                    f"A posição ({x}, {y}) está fora do plano de -{self.limite} a {self.limite}."
                )
                return
            posicao = (x, y)
            if posicao in novos_obstaculos:
                messagebox.showerror(
                    "Arquivo inválido",
                    f"A posição {posicao} está repetida no arquivo."
                )
                return
            novos_obstaculos.add(posicao)

        # Evita importar obstáculos sobre as coordenadas atualmente preenchidas.
        posicoes_reservadas = set()
        for ex, ey in ((self.e_xo, self.e_yo), (self.e_xd, self.e_yd)):
            try:
                posicoes_reservadas.add((int(ex.get()), int(ey.get())))
            except ValueError:
                pass
        if self.destino is not None:
            posicoes_reservadas.add(self.destino)
            posicoes_reservadas.add(self.robo_pos)

        conflito = novos_obstaculos.intersection(posicoes_reservadas)
        if conflito:
            messagebox.showerror(
                "Posição ocupada",
                "O arquivo contém obstáculo sobre uma origem, destino ou posição do robô: "
                + ", ".join(map(str, sorted(conflito)))
            )
            return

        self.ambiente.obstaculos.clear()
        for posicao in novos_obstaculos:
            self.ambiente.adicionar_obstaculo(posicao)
        self.desenhar()
        self._msg(f"{len(novos_obstaculos)} obstáculo(s) importado(s).")
        messagebox.showinfo(
            "Importação concluída",
            f"{len(novos_obstaculos)} obstáculo(s) importado(s).\\n"
            "A lista anterior foi substituída."
        )

    # execução
    def executar(self):
        """Valida os pontos e inicia a simulação de Xo/Yo até Xd/Yd.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        if self.executando:
            return
        try:
            xo, yo, xd, yd = (int(e.get()) for e in
                              (self.e_xo, self.e_yo, self.e_xd, self.e_yd))
        except ValueError:
            messagebox.showwarning("Dados inválidos",
                                   "Informe Xo, Yo, Xd e Yd como números inteiros.")
            return
        if any(abs(v) > self.limite for v in (xo, yo, xd, yd)):
            messagebox.showwarning("Fora do plano",
                                   f"Use valores entre -{self.limite} e {self.limite}.")
            return
        if (xo, yo) in self.ambiente.obstaculos:
            messagebox.showwarning("Obstáculo",
                                   f"A origem ({xo}, {yo}) está sobre um obstáculo.\n"
                                   "Remova o obstáculo dessa célula ou mude a origem.")
            return
        if (xd, yd) in self.ambiente.obstaculos:
            messagebox.showwarning("Obstáculo",
                                   f"O destino ({xd}, {yd}) está sobre um obstáculo.\n"
                                   "O robô só desvia de obstáculos que estão no caminho; "
                                   "ele não consegue chegar numa célula ocupada.")
            return

        if (xo, yo) == (xd, yd):
            self._msg("O robô já está no destino.")
            return

        # A execução começa na origem (Xo, Yo) e termina no destino (Xd, Yd).
        self.origem = (xo, yo)
        self.destino = (xd, yd)
        self.destino_inicial = self.destino
        self.ultimos_movimentos_loops = []
        self.destinos_consolidados = set()
        self.sequencia_final = []
        self.rota_final = []
        self.robo_pos = self.origem
        self.trilha = [self.origem]
        self.v_origem.set(f"({xo}, {yo})")
        self.v_destino.set(f"({xd}, {yd})")

        self.robo = Robo(xo, yo)
        self.planejador = PlanejadorGUI(self.ambiente, self.destino)
        self.planejador.bloqueios_ciclo = set(self.destinos_consolidados)
        self.ambiente.evidencias.clear()
        self.ambiente.evidencias[self.origem] = 0.0
        self.passos = 0
        self.analises_passo = []
        self.n_desvios = 0
        self.n_retro = 0
        self.repeticoes = 0
        self.seq_mov = []  # sequência total de todos os ciclos
        self.seq_mov_ciclo = []  # movimentos apenas do ciclo atual
        self.ciclo = 1
        self._log_limpar()
        modo = ("Planejamento normal em loop: ao concluir cada rota, o último movimento "
                "é subtraído das coordenadas do destino para criar o próximo cenário.")
        self._log(f"Modo: {modo}\n", "info")
        self._log(f"\n===== CICLO {self.ciclo} | destino atual: {self.destino} =====\n", "passo")
        self.executando = True
        self._msg("Executando...")
        self.desenhar()
        self._passo()

    def _passo(self):
        """Executa uma iteração da simulação, registra a decisão e agenda o próximo passo.
        
        Uso: Usada no próprio arquivo nas linhas 453.
        """
        robo = self.robo
        if robo.posicao == self.destino:
            # Ao concluir o cenário, usa somente o último movimento deste ciclo.
            # O planejamento seguinte continua sendo NORMAL, partindo da origem.
            robo.obstaculos_temporarios.clear()
            if not self.seq_mov_ciclo:
                self._encerrar("Ciclo concluído sem movimento registrado.")
                return

            # Usa a última aresta do caminho ativo, e não o último comando
            # bruto do histórico (que também contém movimentos de retrocesso).
            # Assim, o deslocamento corresponde comprovadamente à entrada
            # efetiva no destino deste ciclo.
            if len(robo.caminho) < 2 or robo.caminho[-1] != self.destino:
                self._encerrar(
                    "Ciclo concluído sem predecessor válido no caminho ativo; "
                    "não é possível atualizar o destino com segurança.")
                return

            predecessor = robo.caminho[-2]
            dx = self.destino[0] - predecessor[0]
            dy = self.destino[1] - predecessor[1]
            ultimo_movimento = next(
                (numero for numero, deslocamento in MOVIMENTOS.items()
                 if deslocamento == (dx, dy)), None)
            if ultimo_movimento is None:
                self._encerrar(
                    "A última aresta do caminho não corresponde a um movimento válido.")
                return

            # Cada ciclo contribui com a última aresta do caminho consolidado.
            self.ultimos_movimentos_loops.append(ultimo_movimento)
            self.destinos_consolidados.add(self.destino)
            novo_destino = predecessor
            self._log(
                f"\n>> CICLO {self.ciclo} concluído. Último movimento: "
                f"{ultimo_movimento} ({NOMES[ultimo_movimento]}), deslocamento ({dx}, {dy}).\n"
                f"   Atualização do destino: {self.destino} - ({dx}, {dy}) = {novo_destino}.\n",
                "info")

            # O loop termina quando a subtração alcança a origem.
            if novo_destino == self.origem:
                # Como cada atualização subtraiu o último deslocamento do destino,
                # a rota da origem ao destino inicial é formada pelos movimentos
                # armazenados em ordem inversa (do ciclo mais recente ao primeiro).
                self.sequencia_final = list(reversed(self.ultimos_movimentos_loops))
                posicao = self.origem
                self.rota_final = [posicao]
                for movimento_final in self.sequencia_final:
                    dx_final, dy_final = MOVIMENTOS[movimento_final]
                    posicao = (posicao[0] + dx_final, posicao[1] + dy_final)
                    self.rota_final.append(posicao)

                # Confere se os movimentos armazenados recompõem o destino
                # informado inicialmente antes de apresentar a rota como final.
                if posicao != self.destino_inicial:
                    self._encerrar(
                        "Loop encerrado, mas a sequência armazenada não recompôs "
                        "o destino inicial. Verifique os movimentos dos ciclos.")
                    return

                # Validação física e topológica da rota reconstruída: ela não pode
                # atravessar obstáculos nem repetir células já consolidadas.
                colisoes = set(self.rota_final[1:]).intersection(
                    self.ambiente.obstaculos)
                if colisoes:
                    self._encerrar(
                        "Rota reconstruída inválida: contém obstáculo(s) físico(s) "
                        f"nas posições {sorted(colisoes)}.")
                    return

                if len(self.rota_final) != len(set(self.rota_final)):
                    self._encerrar(
                        "Rota reconstruída inválida: contém posições repetidas.")
                    return

                # Mantém a visualização no resultado consolidado, não no último
                # percurso isolado usado apenas para calcular o próximo destino.
                self.destino = self.destino_inicial
                self.v_destino.set(
                    f"({self.destino_inicial[0]}, {self.destino_inicial[1]})")
                self.trilha = list(self.rota_final)
                self.robo_pos = self.destino_inicial
                self._encerrar(
                    f"Loop concluído: {self.ciclo} ciclos. Sequência final consolidada.")
                return

            # Proteções: não iniciar cenário inválido nem repetir indefinidamente.
            if novo_destino in self.destinos_consolidados:
                self._encerrar(
                    f"Reconstrução interrompida: o próximo destino {novo_destino} "
                    "já pertence ao trecho final consolidado. Isso indica repetição "
                    "de célula e impediria a progressão da rota.")
                return

            if (not self.ambiente.posicao_valida(novo_destino)
                    or novo_destino in self.ambiente.obstaculos
                    or self.ciclo >= MAX_PASSOS):
                self._encerrar(
                    f"Loop interrompido: próximo destino {novo_destino} é inválido ou o limite de ciclos foi atingido.")
                return

            self.ciclo += 1
            self.destino = novo_destino
            self.v_destino.set(f"({novo_destino[0]}, {novo_destino[1]})")
            self.robo = Robo(*self.origem)
            self.planejador = PlanejadorGUI(self.ambiente, self.destino)
            self.planejador.bloqueios_ciclo = set(self.destinos_consolidados)
            self.ambiente.evidencias.clear()
            self.ambiente.evidencias[self.origem] = 0.0
            self.robo_pos = self.origem
            self.trilha = [self.origem]
            self.passos = 0
            self.repeticoes = 0
            self.seq_mov_ciclo = []
            self._log(f"\n===== CICLO {self.ciclo} | novo destino: {self.destino} =====\n", "passo")
            self.desenhar()
            self.job = self.root.after(ATRASO_MS, self._passo)
            return
        if self.passos >= MAX_PASSOS:
            self._encerrar("Limite de passos atingido.")
            return
        self.passos += 1

        ideal = self.planejador.movimento_ideal(robo.posicao)
        self._log(f"\nPASSO {self.passos} | posição {robo.posicao} → destino {self.destino}"
                  f" | movimento ideal: {ideal} ({NOMES[ideal]})\n", "passo")

        # o algoritmo imprime os cálculos de cada direção; mostramos no painel
        self.planejador.analises = []
        buf = io.StringIO()
        with redirect_stdout(buf):
            decisao = self.planejador.escolher_proximo_movimento(robo)
        self.analises_passo = list(self.planejador.analises)
        self._log_bloco(buf.getvalue())

        if decisao is None:
            self._log("\n>> Não existe caminho disponível.\n", "bloq")
            self._encerrar("Não existe caminho disponível. Robô parado.")
            return

        if decisao["tipo"] == "preso":
            # Só repete a análise se não houver mais nenhuma célula no caminho
            # para usar como possibilidade de retrocesso.
            self.repeticoes += 1
            self._log("\n>> ROBÔ PRESO: nenhuma direção disponível e não há mais "
                      "células anteriores para retroceder. Repetindo a análise "
                      f"({self.repeticoes}/"
                      f"{LIMITE_REPETICOES}).\n", "bloq")
            self.robo_pos = robo.posicao
            self.trilha = list(robo.historico)
            self._msg(f"Passo {self.passos}: robô preso em {robo.posicao}; "
                      f"repetindo a análise ({self.repeticoes}/{LIMITE_REPETICOES})")
            self.desenhar()
            if self.repeticoes >= LIMITE_REPETICOES:
                self._log("\n>> LOOP INFINITO: a análise não muda mais; o robô repetiria "
                          "este passo para sempre.\n", "bloq")
                self._encerrar(f"LOOP INFINITO: robô preso em {robo.posicao}.")
                return
            self.job = self.root.after(ATRASO_MS, self._passo)
            return
        self.repeticoes = 0

        movimento = decisao["movimento"]
        if decisao["tipo"] == "retrocesso":
            self.n_retro += 1
            if self.planejador.retorno_origem_em_andamento:
                self._log("\n>> BECO SEM SAÍDA: retorno único à origem iniciado. "
                          f"Retrocedendo para {decisao['proxima']}.\n", "desvio")
            else:
                self._log("\n>> BECO SEM SAÍDA: retrocedendo pelo caminho percorrido "
                          f"para {decisao['proxima']}.\n", "desvio")
        elif movimento != ideal:
            self.n_desvios += 1
            self._log(self._explicar_desvio(decisao, ideal), "desvio")
        else:
            self._log(f"\n>> Caminho livre: movimento {movimento} - {NOMES[movimento]}\n",
                      "livre")

        # Guarda a posição atual antes de movimentar.
        posicao_anterior = robo.posicao

        if not robo.mover(movimento, self.ambiente):
            self._log("\n>> Movimento bloqueado. Robô parado.\n", "bloq")
            self._encerrar("Movimento bloqueado. Robô parado.")
            return

        # A posição que o robô deixou fica temporariamente bloqueada.
        robo.obstaculos_temporarios.add(posicao_anterior)

        self.seq_mov.append(movimento)
        self.seq_mov_ciclo.append(movimento)

        if decisao["tipo"] == "retrocesso":
            robo.caminho.pop()
            acao = "Beco sem saída, retrocedendo"
        else:
            robo.caminho.append(robo.posicao)
            robo.visitados.add(robo.posicao)
            acao = "Movimento"

        self.robo_pos = robo.posicao
        self.trilha = list(robo.historico)
        self._msg(f"Passo {self.passos}: {acao} {movimento} - {NOMES[movimento]}"
                  f" → ({robo.x}, {robo.y})")
        self.desenhar()
        self.job = self.root.after(ATRASO_MS, self._passo)

    def _classificar(self, pos, ev):
        """Classifica o resultado de uma análise para apresentação no painel.
        
        Uso: Usada no próprio arquivo nas linhas 562.
        """
        if pos in self.ambiente.obstaculos:
            return "obstáculo"
        if not self.ambiente.posicao_valida(pos):
            return "borda do mapa"
        if ev >= 1.0:
            return "já visitada"
        return "livre"

    def _explicar_desvio(self, decisao, ideal):
        """Texto que mostra COMO e POR QUE o robô desviou."""
        nc = self.planejador.nc
        analises = list(self.planejador.analises)
        ref = next((a for a in analises if a["movimento"] == ideal), None)
        L = [f"\n>> DESVIO (janela NC = {nc})"]
        if ref:
            L.append(f"   1) Direção ideal {ideal} ({NOMES[ideal]}) está BLOQUEADA:")
            cel = "   ".join(f"{p}={e:.1f} [{self._classificar(p, e)}]"
                             for p, e in zip(ref["coordenadas"], ref["evidencias"]))
            L.append(f"      {cel}")
            L.append(f"      CNAPmax = {ref['maior']:.2f} ≥ LE ({LE})  →  bloqueada")
        livres = sorted(
            (a for a in analises if a["livre"]),
            key=lambda a: (a["resultante"], distancia(a["proxima"], self.destino),
                           ordem_direita(a["movimento"], ideal)))
        L.append("   2) Alternativas livres (CNAPa menor = mais livre):")
        for a in livres:
            L.append(f"      movimento {a['movimento']} ({NOMES[a['movimento']]}): "
                     f"próxima célula {a['proxima']}, CNAPa = {a['resultante']:.2f}, "
                     f"distância ao destino = {distancia(a['proxima'], self.destino):.2f}")
        if len(livres) == 1:
            motivo = "era a única direção livre"
        elif livres[0]["resultante"] != livres[1]["resultante"]:
            motivo = "tem a menor evidência resultante (CNAPa)"
        elif (distancia(livres[0]["proxima"], self.destino)
              != distancia(livres[1]["proxima"], self.destino)):
            motivo = "empate no CNAPa; é a que deixa o robô mais perto do destino"
        else:
            motivo = "empate no CNAPa e na distância; a DIREITA é testada primeiro"
        L.append(f"   3) Escolhido: movimento {decisao['movimento']} "
                 f"({NOMES[decisao['movimento']]}) → {decisao['proxima']}")
        L.append(f"      Motivo: {motivo}.")
        return "\n".join(L) + "\n"

    def _resumo(self, titulo):
        """Exibe o resumo final da execução e a sequência de comandos registrada.
        
        Uso: Usada no próprio arquivo nas linhas 601.
        """
        r = self.robo
        self._log(f"\n===== {titulo} =====\n", "passo")
        total_movimentos = (len(self.sequencia_final) if self.sequencia_final
                            else len(r.historico) - 1)
        self._log(f"Movimentos da rota final: {total_movimentos} | "
                  f"desvios/retrocessos do último ciclo: {self.n_desvios}/{self.n_retro}\n", "mov")
        # A sequência final contém o último movimento de CADA ciclo,
        # reorganizado em ordem inversa para formar um único trajeto contínuo.
        self._log(f"Ciclos concluídos/iniciados: {getattr(self, 'ciclo', 1)}\n")
        self._log("Últimos movimentos armazenados por ciclo: "
                  + (", ".join(map(str, self.ultimos_movimentos_loops)) or "-") + "\n")
        self._log("Sequência final consolidada (origem → destino): "
                  + (", ".join(map(str, self.sequencia_final)) or "-") + "\n")
        rota_exibida = self.rota_final if self.rota_final else r.historico
        self._log("Rota da sequência final: " + " → ".join(
            f"({x},{y})" for x, y in rota_exibida) + "\n")

    def _encerrar(self, mensagem):
        """Interrompe a simulação e atualiza o estado visual e textual da interface.
        
        Uso: Usada no próprio arquivo nas linhas 460, 463, 481, 499, 522, 610.
        """
        self.executando = False
        if self.robo is not None and self.passos > 0:
            self._resumo(mensagem)
        self.job = None
        self.desenhar()
        self._msg(mensagem)

    def parar(self):
        """Finaliza a execução do robô, exibindo a mensagem de parada.
        
        Uso: Usada no próprio arquivo nas linhas 613.
        """
        if self.job is not None:
            self.root.after_cancel(self.job)
        if self.executando:
            self._encerrar("Execução interrompida.")

    def resetar(self):
        """Reinicializa o simulador e os dados da execução para um novo percurso.
        
        Uso: Ponto de entrada ou método chamado por outros componentes do mesmo arquivo.
        """
        self.parar()
        self.robo_pos = (0, 0)
        self.trilha = []
        self.destino = None
        self.destino_inicial = None
        self.origem = None
        self.ultimos_movimentos_loops = []
        self.sequencia_final = []
        self.rota_final = []
        for e in (self.e_xo, self.e_yo, self.e_xd, self.e_yd):
            e.delete(0, tk.END)
        self.v_origem.set("")
        self.v_destino.set("")
        self._log_limpar()
        self.analises_passo = []
        self.desenhar()
        self._msg("Pronto.")

    def _msg(self, texto):
        """Atualiza a mensagem de status exibida na interface.
        
        Uso: Usada no próprio arquivo nas linhas 376, 395, 425, 451, 493, 540, 604, 624.
        """
        self.status.config(text=texto)


if __name__ == "__main__":
    janela = tk.Tk()
    InterfaceRobo(janela)
    janela.mainloop()