"""Painel de texto que mostra os cálculos (CNAPmax / CNAPa) passo a passo."""

import tkinter as tk

from .tema import (COR_ROBO, COR_TEXTO_SECUNDARIO, FONTE, FONTE_MONO,
                   LINHAS_DESCARTADAS, MAX_LINHAS_REGISTRO)


class PainelRegistro:
    """Caixa de texto somente leitura com rolagem e cores por etiqueta.

    As etiquetas aceitas são as mesmas de nucleo/relatorios.py:
    "passo", "mov", "livre", "bloq", "desvio", "info".
    """

    def __init__(self, pai):
        self.quadro = tk.LabelFrame(pai, text="Cálculos das células (CNAPmax / CNAPa)",
                                    bg=pai["bg"], font=(FONTE, 9, "bold"), padx=6, pady=4)
        self.quadro.columnconfigure(0, weight=1)

        self.texto = tk.Text(self.quadro, height=11, wrap="none", font=(FONTE_MONO, 9),
                             bg="white", relief="solid", bd=1, state="disabled")
        barra = tk.Scrollbar(self.quadro, command=self.texto.yview)
        self.texto.config(yscrollcommand=barra.set)
        self.texto.grid(row=0, column=0, sticky="ew")
        barra.grid(row=0, column=1, sticky="ns")

        negrito = (FONTE_MONO, 9, "bold")
        self.texto.tag_configure("passo", background="#dbeafe", font=negrito)
        self.texto.tag_configure("mov", font=negrito)
        self.texto.tag_configure("livre", foreground="#15803d")
        self.texto.tag_configure("bloq", foreground="#b91c1c")
        self.texto.tag_configure("desvio", foreground=COR_ROBO, font=negrito)
        self.texto.tag_configure("info", foreground=COR_TEXTO_SECUNDARIO)

    def grid(self, **opcoes):
        self.quadro.grid(**opcoes)

    def escrever(self, conteudo, etiqueta=None):
        """Acrescenta texto ao final e rola até ele."""
        self.escrever_linhas([(conteudo, etiqueta)])

    def escrever_linhas(self, linhas):
        """Acrescenta vários pares (texto, etiqueta) de uma vez.

        Otimização: habilita/desabilita o widget e verifica o tamanho uma
        única vez por bloco, em vez de uma vez por linha.
        """
        self.texto.config(state="normal")
        for conteudo, etiqueta in linhas:
            self.texto.insert(tk.END, conteudo, etiqueta)
        # Limita o tamanho para a interface não ficar lenta em execuções longas.
        if int(self.texto.index("end-1c").split(".")[0]) > MAX_LINHAS_REGISTRO:
            self.texto.delete("1.0", f"{LINHAS_DESCARTADAS}.0")
        self.texto.see(tk.END)
        self.texto.config(state="disabled")

    def limpar(self):
        self.texto.config(state="normal")
        self.texto.delete("1.0", tk.END)
        self.texto.config(state="disabled")
