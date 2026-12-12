"""Ponto de entrada do núcleo modular, com nome compatível e legível."""

import sys
from pathlib import Path

raiz_projeto = str(Path(__file__).resolve().parents[1])
if raiz_projeto not in sys.path:
    sys.path.insert(0, raiz_projeto)

from robo_refatorado.robo.ambiente import Ambiente
from robo_refatorado.robo.configuracao import *
from robo_refatorado.robo.movimentos import *
from robo_refatorado.robo.planejador import PlanejadorParaconsistente
from robo_refatorado.robo.rede_paraconsistente import CNAPa, CNAPmax
from robo_refatorado.robo.robo import Robo


def main():
    from robo_refatorado.interface_robo import main as iniciar_interface
    iniciar_interface()


if __name__ == "__main__":
    main()
