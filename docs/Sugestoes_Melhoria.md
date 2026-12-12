# Revisão do código e sugestões de melhoria

Revisão feita em 11/12/2026 sobre **todas as branches** do repositório:

| Branch | Situação |
| :--- | :--- |
| `master` | Simulador antigo (`src/interface_robo.py` + `src/robo_paraconsistente.py`, quase igual à v1). |
| `base-test` | Trabalho mais recente: versões v1–v9, **Bloco 1** (v9 + CNAPa fiel à tese) e a tentativa modular `robo_refatorado/`. Contém a `master` inteira. |
| `copilot/update-paraconsistent-planner` | Já mesclada na `master` (PR #1). Pode ser apagada. |
| `copilot/gerente-projeto-robo` | Já mesclada na `master` (PR #2). Pode ser apagada. |
| `deivid-afonso` | Parte da `base-test` e traz o novo pacote modular `src/ic_robo/`. |

A nova versão modular (`src/ic_robo/`) foi extraída do **Bloco 1** e mantém o
**mesmo comportamento**. O teste `tests/test_equivalencia_bloco1.py` roda as
duas versões lado a lado (300 cenários aleatórios no núcleo e 26 cenários na
interface gráfica) e compara cada decisão e cada linha do registro.

---

## 1. Bugs corrigidos nesta refatoração

| # | Problema (no Bloco 1) | Correção |
| :-: | :--- | :--- |
| 1 | Mensagens de importar/exportar mostravam `\n` literalmente (o código tinha `"\\n"`). | Quebra de linha real. |
| 2 | A versão de console caía com `UnicodeEncodeError` no Windows quando a saída era redirecionada (as setas ↖ ↗ não existem no cp1252). | `sys.stdout` passa a usar UTF-8. |
| 3 | Clicar no plano **durante** a execução adicionava/removia obstáculos no meio da simulação. | Clique ignorado enquanto executa. |
| 4 | O resumo dizia "desvios/retrocessos **do último ciclo**", mas os contadores nunca eram zerados (era o total). | Rótulo corrigido para "(todos os ciclos)". |
| 5 | O console exibia `Voltar por células usadas = False (False = erro proposital)`, uma opção que não tinha efeito nenhum. | Linha removida. |

## 2. Pontos para validar com o orientador (NÃO alterados, pois mudam resultados)

1. **Rede de CNAPa recebe a célula seguinte como λ.** Em `analisar_rede`, a
   evidência de obstáculo da célula *n+1* entra como **evidência contrária (λ)**
   da célula *n*. Com FTC = 0 e FTCT = 1:

   | Janela de evidências | Resultado da rede CNAPa |
   | :--- | :---: |
   | `[0]` | 0,00 |
   | `[0, 0]` | 0,50 |
   | `[0, 0, 0]` (totalmente livre) | **0,75** |

   Como só entram como candidatas as direções com todas as evidências < LE, e
   as evidências são só 0 ou 1, o critério "menor CNAPa" só faz diferença
   quando a janela é cortada pelo destino. No resto, quem decide é a
   distância. **Pergunta:** na tese, λ vem de outro sensor sobre a mesma
   célula? A rede deveria receber (μ, 1 − μ) ou combinar sensores?

2. **Evidências binárias.** `Ambiente.ler_celula` só devolve 0 ou 1. O
   subsistema de sensoriamento da tese (μ1, μ2, μ3 → CNAPpa → CNAPa) ainda não
   existe, então a parte paraconsistente quase não é usada. **Sugestão:** criar
   `nucleo/sensoriamento.py` com CNAPpa e sensores com ruído, ligado ao
   `Ambiente` por uma interface única (`ler_celula`).

3. **Reconstrução por ciclos.** Para uma rota de *k* passos, a interface roda
   *k* simulações completas. Funciona bem num plano 21×21, mas confirme se esse
   método vem da tese ou se é uma estratégia da equipe (e documente).

4. **Robô preso.** Quando não há saída, a mesma análise é repetida 1000 vezes
   (`LIMITE_REPETICOES`). Na interface isso leva cerca de 2,5 minutos
   (1000 × 150 ms). Como a análise é determinística, dá para parar logo na
   primeira repetição. Isso só é útil se for feito de propósito, para estudo.

## 3. Código morto encontrado

| Item | Onde | Situação no `ic_robo` |
| :--- | :--- | :--- |
| `VOLTAR_POR_CELULAS_USADAS` | configuração | nunca era lida; removida |
| `seq_mov` total na interface | `InterfaceRobo` | nunca era exibida; removida |
| Etiqueta "Nenhuma direção livre" | `_log_bloco` | nunca era emitida; removida |
| Docstrings "Uso: linhas X, Y" | todos os arquivos | números de linha desatualizados; substituídas por explicações |
| `Robo.visitados` | `Robo` | gravada mas nunca lida; **mantida** (candidata a remoção) |
| `considerar_rastro=False` | `analisar_direcao` | nunca usado; **mantido** como opção |

## 4. Otimizações já aplicadas

- A lógica de **retrocesso**, copiada 3 vezes no planejador, virou um único método `_retroceder`.
- A busca do comando pelo deslocamento, feita com laços repetidos, virou um dicionário inverso (`COMANDO_POR_DESLOCAMENTO`), com consulta O(1).
- O **laço de simulação**, duplicado no console e na interface, virou a classe `Simulacao`.
- A **reconstrução em ciclos**, que estava presa dentro da janela Tkinter, virou `ReconstrucaoPorCiclos` e agora pode ser testada sem interface.
- A interface capturava o `print` do planejador (`redirect_stdout`) e depois interpretava o texto. Agora o planejador guarda as análises em `analises` e o texto é gerado por `relatorios.py`, que serve ao console e à interface.
- `sorted(...)[0]` foi trocado por `min(...)`.
- No mapa do console, o rastro agora é um `set`, com consulta O(1) em vez de O(n) por célula.
- O painel de registro insere um bloco de texto por passo, e não linha por linha.

## 5. Otimizações e melhorias sugeridas (próximos passos)

1. **Canvas:** cada passo (a cada 150 ms) redesenha a grade inteira e cerca de
   441 pontos. Dá para desenhar a grade só uma vez (com *tags*) e atualizar
   apenas o robô, o rastro e as leituras.
2. **`Ambiente.ler_celula` tem efeito colateral**: ela grava em `evidencias`.
   Separe "ler sensor" de "atualizar mapa conhecido".
3. **Registro em arquivo:** a ideia do `RegistroMovimentos` (JSON Lines) do
   `robo_refatorado` é boa. Vale trazê-la para `nucleo/` como um observador da
   `Simulacao`, para analisar os experimentos depois.
4. **Experimentos em lote:** com o núcleo sem Tkinter, ficou fácil escrever um
   script que roda centenas de cenários e compara parâmetros (NC, LE, FTC,
   FTCT). Isso é útil para o relatório da IC.
5. **CI:** adicionar um GitHub Actions que rode `python -m unittest discover -s tests` em cada PR.
6. **Integração com o CoppeliaSim:** o núcleo pode ser importado diretamente;
   basta trocar `Robo.mover` por um adaptador que envia o comando ao simulador.

## 6. Organização do repositório

> **Feito:** todo o código antigo foi movido para [`legado/`](../legado/README.md).
> Agora `src/` contém apenas a versão atual (`main.py` + `ic_robo/`).

- ~~**Versões duplicadas**~~ **(feito, issue #16):** as antigas `src/v1..v7`
  e o `v2.rar` foram removidos. Antes disso, cada arquivo foi comparado com
  `Versões iniciais/`, e todos existiam lá, idênticos. Correção do que estava
  escrito antes: a `v7` das cópias juntava a interface da v7 com o
  `robo_paraconsistente.py` da v6. O estado anterior à limpeza está guardado
  na tag `legado-completo`.

  Observação: como as versões v1..v9 foram criadas juntas, em um mesmo
  commit, não existe um commit próprio de cada versão para receber uma tag.
  Por isso a pasta `Versões iniciais/` foi mantida.
- **`legado/Refaturado/robo_refatorado/` não é equivalente ao Bloco 1:**
  - o `Ambiente` não tem limites, então o robô pode sair do plano;
  - o planejador para no primeiro grupo de direções com candidato, e isso muda as decisões;
  - o README tem erros de digitação.

  **Sugestão:** substituí-lo pelo `ic_robo`.
- **Primeira versão** (`interface_robo.py` e `robo_paraconsistente.py`, antes
  na raiz de `src/`, ≈ v1): foi movida para `legado/primeira_versao/`, e o
  README agora aponta para `src/main.py`.
- **Branches `copilot/*`:** ~~já foram mescladas e podem ser apagadas~~ (feito).
- **Versão do Python:** a versão mínima suportada é a **3.10**. O CI testa as
  versões 3.10 e 3.13 no Windows e no Linux. A 3.9 já não tem suporte e nem
  está disponível nos runners Linux do GitHub.
