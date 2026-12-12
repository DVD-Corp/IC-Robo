"""Pequenas "fábricas" de widgets com o visual padrão do simulador.

Reaproveite estas funções ao criar novos painéis para manter tudo uniforme.
"""

import tkinter as tk

from .tema import COR_FUNDO, FONTE


def campo(pai, rotulo, linha, coluna, largura=5, pad=8):
    """Rótulo + caixa de texto posicionados com grid. Retorna o Entry."""
    tk.Label(pai, text=rotulo, bg=COR_FUNDO, font=(FONTE, 9)
             ).grid(row=linha, column=coluna, padx=(pad + 2, 2), pady=pad)
    entrada = tk.Entry(pai, width=largura, justify="center", relief="solid", bd=1)
    entrada.grid(row=linha, column=coluna + 1, padx=(0, pad), pady=pad)
    return entrada


def botao(pai, texto, comando, fonte=10):
    """Botão branco com borda (o posicionamento fica a cargo de quem chama)."""
    return tk.Button(pai, text=texto, command=comando, bg="white",
                     activebackground="#f3f4f6", relief="solid", bd=1,
                     font=(FONTE, fonte), pady=6, cursor="hand2")


def grupo(pai, titulo, **opcoes):
    """Moldura com título (LabelFrame) no estilo do painel lateral."""
    return tk.LabelFrame(pai, text=titulo, bg=COR_FUNDO,
                         font=(FONTE, 9, "bold"), **opcoes)


def icone(pai, forma, cor):
    """Ícone 18x18 da legenda: "quadrado", "ponto", "anel" ou ponto grande."""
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


def preencher(entrada, valor):
    """Substitui o texto de um Entry."""
    entrada.delete(0, tk.END)
    entrada.insert(0, str(valor))
