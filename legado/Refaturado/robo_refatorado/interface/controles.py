"""Cria os campos e ações laterais da interface gráfica."""

import tkinter as tk


def criar_controles(pai, executar, parar, resetar, adicionar, remover,
                   limpar, exemplo, importar, exportar):
    caixa = tk.LabelFrame(pai, text="Coordenadas", padx=8, pady=8)
    caixa.pack(fill="x")
    campos = {}
    for linha, (nome, chave, valor) in enumerate(
            (("Xo", "xo", "0"), ("Yo", "yo", "0"),
             ("Xd", "xd", "4"), ("Yd", "yd", "4"))):
        tk.Label(caixa, text=f"{nome}:").grid(row=linha // 2, column=(linha % 2) * 2, sticky="w")
        campo = tk.Entry(caixa, width=9)
        campo.insert(0, valor)
        campo.grid(row=linha // 2, column=(linha % 2) * 2 + 1, padx=4, pady=3)
        campos[chave] = campo
    tk.Button(pai, text="▶  Executar", command=executar).pack(fill="x", pady=(10, 3))
    tk.Button(pai, text="■  Parar", command=parar).pack(fill="x", pady=3)
    tk.Button(pai, text="↻  Resetar", command=resetar).pack(fill="x", pady=3)
    caixa_obstaculos = tk.LabelFrame(pai, text="Obstáculos", padx=6, pady=5)
    caixa_obstaculos.pack(fill="x", pady=(10, 0))
    tk.Label(caixa_obstaculos, text="Clique no plano ou informe X e Y:",
             wraplength=205, justify="left").grid(row=0, column=0, columnspan=4, sticky="w")
    tk.Label(caixa_obstaculos, text="X").grid(row=1, column=0)
    obstaculo_x = tk.Entry(caixa_obstaculos, width=6)
    obstaculo_x.grid(row=1, column=1)
    tk.Label(caixa_obstaculos, text="Y").grid(row=1, column=2)
    obstaculo_y = tk.Entry(caixa_obstaculos, width=6)
    obstaculo_y.grid(row=1, column=3)
    obstaculos = {"x": obstaculo_x, "y": obstaculo_y}
    for texto, acao, linha, coluna in (("+ Adicionar", adicionar, 2, 0),
                                       ("− Remover", remover, 2, 2),
                                       ("Limpar", limpar, 3, 0),
                                       ("Exemplo taça", exemplo, 3, 2),
                                       ("Importar", importar, 4, 0),
                                       ("Exportar", exportar, 4, 2)):
        tk.Button(caixa_obstaculos, text=texto, command=acao).grid(
            row=linha, column=coluna, columnspan=2, sticky="ew", padx=2, pady=2)
    status = tk.StringVar(value="Pronto")
    tk.Label(pai, textvariable=status, wraplength=210, justify="left").pack(fill="x", pady=10)
    return campos, status, obstaculos
