# 🤖 IC-Robo — Navegação e Controle de Robôs Móveis Autônomos com Lógica Paraconsistente

Repositório oficial de catalogação, documentação teórica e códigos de simulação da **Iniciação Científica (IC)** sobre **Sistemas Inteligentes Baseados na Lógica Paraconsistente Anotada Evidencial ($E\tau$) para Controle e Navegação de Robôs Móveis Autônomos**, orientado pelo **Prof. Dr. Cláudio Rodrigo Torres**.

---

## 🎯 Sobre o Projeto

Robôs móveis autônomos dependem de sensores para perceber o ambiente ao seu redor e tomar decisões de navegação. Em cenários reais, as leituras de sensores estão sujeitas a ruídos, reflexos, falta de informação (**paracompleteza**) ou leituras conflitantes entre sensores (**inconsistência / contradição**).

Enquanto sistemas baseados na lógica clássica binária podem falhar ou exigir simplificações complexas diante de dados contraditórios, este projeto utiliza a **Lógica Paraconsistente Anotada Evidencial ($E\tau$)** e **Redes Neurais Artificiais Paraconsistentes (RNAP)** para tratar incertezas e contradições de forma matemática e não-trivial, dividindo a arquitetura do robô em três subsistemas:

1. **Subsistema de Sensoriamento:** Mapeia o ambiente dividido em **células** no plano cartesiano e calcula, por meio de Células Neurais Artificiais Paraconsistentes (`CNAPpa` e `CNAPa`), o grau de evidência favorável ($\mu \in [0, 1]$) da proposição *"Existe obstáculo na célula"*.
2. **Subsistema de Planejamento:** Modela a grade do ambiente com base em **Redes de Petri** e utiliza redes neurais paraconsistentes (`CNAPmax` e `CNAPa`) para gerar uma sequência de comandos em **8 direções** que leva o robô da posição de origem $(X_o, Y_o)$ até o destino $(X_d, Y_d)$ desviando de obstáculos.
3. **Subsistema Mecânico / Simulação Virtual:** Execução visual e cinemática dos movimentos planejados em ambiente virtual (**Python / Tkinter** e **CoppeliaSim Edu**), inspirado na família de robôs autônomos **Emmy I, Emmy II e Emmy III**.

---

## 📂 Estrutura do Repositório e Catálogo de Arquivos

Todos os materiais referentes ao robô foram organizados na estrutura abaixo:

