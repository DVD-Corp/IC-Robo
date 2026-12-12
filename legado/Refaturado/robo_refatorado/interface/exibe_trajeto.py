"""Desenho simples do plano, obstáculos, robô e trilha percorrida."""

import math


def exibe_trajeto(canvas, limite, robo, destino, obstaculos, origem=None):
    canvas.delete("all")
    largura = max(1, canvas.winfo_width())
    altura = max(1, canvas.winfo_height())
    if largura <= 1:
        largura = int(float(str(canvas["width"]).removesuffix("c")))
    if altura <= 1:
        altura = int(float(str(canvas["height"]).removesuffix("c")))
    pontos = list(obstaculos)
    if robo:
        pontos.extend(robo.historico)
    pontos.extend(p for p in (destino, origem) if p is not None)
    pontos = pontos or [(0, 0)]
    extensao = max(2, *(abs(valor) for ponto in pontos for valor in ponto)) + 2
    menor_x = menor_y = -extensao
    maior_x = maior_y = extensao
    area = max(1, min(largura, altura) - 44)
    passo = max(0.000001, area / (2 * extensao))

    def centro(posicao):
        x, y = posicao
        return (largura / 2 + x * passo,
                altura / 2 - y * passo)

    def coordenada_mundo(px, py):
        x = round((px - largura / 2) / passo)
        y = round((altura / 2 - py) / passo)
        return x, y

    canvas.coordenada_mundo = coordenada_mundo

    intervalo_x = max(1, math.ceil((maior_x - menor_x) / 40))
    intervalo_y = max(1, math.ceil((maior_y - menor_y) / 40))
    for indice in range(int(menor_x), int(maior_x) + 1, intervalo_x):
        canvas.create_line(*centro((indice, menor_y)), *centro((indice, maior_y)), fill="#d8dee9")
        px, py = centro((indice, 0))
        if 0 <= py <= altura:
            canvas.create_text(px, py + 11, text=str(indice), fill="#475569", font=("Segoe UI", 8))
    for indice in range(int(menor_y), int(maior_y) + 1, intervalo_y):
        canvas.create_line(*centro((menor_x, indice)), *centro((maior_x, indice)), fill="#d8dee9")
        px, py = centro((0, indice))
        if 0 <= px <= largura:
            canvas.create_text(px - 13, py, text=str(indice), fill="#475569", font=("Segoe UI", 8))
    canvas.create_line(*centro((menor_x, 0)), *centro((maior_x, 0)), fill="#94a3b8")
    canvas.create_line(*centro((0, menor_y)), *centro((0, maior_y)), fill="#94a3b8")
    if robo:
        trilha = robo.historico
        for anterior, atual in zip(trilha, trilha[1:]):
            canvas.create_line(*centro(anterior), *centro(atual), fill="#a21caf",
                               width=2, dash=(5, 4), capstyle="round")
        for posicao in trilha:
            x, y = centro(posicao)
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#d9a8e6", outline="")
    for posicao in obstaculos:
        x, y = centro(posicao)
        canvas.create_rectangle(x - 7, y - 7, x + 7, y + 7, fill="#e11d48", outline="")
    if destino:
        x, y = centro(destino)
        canvas.create_oval(x - 7, y - 7, x + 7, y + 7, fill="#22c55e", outline="")
    if robo:
        x, y = centro(robo.posicao)
        canvas.create_oval(x - 8, y - 8, x + 8, y + 8, fill="#a21caf", outline="")
