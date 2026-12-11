# Simulador de robô — cópia de trabalho

Esta pasta contém a cópia modular experimental do simulador, organizada em módulos de domínio (`robo`) e apresentação (`interface`). A versão de entrada compatível está em `v1/robo_paraconsistente.py`; a interface pode ser iniciada por `interface_robo.py`.

## Execução

Na raiz do projeto, execute `python interface_robo.py` para abrir a , interface. Os módulos de compatibilidade do núcleo ficam em `robo_refatorado/robo_paraconsistente.py`; os componentes gráficos estão em `robo_refatorado/interface/`.

## Método e limitações

Esta cópia é experimental e ainda requer nncomparação sistemática com a versão Refaturado original. Para análise de estados, use `historico`, `visitados`, `caminho`, `obstaculos_temporarios` e `Ambiente.obstaculos`.

A nomenclatura de navegação, evidências e análise paraconsistente segue a terminologia presente no material teórico do repositório. Este documento é descritivo: não atribui às teses equações, hipóteses ou resultados que não tenham sido conferidos no texto integral.
