"""Janela principal e coordenação da simulação gráfica."""

import tkinter as tk
import json
from tkinter import filedialog, messagebox

from ..robo.ambiente import Ambiente
from ..robo.planejador import PlanejadorParaconsistente
from ..robo.robo import Robo
from ..robo.movimentos import NOMES, distancia
from .controles import criar_controles
from .exibe_trajeto import exibe_trajeto
from .registro_movimentos import RegistroMovimentos


class JanelaPrincipal:
    def __init__(self, raiz):
        self.raiz = raiz
        raiz.title("Simulador de Robô - Plano Cartesiano")
        raiz.geometry("1260x880")
        raiz.minsize(900, 600)
        raiz.configure(bg="#eef1f5")
        self.ambiente = Ambiente()
        self.robo = None
        self.destino = None
        self.origem = None
        self.executando = False
        self.passo_atual = 0
        self.limite_passos = 2000
        self.registro_externo = RegistroMovimentos()
        corpo = tk.Frame(raiz, bg="#eef1f5")
        corpo.pack(fill="both", expand=True, padx=12, pady=12)
        corpo.rowconfigure(0, weight=1)
        corpo.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(corpo, bg="#fafafa", highlightthickness=1,
                                highlightbackground="black")
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Configure>", lambda _: self.desenhar())
        self.canvas.bind("<Button-1>", self.alternar_obstaculo)
        painel = tk.Frame(corpo, bg="#eef1f5", width=240)
        painel.grid(row=0, column=1, sticky="ns", padx=(12, 0))
        painel.grid_propagate(False)
        self.campos, self.status, self.campos_obstaculo = criar_controles(
            painel, self.executar, self.parar, self.resetar,
            self.adicionar_obstaculo, self.remover_obstaculo,
            self.limpar_obstaculos, self.carregar_exemplo,
            self.importar_obstaculos, self.exportar_obstaculos)
        quadro_log = tk.LabelFrame(corpo, text="Registro da simulação", padx=5, pady=4)
        quadro_log.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.registro = tk.Text(quadro_log, height=8, wrap="word", state="disabled")
        self.registro.tag_configure("secao", foreground="#334155", font=("Segoe UI", 9, "bold"),
                                    background="#e2e8f0", spacing1=5, spacing3=4)
        self.registro.tag_configure("livre", foreground="#15803d", font=("Consolas", 9, "bold"))
        self.registro.tag_configure("bloqueada", foreground="#b91c1c", font=("Consolas", 9, "bold"))
        self.registro.tag_configure("movimento", foreground="#1d4ed8", font=("Consolas", 9, "bold"))
        self.registro.tag_configure("info", foreground="#475569")
        barra = tk.Scrollbar(quadro_log, command=self.registro.yview)
        self.registro.configure(yscrollcommand=barra.set)
        self.registro.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        self.informacao = tk.StringVar(value="Origem: —    Destino: —")
        tk.Label(painel, textvariable=self.informacao, wraplength=210).pack(fill="x", pady=5)
        self.desenhar()

    def registrar(self, texto, categoria=None):
        self.registro.configure(state="normal")
        self.registro.insert("end", texto + "\n", categoria or ())
        self.registro.see("end")
        self.registro.configure(state="disabled")

    def obter_coordenada_obstaculo(self):
        try:
            return (int(self.campos_obstaculo["x"].get()),
                    int(self.campos_obstaculo["y"].get()))
        except ValueError:
            messagebox.showerror("Coordenadas inválidas", "Informe X e Y inteiros para o obstáculo.")
            return None

    def adicionar_obstaculo(self):
        posicao = self.obter_coordenada_obstaculo()
        if posicao is None:
            return
        if posicao in (self.origem, self.destino):
            messagebox.showwarning("Posição ocupada", "Origem e destino não podem receber obstáculos.")
            return
        self.ambiente.adicionar_obstaculo(posicao)
        self.registrar(f"Obstáculo físico adicionado em {posicao}.")
        self.desenhar()

    def remover_obstaculo(self):
        posicao = self.obter_coordenada_obstaculo()
        if posicao is not None:
            self.ambiente.obstaculos.discard(posicao)
            self.registrar(f"Obstáculo removido de {posicao}.")
            self.desenhar()

    def limpar_obstaculos(self):
        self.ambiente.obstaculos.clear()
        self.registrar("Todos os obstáculos foram removidos.")
        self.desenhar()

    def carregar_exemplo(self):
        self.ambiente.obstaculos = ({(x, 3) for x in range(-3, 4)} |
                                    {(-3, y) for y in range(-1, 3)} |
                                    {(3, y) for y in range(-1, 3)})
        for chave, valor in (("xo", "0"), ("yo", "0"), ("xd", "0"), ("yd", "6")):
            campo = self.campos[chave]
            campo.delete(0, "end")
            campo.insert(0, valor)
        self.origem, self.destino = (0, 0), (0, 6)
        self.registrar("Cenário exemplo 'taça' carregado.")
        self.desenhar()

    def exportar_obstaculos(self):
        caminho = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if caminho:
            with open(caminho, "w", encoding="utf-8") as arquivo:
                json.dump({"obstaculos": [list(p) for p in sorted(self.ambiente.obstaculos)]}, arquivo, indent=2)
            self.registrar(f"Obstáculos exportados para {caminho}.")

    def importar_obstaculos(self):
        caminho = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not caminho:
            return
        try:
            with open(caminho, encoding="utf-8") as arquivo:
                dados = json.load(arquivo)
            novos = {tuple(p) for p in dados["obstaculos"]
                     if isinstance(p, list) and len(p) == 2 and all(type(v) is int for v in p)}
            if len(novos) != len(dados["obstaculos"]):
                raise ValueError("Lista de obstáculos inválida.")
            if novos.intersection(p for p in (self.origem, self.destino) if p is not None):
                raise ValueError("Há obstáculo na origem ou no destino.")
        except (OSError, ValueError, KeyError, TypeError) as erro:
            messagebox.showerror("Falha ao importar", str(erro))
            return
        self.ambiente.obstaculos = novos
        self.registrar(f"{len(novos)} obstáculos importados.")
        self.desenhar()

    def executar(self):
        try:
            self.origem = (int(self.campos["xo"].get()), int(self.campos["yo"].get()))
            self.destino = (int(self.campos["xd"].get()), int(self.campos["yd"].get()))
        except ValueError:
            messagebox.showerror("Coordenadas inválidas", "Informe coordenadas inteiras.")
            return
        self.robo = Robo(*self.origem)
        self.informacao.set(f"Origem: {self.origem}    Destino: {self.destino}")
        self.registrar(f"Início da rota {self.origem} → {self.destino}.")
        self.registro_externo.registrar("inicio_rota", origem=self.origem,
                                        destino=self.destino,
                                        obstaculos=sorted(self.ambiente.obstaculos))
        self.planejador = PlanejadorParaconsistente(self.ambiente, self.destino)
        self.passo_atual = 0
        self.executando = True
        self.status.set(f"Executando de {self.origem} até {self.destino}.")
        self._executar_passo()

    def _executar_passo(self):
        if not self.executando:
            return
        if self.robo.posicao == self.destino:
            self.executando = False
            self.status.set(f"Destino alcançado em {len(self.robo.historico) - 1} movimentos.")
            self.registrar(f"Destino alcançado em {len(self.robo.historico) - 1} movimentos.")
            self.registro_externo.registrar("fim_rota", resultado="destino_alcancado",
                                            movimentos=len(self.robo.historico) - 1,
                                            historico=self.robo.historico,
                                            visitados=sorted(self.robo.visitados))
            self.registrar("Rota: " + " → ".join(map(str, self.robo.historico)))
            self.desenhar()
            return
        if self.passo_atual >= self.limite_passos:
            self.executando = False
            self.status.set(f"Interrompido após {self.limite_passos} iterações de segurança.")
            return
        decisao = self.planejador.escolher_proximo_movimento(self.robo)
        self.registrar(f"────────────── PASSO {self.passo_atual + 1} | posição {self.robo.posicao} ──────────────",
                       "secao")
        for analise in self.planejador.analises:
            situacao = "LIVRE" if analise["livre"] else "BLOQUEADA"
            categoria = "livre" if analise["livre"] else "bloqueada"
            self.registrar(
                f"Movimento {analise['movimento']} ({NOMES[analise['movimento']]}): "
                f"células={analise['coordenadas']}; evidências={analise['evidencias']}; "
                f"CNAPmax={analise['maior']:.3f}; CNAPa={analise['resultante']:.3f}; {situacao}.",
                categoria)
            self.registro_externo.registrar("analise_direcao", passo=self.passo_atual + 1,
                                            analise=analise)
        if not decisao or decisao.get("tipo") == "preso":
            self.executando = False
            self.status.set("Robô sem movimento disponível.")
            self.registro_externo.registrar("sem_movimento", posicao=self.robo.posicao,
                                            decisao=decisao)
            return
        anterior = self.robo.posicao
        if not self.robo.mover(decisao["movimento"], self.ambiente):
            self.executando = False
            self.status.set("Movimento bloqueado pelo ambiente.")
            return
        self.robo.obstaculos_temporarios.add(anterior)
        if decisao["tipo"] == "retrocesso":
            self.robo.caminho.pop()
        else:
            self.robo.caminho.append(self.robo.posicao)
            self.robo.visitados.add(self.robo.posicao)
        self.passo_atual += 1
        self.registrar(f"Passo {self.passo_atual}: {anterior} → {self.robo.posicao}; "
                       f"tipo={decisao['tipo']}, movimento={decisao['movimento']}.", "movimento")
        if decisao["tipo"] == "retrocesso":
            self.registrar(f"Retrocesso: beco sem saída; retorno para {self.robo.posicao} pelo caminho ativo.")
            self.registro_externo.registrar("retrocesso", passo=self.passo_atual,
                                            posicao=self.robo.posicao,
                                            caminho=list(self.robo.caminho))
        elif decisao["movimento"] != self.planejador.movimento_ideal(anterior):
            self.registrar(self.explicar_desvio(decisao, anterior))
        self.registro_externo.registrar("movimento", passo=self.passo_atual,
                                        origem=anterior, destino=self.robo.posicao,
                                        movimento=decisao["movimento"],
                                        tipo=decisao["tipo"], decisao=decisao,
                                        visitados=sorted(self.robo.visitados),
                                        caminho=list(self.robo.caminho),
                                        obstaculos_temporarios=sorted(self.robo.obstaculos_temporarios))
        self.desenhar()
        self.raiz.after(150, self._executar_passo)

    def desenhar(self):
        exibe_trajeto(self.canvas, None, self.robo, self.destino,
                      self.ambiente.obstaculos, self.origem)

    def explicar_desvio(self, decisao, posicao_anterior):
        ideal = self.planejador.movimento_ideal(posicao_anterior)
        bloqueada = next((a for a in self.planejador.analises
                          if a["movimento"] == ideal), None)
        livre = sorted((a for a in self.planejador.analises if a["livre"]),
                       key=lambda a: (a["resultante"], distancia(a["proxima"], self.destino)))
        if not livre:
            return "Desvio sem alternativa livre registrada."
        melhor = livre[0]
        detalhe = (f"Desvio: ideal={ideal}; escolhido={decisao['movimento']} "
                   f"({NOMES[decisao['movimento']]}) com CNAPa={melhor['resultante']:.3f}.")
        if bloqueada:
            detalhe += f" Ideal bloqueada: evidências {bloqueada['evidencias']}, CNAPmax={bloqueada['maior']:.3f}."
        return detalhe

    def alternar_obstaculo(self, evento=None):
        if evento is None:
            return
        conversor = getattr(self.canvas, "coordenada_mundo", None)
        if conversor is None:
            return
        posicao = conversor(evento.x, evento.y)
        if posicao in (self.origem, self.destino) or (self.robo and posicao == self.robo.posicao):
            return
        if posicao in self.ambiente.obstaculos:
            self.ambiente.obstaculos.remove(posicao)
        else:
            if posicao in (self.origem, self.destino) or (self.robo and posicao == self.robo.posicao):
                return
            self.ambiente.adicionar_obstaculo(posicao)
        self.registrar(f"Obstáculos atualizados pela seleção no plano: {posicao}.")
        self.desenhar()

    def parar(self):
        self.executando = False
        self.status.set("Simulação pausada.")
        if self.robo:
            self.registrar(f"Execução interrompida em {self.robo.posicao}; "
                           f"movimentos={len(self.robo.historico) - 1}.")
            self.registro_externo.registrar("fim_rota", resultado="interrompida",
                                            posicao=self.robo.posicao,
                                            historico=self.robo.historico)

    def resetar(self):
        self.parar()
        self.robo = None
        self.destino = None
        self.origem = None
        self.ambiente = Ambiente()
        self.informacao.set("Origem: —    Destino: —")
        self.status.set("Pronto.")
        self.desenhar()