```text
IC-Robo/
├── README.md                                                     # Catálogo geral e documentação principal do repositório
├── CONTRIBUTING.md                                               # Fluxo de branches por desenvolvedor, divisão por módulos e testes
├── .gitignore                                                    # Arquivos ignorados pelo Git
├── src/
│   ├── main.py                                                    # ▶ Ponto de entrada (interface gráfica ou --console)
│   ├── ic_robo/                                                   # ★ Versão modular atual (baseada no "Bloco 1")
│   │   ├── nucleo/                                                #   Lógica pura, sem Tkinter (reutilizável e testável)
│   │   │   ├── configuracao.py                                    #     NC, LE, FTC, FTCT, limites
│   │   │   ├── movimentos.py                                      #     8 comandos, direção ideal, distâncias
│   │   │   ├── logica_paraconsistente.py                          #     CNAPa e CNAPmax
│   │   │   ├── ambiente.py                                        #     Plano, obstáculos e leitura de células
│   │   │   ├── robo.py                                            #     Posição, rastro e caminho do robô
│   │   │   ├── planejador.py                                      #     Escolha do próximo movimento
│   │   │   ├── simulacao.py                                       #     Execução passo a passo
│   │   │   ├── reconstrucao.py                                    #     Reconstrução da rota em ciclos
│   │   │   ├── cenarios.py                                        #     Exemplo "taça" e JSON de obstáculos
│   │   │   └── relatorios.py                                      #     Textos explicativos (console e GUI)
│   │   ├── sessao.py                                              #   Controle da tela (compartilhado: desktop e web)
│   │   ├── console/app.py                                         #   Versão de terminal
│   │   └── interface/                                             #   Versão gráfica (janela, plano, painel, tema)
│   └── obstaculos.json                                            # Exemplo de arquivo de obstáculos para importar
├── web/                                                          # Versão web (Pyodide): página, ponte.py e montar_site.py
├── tests/                                                        # Testes automáticos (unittest, sem dependências)
├── legado/                                                       # Versões antigas, só para consulta (ver legado/README.md)
│   ├── primeira_versao/                                           #   Primeiro simulador (antes na raiz de src/)
│   ├── Versões iniciais/v1..v9/                                   #   Evolução versão a versão
│   ├── copias_v1_a_v7/                                            #   Cópias duplicadas antigas (src/v1..v7, v2.rar)
│   └── Refaturado/                                                #   Bloco 1 (referência do ic_robo) e robo_refatorado
└── docs/
    ├── Resumo_Teorico_e_Glossario.md                             # Síntese teórica, glossário técnico e arquitetura POO do robô
    ├── Sugestoes_Melhoria.md                                     # Revisão do código, bugs, pontos teóricos e próximos passos
    ├── Tutorial_Git_e_GitHub.md                                  # Guia passo a passo de Git e GitHub do zero para a equipe
    ├── fundamentacao-teorica/
    │   ├── Dissertacao_Mestrado_Claudio_Torres_2004_Emmy_II.pdf  # Dissertação de Mestrado (Robô Emmy II e controlador Paracontrol)
    │   └── Tese_Doutorado_Claudio_Torres_2010_Emmy_III.pdf       # Tese de Doutorado (Sensoriamento, Planejamento e RNAP)
    └── notas-estudo/
        ├── Logica_Paraconsistente.pdf                            # Resumo ilustrado sobre Lógica Paraconsistente (μ e λ) no robô
        ├── Celulas_Neurais_Artificiais_Paraconsistentes.pdf      # Notas sobre CNAPa, CNAPpa, CNAPmax e ligação com POO
        ├── Movimento_Robo.pdf                                    # Estudo de variáveis (Xo, Yo, Xd, Yd) e movimentos no plano cartesiano
        └── Sequencia_de_Comandos.pdf                             # Definição dos 8 comandos direcionais, células e sequências
```

---

## 📑 Detalhamento do Catálogo

### 1. Código-Fonte e Simulação (`src/`)

| Arquivo | Descrição Técnica |
| :--- | :--- |
| [`src/main.py`](src/main.py) | **Ponto de entrada:** abre a interface gráfica (ou a versão de terminal, com `--console`). |
| [`src/ic_robo/nucleo/`](src/ic_robo/nucleo/) | **Motor de Navegação Paraconsistente (modular):** ambiente, robô, CNAPa/CNAPmax, planejador, simulação passo a passo e reconstrução da rota em ciclos. Não depende de interface gráfica. |
| [`src/ic_robo/interface/`](src/ic_robo/interface/) | **Interface Gráfica do Simulador (Tkinter):** plano cartesiano, painel de cálculos, obstáculos por clique/JSON e animação dos movimentos. |
| [`src/ic_robo/console/`](src/ic_robo/console/) | **Versão de terminal:** entrada por teclado e mapa em texto. |
| [`legado/`](legado/) | **(Legado)** Todas as versões anteriores do simulador, mantidas apenas para consulta. |

### 2. Fundamentação Teórica (`docs/fundamentacao-teorica/`)

