"""Desenho do plano cartesiano (grade, obstáculos, rastro, robô) no Canvas."""

import tkinter as tk

from .tema import (COR_CANVAS, COR_GRADE, COR_LIDA_BLOQUEADA, COR_LIDA_LIVRE,
                   COR_OBSTACULO, COR_RASTRO, COR_ROBO, FONTE)


class PlanoCartesiano:
    """Canvas que sabe desenhar o estado da simulação.

    Não guarda estado da simulação: recebe tudo em `desenhar(...)`. Assim
    qualquer tela (ou um futuro modo "replay") pode reutilizá-lo.
    """

    def __init__(self, pai, limite, ao_redimensionar=None, ao_clicar=None):
        self.limite = limite
        self.canvas = tk.Canvas(pai, bg=COR_CANVAS, highlightthickness=1,
                                highlightbackground="black")
        # Geometria atual: (centro x, centro y, tamanho da célula em pixels).
        self._geo = (0, 0, 1)

        if ao_redimensionar:
            self.canvas.bind("<Configure>", lambda _evento: ao_redimensionar())
        if ao_clicar:
            self.canvas.bind("<Button-1>",
                             lambda evento: ao_clicar(self.para_plano(evento.x, evento.y)))

    def grid(self, **opcoes):
        self.canvas.grid(**opcoes)

    # ------------------------------------------------------------ conversões

    def para_tela(self, x, y):
        """Coordenada do plano -> pixel (o eixo Y da tela cresce para baixo)."""
        ox, oy, cs = self._geo
        return ox + x * cs, oy - y * cs

    def para_plano(self, px, py):
        """Pixel -> célula (x, y) mais próxima."""
        ox, oy, cs = self._geo
        return round((px - ox) / cs), round((oy - py) / cs)

    # ---------------------------------------------------------------- desenho

    def desenhar(self, ambiente, trilha, analises, destino, robo_pos, le):
        """Redesenha tudo.

        trilha    -> posições percorridas (linha + pontos lilás)
        analises  -> análises do último passo (anéis verdes/vermelhos)
        destino   -> contorno tracejado (ou None)
        robo_pos  -> quadrado do robô
        le        -> limite de evidência para colorir as células lidas
        """
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 20 or h < 20:
            return  # janela ainda não foi exibida

        L = self.limite
        cs = min(w, h) / (2 * L + 1 + 4)  # +4: margem para eixos e rótulos
        ox, oy = w / 2, h / 2             # plano sempre centralizado
        self._geo = (ox, oy, cs)

        self._desenhar_grade(L, cs, ox, oy, ambiente.obstaculos)
        self._desenhar_trilha(trilha, cs)
        self._desenhar_obstaculos(ambiente.obstaculos, cs)
        self._desenhar_leituras(ambiente, analises, cs, le)
        self._desenhar_eixos(L, cs, ox, oy)
        self._desenhar_destino_e_robo(destino, robo_pos, cs)

    def _desenhar_grade(self, L, cs, ox, oy, obstaculos):
        c = self.canvas
        meia = (L + 0.5) * cs
        # Linhas da grade (bordas das células).
        for i in range(-L, L + 2):
            p = (i - 0.5) * cs
            c.create_line(ox + p, oy - meia, ox + p, oy + meia, fill=COR_GRADE)
            c.create_line(ox - meia, oy + p, ox + meia, oy + p, fill=COR_GRADE)

        # Ponto preto no centro de cada célula disponível.
        r = max(1.6, cs * 0.07)
        for x in range(-L, L + 1):
            for y in range(-L, L + 1):
                if (x, y) in obstaculos:
                    continue
                px, py = self.para_tela(x, y)
                c.create_oval(px - r, py - r, px + r, py + r, fill="black", outline="")

    def _desenhar_trilha(self, trilha, cs):
        c = self.canvas
        if len(trilha) > 1:
            pontos = []
            for x, y in trilha:
                pontos.extend(self.para_tela(x, y))
            c.create_line(*pontos, fill=COR_RASTRO, width=max(2, cs * 0.12),
                          capstyle=tk.ROUND, joinstyle=tk.ROUND)
        rr = cs * 0.17
        for x, y in trilha:
            px, py = self.para_tela(x, y)
            c.create_oval(px - rr, py - rr, px + rr, py + rr, fill=COR_RASTRO, outline="")

    def _desenhar_obstaculos(self, obstaculos, cs):
        m = cs * 0.08
        for x, y in obstaculos:
            px, py = self.para_tela(x, y)
            self.canvas.create_rectangle(px - cs / 2 + m, py - cs / 2 + m,
                                         px + cs / 2 - m, py + cs / 2 - m,
                                         fill=COR_OBSTACULO, outline="")

    def _desenhar_leituras(self, ambiente, analises, cs, le):
        """Anéis nas células lidas no último passo (verde livre, vermelho bloqueada)."""
        ra = cs * 0.30
        for analise in analises:
            for pos, ev in zip(analise["coordenadas"], analise["evidencias"]):
                if not ambiente.posicao_valida(pos):
                    continue
                px, py = self.para_tela(*pos)
                cor = COR_LIDA_BLOQUEADA if ev >= le else COR_LIDA_LIVRE
                self.canvas.create_oval(px - ra, py - ra, px + ra, py + ra,
                                        outline=cor, width=2)

    def _desenhar_eixos(self, L, cs, ox, oy):
        c = self.canvas
        ext = (L + 1.4) * cs
        c.create_line(ox - ext, oy, ox + ext, oy, width=2, arrow=tk.BOTH,
                      arrowshape=(10, 12, 4))
        c.create_line(ox, oy + ext, ox, oy - ext, width=2, arrow=tk.BOTH,
                      arrowshape=(10, 12, 4))
        c.create_text(ox + ext + cs * 0.6, oy, text="X", font=(FONTE, 11, "bold"))
        c.create_text(ox, oy - ext - cs * 0.6, text="Y", font=(FONTE, 11, "bold"))

    def _desenhar_destino_e_robo(self, destino, robo_pos, cs):
        c = self.canvas
        m = cs * 0.08
        if destino is not None:
            dx, dy = self.para_tela(*destino)
            c.create_rectangle(dx - cs / 2 + m, dy - cs / 2 + m,
                               dx + cs / 2 - m, dy + cs / 2 - m,
                               outline=COR_ROBO, dash=(3, 2), width=2)
        rx, ry = self.para_tela(*robo_pos)
        s = cs * 0.28
        c.create_rectangle(rx - s, ry - s, rx + s, ry + s, fill=COR_ROBO, outline="")
