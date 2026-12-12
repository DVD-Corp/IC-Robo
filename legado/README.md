# Código legado (somente consulta)

Esta pasta guarda as versões antigas do simulador. **Não desenvolva aqui.**
O código atual fica em [`src/ic_robo/`](../src/ic_robo/) e é executado com `python src/main.py`.

| Pasta | O que é |
| :--- | :--- |
| `primeira_versao/` | Primeiro simulador (`interface_robo.py` + `robo_paraconsistente.py`), que estava na raiz de `src/` na `master`. |
| `Versões iniciais/v1..v9/` | Evolução do simulador, versão por versão. |
| `copias_v1_a_v7/` | Cópias antigas de `src/v1..v7` e `v2.rar`. **Estão duplicadas e desalinhadas** com `Versões iniciais/` (ex.: `v7` aqui = `v6` lá). |
| `Refaturado/Bloco 1/` | **Versão de referência** do `ic_robo`: v9 com a CNAPa fiel à tese. O teste `tests/test_equivalencia_bloco1.py` usa estes arquivos; não os altere nem os apague sem ajustar o teste. |
| `Refaturado/robo_refatorado/` | Primeira tentativa de modularização. **Não é equivalente** ao Bloco 1 (ver `docs/Sugestoes_Melhoria.md`). |

Os arquivos antigos importam seus vizinhos pelo nome. Para rodar algum
deles, entre na pasta dele, por exemplo:

```bash
cd "legado/Refaturado/Bloco 1"
python interface_robo_bloco1.py
```

Sugestão: depois que a equipe validar o `ic_robo`, marcar cada versão com uma
*tag* do Git e apagar esta pasta. O histórico do Git continua guardando tudo.
