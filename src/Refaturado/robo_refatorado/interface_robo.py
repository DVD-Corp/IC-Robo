"""Ponto de entrada compatível com o nome histórico da interface."""

import tkinter as tk
import sys
from pathlib import Path

raiz_projeto = str(Path(__file__).resolve().parents[1])
if raiz_projeto not in sys.path:
    sys.path.insert(0, raiz_projeto)

from robo_refatorado.interface.janela_principal import JanelaPrincipal


def main():
    raiz = tk.Tk()
    JanelaPrincipal(raiz)
    raiz.mainloop()


if __name__ == "__main__":
    main()
