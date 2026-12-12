"""Parâmetros do planejador paraconsistente.

Todos os valores ajustáveis do algoritmo ficam aqui, em um único lugar.
Para experimentar outro valor, altere este arquivo (ou passe o valor no
construtor da classe correspondente) em vez de editar a lógica.
"""

# --- Janela de leitura -------------------------------------------------------
# NC: quantas células à frente o robô "enxerga" em cada uma das 8 direções.
NC = 3

# LE: Limite de Evidência. Uma direção é considerada BLOQUEADA quando a maior
# evidência de obstáculo dentro da janela (saída da CNAPmax) for >= LE.
LE = 0.9

# --- Fatores da CNAPa (tese de doutorado, equações 3.10 a 3.13) -----------
# FTC:  Fator de Tolerância à Certeza.
# FTCT: Fator de Tolerância à Contradição.
FTC = 0.0
FTCT = 1.0

# --- Plano cartesiano ---------------------------------------------------------
# O plano vai de -LIMITE_PLANO até +LIMITE_PLANO nos eixos X e Y.
LIMITE_PLANO = 10

# --- Proteções contra execução infinita -------------------------------------
# Quantas vezes seguidas o robô pode ficar "preso" (sem se mover) antes de a
# simulação declarar LOOP INFINITO. A análise é determinística: se não mudou
# uma vez, não mudará mais.
LIMITE_REPETICOES = 1000

# Número máximo de passos por ciclo (e de ciclos) na interface gráfica.
MAX_PASSOS = 2000

# --- Opções experimentais -----------------------------------------------------
# Se for um número de 1 a 8, o PRIMEIRO movimento do robô será sempre esse,
# desde que a célula vizinha esteja livre. None = desligado (padrão).
PRIMEIRO_MOVIMENTO_FIXO = None
