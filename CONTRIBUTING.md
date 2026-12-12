# Como contribuir — IC-Robo

Cada desenvolvedor trabalha na **sua própria branch** e envia as mudanças para
a `master` por Pull Request (PR). Se você nunca usou Git, comece por
[docs/Tutorial_Git_e_GitHub.md](docs/Tutorial_Git_e_GitHub.md).

## 1. Fluxo de trabalho com branches

```bash
# 1. Atualize sua cópia
git checkout master
git pull

# 2. Crie (uma vez) a sua branch pessoal a partir da master
git checkout -b seu-nome            # ex.: deivid-afonso, willian-braga

# 3. Trabalhe, rode os testes e faça commits pequenos
python -m unittest discover -s tests
git add <arquivos>
git commit -m "planejador: explica critério de desempate"

# 4. Envie e abra um Pull Request para a master no GitHub
git push -u origin seu-nome

# 5. Antes de cada nova tarefa, traga as novidades da master
git checkout seu-nome
git merge master                     # resolva conflitos, se houver
```

Regras:

- **Toda tarefa é uma issue no [Project #3](https://github.com/orgs/DVD-Corp/projects/3).** Atribua a issue a você e mova o card para *In Progress* ao começar.
- **Ligue o PR à issue**: escreva `Closes #N` na descrição do PR. No merge, a issue fecha e o card vai para *Done* sozinho.
- **Os testes rodam sozinhos no PR** (GitHub Actions). Só peça revisão quando estiverem ✅.
- **Nunca faça commit direto na `master`.** Tudo entra por PR, com ao menos uma revisão de outro colega.
- **PRs pequenos e com um único assunto**, porque são mais fáceis de revisar e geram menos conflitos.
- **Não crie pastas de versão** (`v1/`, `v2/`, `copia/`...). O Git já guarda as versões. Para marcar uma versão importante, use uma tag: `git tag v1.0 && git push --tags`.
- **Não versione arquivos gerados** (`__pycache__`, `.rar`, `logs/`).

## 2. Onde mexer (divisão por módulos)

O código fica em `src/ic_robo/`. Como cada arquivo tem uma responsabilidade,
várias pessoas podem trabalhar em paralelo sem conflitos:

| Área | Arquivos | Exemplo de tarefa |
| :--- | :--- | :--- |
| Lógica paraconsistente | `nucleo/logica_paraconsistente.py` | Implementar a CNAPpa |
| Sensoriamento | `nucleo/ambiente.py` (+ novo `nucleo/sensoriamento.py`) | Sensores com ruído e graus intermediários |
| Planejamento | `nucleo/planejador.py`, `nucleo/movimentos.py` | Novos critérios de escolha |
| Execução | `nucleo/simulacao.py`, `nucleo/reconstrucao.py` | Registro de experimentos |
| Controle da tela | `sessao.py` | Novas ações de botão (vale para desktop E web) |
| Interface gráfica | `interface/*.py` | Melhorar o desenho e os painéis |
| Versão web | `web/` (`index.html`, `estilo.css`, `app.js`, `ponte.py`) | Ajustar a página online |
| Console | `console/app.py` | Novos comandos de terminal |
| Parâmetros | `nucleo/configuracao.py`, `interface/tema.py` | Ajustar NC, LE, cores |
| Documentação | `docs/`, `README.md` | Explicar os resultados |

Regra de ouro: **`nucleo/` e `sessao.py` nunca importam `tkinter`.** Eles rodam
no navegador (Pyodide), que não tem Tkinter; o `tests/test_web.py` falha se isso
for quebrado.

Ao mudar algo que aparece na tela, lembre que existem **duas interfaces**
(desktop em `interface/` e web em `web/`). A lógica fica em `sessao.py`, que
as duas compartilham.

Prévia local da versão web: `python web/montar_site.py` e depois
`python -m http.server -d _site 8000`.

## 3. Testes

```bash
python -m unittest discover -s tests
```

- `tests/test_nucleo.py`: testes unitários das peças do núcleo.
- `tests/test_equivalencia_bloco1.py`: garante que o comportamento é igual ao
  do **Bloco 1** (a versão de referência). Se você **mudar o algoritmo de
  propósito**, esse teste vai falhar. Nesse caso, explique a mudança no PR e
  ajuste ou remova o teste em comum acordo com a equipe.

Ao adicionar uma funcionalidade, inclua pelo menos um teste em `tests/`.

## 4. Publicar uma versão (Release com .exe)

Com a `master` atualizada e os testes passando:

```bash
git checkout master
git pull
git tag v1.0.0          # siga MAIOR.MENOR.CORREÇÃO
git push origin v1.0.0
```

O workflow `.github/workflows/release.yml` roda os testes, gera o `IC-Robo.exe`
com PyInstaller e publica tudo na aba **Releases**. O progresso aparece na aba
**Actions**.

## 5. Estilo do código

- Nomes e comentários em **português**, seguindo os termos da tese (μ, λ, CNAPa, NC, LE...).
- Toda classe e toda função pública devem ter uma docstring explicando **o que faz e por quê**.
- Parâmetros ajustáveis ficam em `configuracao.py` (algoritmo) ou `tema.py` (aparência), nunca soltos no código.
- Mensagens de commit no formato `area: o que mudou` (ex.: `interface: corrige botão Parar`).
