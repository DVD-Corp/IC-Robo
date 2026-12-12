"""IC-Robo: simulador de navegação de robô móvel com Lógica Paraconsistente Eτ.

Organização do pacote (cada pasta pode ser trabalhada por uma pessoa diferente):

    ic_robo/
    ├── nucleo/      Regras do robô. NÃO importa tkinter: pode ser testado
    │                sozinho e reaproveitado no console, na GUI ou no CoppeliaSim.
    ├── console/     Versão de terminal (entrada por input() e mapa em texto).
    └── interface/   Versão gráfica (Tkinter), dividida em componentes visuais.

Pontos de entrada:
    python src/main.py             -> interface gráfica
    python src/main.py --console   -> versão de terminal
"""

__version__ = "1.0.0"