| Arquivo | Autor / Ano | Conteúdo Principal Relevante ao Robô |
| :--- | :--- | :--- |
| [`Dissertacao_Mestrado_Claudio_Torres_2004_Emmy_II.pdf`](docs/fundamentacao-teorica/Dissertacao_Mestrado_Claudio_Torres_2004_Emmy_II.pdf) | Cláudio Rodrigo Torres (UNIFEI, 2004) | *Sistema Inteligente Paraconsistente para Controle de Robôs Móveis Autônomos*. Apresenta a Lógica Paraconsistente Anotada Evidencial $E\tau$, o algoritmo **Para-analisador**, o controlador **Paracontrol** de 6 estados lógicos (`V`, `F`, `⊥`, `T`, `QF→⊥`, `QF→T`), controle de velocidade, movimentos retrógrados, esquemas eletrônicos (89C52 + sensores Polaroid 6500 + ponte MOSFET) e o código Assembly 8051 do robô **Emmy II** (Anexo I). |
| [`Tese_Doutorado_Claudio_Torres_2010_Emmy_III.pdf`](docs/fundamentacao-teorica/Tese_Doutorado_Claudio_Torres_2010_Emmy_III.pdf) | Cláudio Rodrigo Torres (UNIFEI, 2010) | *Sistema Inteligente Baseado na Lógica Paraconsistente Anotada Evidencial $E\tau$ para Controle e Navegação de Robôs Móveis Autônomos em um Ambiente Não Estruturado*. Define a arquitetura em 3 módulos (**Sensoriamento**, **Planejamento** e **Mecânico**), formaliza o Nó de Análise Paraconsistente (**NAP**) e as Células Neurais Artificiais Paraconsistentes (**`CNAPa`**, **`CNAPpa`**, **`CNAPmax`**), modela o planejador via **Redes de Petri** em 8 direções e traz nos Anexos 1, 2 e 3 os algoritmos e implementações em **Python** dos subsistemas de Sensoriamento e Planejamento. |

### 3. Notas de Estudo e Modelagem (`docs/notas-estudo/` e `docs/`)

| Arquivo | Conteúdo Principal |
| :--- | :--- |
| [`docs/Resumo_Teorico_e_Glossario.md`](docs/Resumo_Teorico_e_Glossario.md) | **Guia de Referência Rápida da IC:** Comparativo Mestrado vs. Doutorado, glossário completo ($\mu, \lambda, G_c, G_{ct}$, Para-analisador, Paracontrol, estados lógicos, células neurais) e diagrama de classes para implementação em **Programação Orientada a Objetos (POO)**. |
| [`docs/Tutorial_Git_e_GitHub.md`](docs/Tutorial_Git_e_GitHub.md) | **Tutorial Básico de Git e GitHub (Do Zero):** Guia prático pensado para membros da equipe que nunca usaram Git/GitHub, explicando conceitos básicos, uso visual pelo GitHub Desktop, os 5 comandos essenciais de terminal e o quadro de tarefas do projeto. |
| [`docs/notas-estudo/Logica_Paraconsistente.pdf`](docs/notas-estudo/Logica_Paraconsistente.pdf) | Conceito didático da Lógica Paraconsistente aplicada à pergunta *"Existe um obstáculo nesta célula?"*, explicando como o planejador opera com Evidência Favorável ($\mu$) e Evidência Contrária ($\lambda$). |
| [`docs/notas-estudo/Celulas_Neurais_Artificiais_Paraconsistentes.pdf`](docs/notas-estudo/Celulas_Neurais_Artificiais_Paraconsistentes.pdf) | Explicação das unidades de processamento neural paraconsistente: **`CNAPpa`** (filtro com Fator de Tolerância à Certeza), **`CNAPmax`** (operador lógico OU / maximização entre evidências) e **`CNAPa`** (análise de certeza, contradição e evidência resultante), além da relação direta entre células da tese e objetos/métodos/atributos em **POO**. |
| [`docs/notas-estudo/Movimento_Robo.pdf`](docs/notas-estudo/Movimento_Robo.pdf) | Definição das variáveis de posição de origem $(X_o, Y_o)$ e destino $(X_d, Y_d)$, sentidos de movimentação nos eixos $(\pm X, \pm Y)$ e tabela das 8 combinações de movimento no plano cartesiano. |
| [`docs/notas-estudo/Sequencia_de_Comandos.pdf`](docs/notas-estudo/Sequencia_de_Comandos.pdf) | Padronização dos **8 comandos numéricos de movimento** (`1` a `8`), definição de células do ambiente (quadrados e centro da célula) e exemplos práticos de composição de uma sequência de comandos (ex.: `3, 2, 2`). |

---

## 🧭 Arquitetura do Sistema de Navegação

