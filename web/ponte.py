"""Ponte entre a página web (JavaScript) e o simulador em Python.

Este arquivo roda DENTRO do navegador, no Pyodide. O JavaScript chama as
funções abaixo e recebe sempre um texto JSON com:

    {
      "estado": {...},       # tudo o que precisa ser desenhado
      "linhas": [[texto, etiqueta], ...],   # para o painel de cálculos
      "status": "...",       # barra de status (ou null = manter)
      "continuar": true,     # agendar mais um passo da animação?
      "limpar_registro": false,
      "aviso": {"titulo": "...", "mensagem": "..."}   # só quando houver
    }

A lógica é a mesma da versão desktop: tudo passa por SessaoSimulacao
(src/ic_robo/sessao.py). Este arquivo só converte para JSON.
"""

import json
from functools import wraps

from ic_robo.nucleo import cenarios
from ic_robo.nucleo.configuracao import LE
from ic_robo.sessao import Atualizacao, Aviso, SessaoSimulacao

sessao = SessaoSimulacao()


def estado():
    """Fotografia do que a página deve desenhar."""
    s = sessao
    return {
        "limite": s.limite,
        "le": LE,
        "obstaculos": sorted(s.ambiente.obstaculos),
        "trilha": s.trilha,
        "robo": s.robo_pos,
        "destino": s.destino,
        "analises": [{"coordenadas": a["coordenadas"], "evidencias": a["evidencias"]}
                     for a in s.analises_passo],
        "executando": s.executando,
        "rotulo_origem": s.rotulo_origem,
        "rotulo_destino": s.rotulo_destino,
    }


def _resposta(atualizacao=None, **extra):
    atualizacao = atualizacao or Atualizacao()
    dados = {
        "estado": estado(),
        "linhas": atualizacao.linhas,
        "status": atualizacao.status,
        "continuar": atualizacao.continuar,
        "limpar_registro": atualizacao.limpar_registro,
    }
    dados.update(extra)
    return json.dumps(dados, ensure_ascii=False)


def _acao(funcao):
    """Converte o retorno em JSON e transforma avisos em {"aviso": ...}."""
    @wraps(funcao)
    def envolvida(*args):
        try:
            return funcao(*args)
        except (Aviso, cenarios.ErroCenario) as erro:
            return _resposta(aviso={"titulo": erro.titulo, "mensagem": erro.mensagem})
    return envolvida


# ----------------------------------------------------------------- execução

@_acao
def iniciar(xo, yo, xd, yd):
    return _resposta(sessao.iniciar(xo, yo, xd, yd))


@_acao
def passo():
    return _resposta(sessao.passo())


@_acao
def parar():
    return _resposta(sessao.parar())


@_acao
def resetar():
    return _resposta(sessao.resetar())


@_acao
def consultar():
    return _resposta()


# --------------------------------------------------------------- obstáculos

@_acao
def clique(x, y):
    sessao.alternar_obstaculo((int(x), int(y)))
    return _resposta()


@_acao
def adicionar(texto_x, texto_y):
    sessao.adicionar_obstaculo(sessao.ler_coordenada(texto_x, texto_y))
    return _resposta()


@_acao
def remover(texto_x, texto_y):
    sessao.remover_obstaculo(sessao.ler_coordenada(texto_x, texto_y))
    return _resposta()


@_acao
def limpar():
    return _resposta(sessao.limpar_obstaculos())


@_acao
def exemplo():
    ex = sessao.carregar_exemplo()
    if ex is None:
        return _resposta()
    return _resposta(Atualizacao(status="Exemplo carregado. Clique em Executar.",
                                 limpar_registro=True),
                     campos=[*ex["origem"], *ex["destino"]])


@_acao
def exportar():
    texto = cenarios.obstaculos_para_texto(sessao.ambiente.obstaculos, sessao.limite)
    total = len(sessao.ambiente.obstaculos)
    return _resposta(Atualizacao(status=f"{total} obstáculo(s) exportado(s)."), arquivo=texto)


@_acao
def importar(texto, digitadas_json="[]"):
    """`digitadas_json`: lista [[x, y], ...] com origem/destino digitados."""
    novos = cenarios.ler_obstaculos_texto(texto, sessao.limite)
    digitadas = [tuple(p) for p in json.loads(digitadas_json)]
    return _resposta(sessao.substituir_obstaculos(novos, digitadas))
