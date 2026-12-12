"""Textos explicativos da simulação, compartilhados por console e interface.

As funções devolvem listas de pares (texto, etiqueta). A etiqueta indica o
"tipo" da linha para quem quiser colorir (a interface usa; o console ignora):
    "mov"    -> cabeçalho de uma direção analisada
    "livre"  -> direção livre / caminho livre
    "bloq"   -> direção bloqueada / erro
    "desvio" -> explicação de desvio ou retrocesso
    "info"   -> informação secundária
    None     -> texto normal
"""

from .movimentos import NOMES, distancia


def formatar_analise(analise):
    """Linhas descrevendo a análise de UMA direção (CNAPmax / CNAPa)."""
    numero = analise["movimento"]
    livre = analise["livre"]
    return [
        ("\n", None),
        (f"Movimento {numero} - {NOMES[numero]}\n", "mov"),
        (f"Células: {analise['coordenadas']}\n", None),
        (f"Evidências: {analise['evidencias']}\n", None),
        (f"CNAPmax: {round(analise['maior'], 3)}\n", None),
        (f"CNAPa: {round(analise['resultante'], 3)}\n", None),
        (f"Situação: {'LIVRE' if livre else 'BLOQUEADA'}\n", "livre" if livre else "bloq"),
    ]


def formatar_analises(analises):
    """Junta as linhas de várias análises."""
    linhas = []
    for analise in analises:
        linhas.extend(formatar_analise(analise))
    return linhas


def texto(linhas):
    """Converte a lista de (texto, etiqueta) em uma string simples."""
    return "".join(t for t, _ in linhas)


def classificar_celula(ambiente, posicao, evidencia):
    """Motivo legível de uma evidência: obstáculo, borda, já visitada ou livre."""
    if posicao in ambiente.obstaculos:
        return "obstáculo"
    if not ambiente.posicao_valida(posicao):
        return "borda do mapa"
    if evidencia >= 1.0:
        return "já visitada"
    return "livre"


def explicar_desvio(planejador, decisao, ideal, analises):
    """Texto que mostra COMO e POR QUE o robô não seguiu o movimento ideal."""
    ambiente = planejador.ambiente
    destino = planejador.destino
    ref = next((a for a in analises if a["movimento"] == ideal), None)

    linhas = [f"\n>> DESVIO (janela NC = {planejador.nc})"]
    if ref:
        linhas.append(f"   1) Direção ideal {ideal} ({NOMES[ideal]}) está BLOQUEADA:")
        celulas = "   ".join(
            f"{p}={e:.1f} [{classificar_celula(ambiente, p, e)}]"
            for p, e in zip(ref["coordenadas"], ref["evidencias"]))
        linhas.append(f"      {celulas}")
        linhas.append(f"      CNAPmax = {ref['maior']:.2f} ≥ LE ({planejador.le})  →  bloqueada")

    livres = sorted((a for a in analises if a["livre"]),
                    key=lambda a: planejador.chave_preferencia(a, ideal))
    linhas.append("   2) Alternativas livres (CNAPa menor = mais livre):")
    for a in livres:
        linhas.append(
            f"      movimento {a['movimento']} ({NOMES[a['movimento']]}): "
            f"próxima célula {a['proxima']}, CNAPa = {a['resultante']:.2f}, "
            f"distância ao destino = {distancia(a['proxima'], destino):.2f}")

    if len(livres) <= 1:
        motivo = "era a única direção livre"
    elif livres[0]["resultante"] != livres[1]["resultante"]:
        motivo = "tem a menor evidência resultante (CNAPa)"
    elif (distancia(livres[0]["proxima"], destino)
          != distancia(livres[1]["proxima"], destino)):
        motivo = "empate no CNAPa; é a que deixa o robô mais perto do destino"
    else:
        motivo = "empate no CNAPa e na distância; a DIREITA é testada primeiro"

    linhas.append(f"   3) Escolhido: movimento {decisao['movimento']} "
                  f"({NOMES[decisao['movimento']]}) → {decisao['proxima']}")
    linhas.append(f"      Motivo: {motivo}.")
    return "\n".join(linhas) + "\n"
