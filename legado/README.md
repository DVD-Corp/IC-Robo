# Código legado (somente consulta)

Esta pasta guarda as versões antigas do simulador. **Não desenvolva aqui.**
O código atual fica em [`src/ic_robo/`](../src/ic_robo/). Ele é executado com `python src/main.py` ou online em
https://dvd-corp.github.io/IC-Robo/.

| Pasta | O que é |
| :--- | :--- |
| `primeira_versao/` | Primeiro simulador (`interface_robo.py` + `robo_paraconsistente.py`), que ficava na raiz de `src/`. |
| `Versões iniciais/v1..v9/` | Evolução do simulador, versão por versão. Obs.: o `robo_paraconsistente.py` da v3 e o da v4 são idênticos. |
| `Refaturado/Bloco 1/` | **Versão de referência** do `ic_robo`: v9 com a CNAPa fiel à tese. O teste `tests/test_equivalencia_bloco1.py` usa estes arquivos; não os altere nem os apague sem ajustar o teste. |
| `Refaturado/robo_refatorado/` | Primeira tentativa de modularização. **Não é equivalente** ao Bloco 1 (ver `docs/Sugestoes_Melhoria.md`). |

## O que foi removido (e como recuperar)

A pasta `copias_v1_a_v7/` (antigas `src/v1..v7` e o `v2.rar`) foi removida
na issue #16. Antes da remoção, cada um dos seus arquivos foi comparado com
`Versões iniciais/`, e **todos existem lá, idênticos**. O `v2.rar` continha
apenas a v2.

O estado completo, de antes da limpeza, está guardado na tag
**`legado-completo`**:

```bash
git checkout legado-completo      # ver o repositório como era antes
git checkout master               # voltar
```

## Como rodar uma versão antiga

Os arquivos antigos importam seus vizinhos pelo nome. Para rodar algum
deles, entre na pasta dele, por exemplo:

```bash
cd "legado/Refaturado/Bloco 1"
python interface_robo_bloco1.py
```
