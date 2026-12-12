"""Cenários prontos e leitura/gravação de obstáculos em JSON.

Formato do arquivo (o mesmo de src/obstaculos.json):

    {
        "limite": 10,
        "obstaculos": [[-1, 4], [0, 4], [1, 4]]
    }

Somente os obstáculos FÍSICOS são salvos; o rastro temporário do robô não.
"""

import json


class ErroCenario(ValueError):
    """Erro de leitura/validação de cenário, com título para exibir ao usuário."""

    def __init__(self, titulo, mensagem):
        super().__init__(mensagem)
        self.titulo = titulo
        self.mensagem = mensagem


# Cenário de estudo: "taça" aberta para baixo. O robô começa dentro dela e o
# destino fica atrás da parede de cima, forçando o beco sem saída.
EXEMPLO_TACA = {
    "origem": (0, 0),
    "destino": (0, 6),
    "obstaculos": ([(x, 3) for x in range(-3, 4)]
                   + [(-3, y) for y in range(-1, 3)]
                   + [(3, y) for y in range(-1, 3)]),
}


def obstaculos_para_texto(obstaculos, limite):
    """Gera o conteúdo JSON (texto) do arquivo de obstáculos."""
    dados = {
        "limite": limite,
        "obstaculos": [list(p) for p in sorted(obstaculos)],
    }
    return json.dumps(dados, ensure_ascii=False, indent=4)


def salvar_obstaculos(caminho, obstaculos, limite):
    """Grava os obstáculos em JSON. Pode lançar OSError."""
    with open(caminho, "w", encoding="utf-8") as arquivo:
        arquivo.write(obstaculos_para_texto(obstaculos, limite))
    return len(obstaculos)


def validar_obstaculos(dados, limite):
    """Valida o conteúdo já lido do JSON e devolve um set de posições.

    Lança ErroCenario com título e mensagem prontos para exibição.
    O campo "limite" do arquivo é informativo e não é usado na validação.
    """
    if not isinstance(dados, dict) or not isinstance(dados.get("obstaculos"), list):
        raise ErroCenario("Arquivo inválido",
                          "O JSON deve conter uma lista chamada 'obstaculos'.")

    obstaculos = set()
    for item in dados["obstaculos"]:
        # `type(v) is int` (e não isinstance) para recusar True/False.
        if (not isinstance(item, (list, tuple)) or len(item) != 2
                or any(type(valor) is not int for valor in item)):
            raise ErroCenario("Arquivo inválido",
                              "Cada obstáculo deve possuir duas coordenadas inteiras: [x, y].")
        x, y = item
        if abs(x) > limite or abs(y) > limite:
            raise ErroCenario("Coordenada inválida",
                              f"A posição ({x}, {y}) está fora do plano de -{limite} a {limite}.")
        posicao = (x, y)
        if posicao in obstaculos:
            raise ErroCenario("Arquivo inválido",
                              f"A posição {posicao} está repetida no arquivo.")
        obstaculos.add(posicao)

    return obstaculos


def _erro_leitura(erro):
    return ErroCenario("Erro ao importar", f"Não foi possível ler o arquivo JSON.\n{erro}")


def ler_obstaculos_texto(texto, limite):
    """Valida o CONTEÚDO de um JSON de obstáculos (usado pela versão web)."""
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as erro:
        raise _erro_leitura(erro) from erro
    return validar_obstaculos(dados, limite)


def carregar_obstaculos(caminho, limite):
    """Lê e valida um arquivo JSON de obstáculos. Lança ErroCenario."""
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:
            texto = arquivo.read()
    except OSError as erro:
        raise _erro_leitura(erro) from erro
    return ler_obstaculos_texto(texto, limite)