```mermaid
flowchart LR
    subgraph Sensoriamento["1. Subsistema de Sensoriamento"]
        S["Sensores (D, α, Xa, Ya)"] --> G["Geração de Evidências (μ1, μ2, μ3)"]
        G --> RNAP_S["Rede Neural Paraconsistente (CNAPpa + CNAPa)"]
    end

    subgraph Mapa["Mapa do Ambiente"]
        DB[("Matriz de Células (X, Y)\nGrau de Evidência μ ∈ [0, 1]\n+ Histórico de Rastro")]
    end

    subgraph Planejamento["2. Subsistema de Planejamento"]
        OD["Origem (Xo, Yo)\nDestino (Xd, Yd)"] --> RP["Planejador (Rede de Petri)"]
        RP --> RNAP_P["Avaliação de Direções\n(CNAPmax + CNAPa)"]
        RNAP_P --> SM["Sequência de Comandos\nSM ∈ {1..8}"]
    end

    subgraph Execucao["3. Subsistema Mecânico / Virtual"]
        SIM["Simulador Tkinter / CoppeliaSim\n(Atuadores / Movimento 2D-3D)"]
    end

    RNAP_S -->|"Atualiza μ da célula"| DB
    DB -->|"Consulta células à frente (NC, LE)"| RNAP_P
    SM -->|"Executa passo"| SIM
```

### Tabela dos 8 Comandos de Movimento

| Código | Movimento | $\Delta X$ | $\Delta Y$ |
| :---: | :--- | :---: | :---: |
| **`1`** | Cima ($\uparrow$) | `0` | `+1` |
| **`2`** | Diagonal Superior Direita ($\nearrow$) | `+1` | `+1` |
| **`3`** | Direita ($\rightarrow$) | `+1` | `0` |
| **`4`** | Diagonal Inferior Direita ($\searrow$) | `+1` | `-1` |
| **`5`** | Baixo ($\downarrow$) | `0` | `-1` |
| **`6`** | Diagonal Inferior Esquerda ($\swarrow$) | `-1` | `-1` |
| **`7`** | Esquerda ($\leftarrow$) | `-1` | `0` |
| **`8`** | Diagonal Superior Esquerda ($\nwarrow$) | `-1` | `+1` |

---

## 🚀 Como Executar o Simulador do Planejador

### ▶ Online (sem instalar nada)

Acesse **https://dvd-corp.github.io/IC-Robo/**. O simulador roda direto no navegador, inclusive no celular, usando o mesmo código Python da versão desktop (via [Pyodide](https://pyodide.org)). A primeira visita leva alguns segundos para carregar.

### No computador

O simulador gráfico 2D utiliza apenas a biblioteca padrão `tkinter` do Python 3 (sem dependências externas).

Requer **Python 3.10+**.

```bash
python src/main.py             # interface gráfica
python src/main.py --console   # versão de terminal
```

O exemplo "taça" (botão **Exemplo: taça (loop)**) e o arquivo `src/obstaculos.json` (botão **Importar**) servem como cenários de teste.

### Testes

```bash
python -m unittest discover -s tests
```

Os testes incluem uma verificação de **equivalência com o Bloco 1**, que garante que a versão modular toma exatamente as mesmas decisões da versão de referência. Eles também rodam automaticamente (GitHub Actions) em cada Pull Request.

### Prévia local da versão web

```bash
python web/montar_site.py
python -m http.server -d _site 8000     # abra http://localhost:8000
```

O site é publicado automaticamente no GitHub Pages a cada merge na `master`.

### Executável para Windows (sem instalar Python)

Baixe o `IC-Robo.exe` na aba [Releases](https://github.com/DVD-Corp/IC-Robo/releases). Para publicar uma nova versão, veja a seção "Publicar uma versão" do [CONTRIBUTING.md](CONTRIBUTING.md).

### Acompanhamento

As tarefas ficam no [GitHub Project #3](https://github.com/orgs/DVD-Corp/projects/3).

### Como contribuir

Cada desenvolvedor trabalha na sua própria branch. Consulte o [CONTRIBUTING.md](CONTRIBUTING.md) e as [sugestões de melhoria](docs/Sugestoes_Melhoria.md).
