"""Interface gráfica (Tkinter).

    janela.py            janela principal; orquestra tudo
    plano_cartesiano.py  desenho do plano no Canvas
    painel_registro.py   painel de texto com os cálculos
    componentes.py       fábricas de botões/campos/ícones
    tema.py              cores, fontes e tempos
"""

from .janela import InterfaceRobo, main

__all__ = ["InterfaceRobo", "main"]
