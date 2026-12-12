"""Permite rodar com:  python -m ic_robo [--console]   (a partir de src/)."""

import sys


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--console" in argv:
        from .console import main as iniciar
    else:
        from .interface import main as iniciar
    iniciar()


if __name__ == "__main__":
    main()
