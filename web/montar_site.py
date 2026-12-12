"""Monta a pasta do site (versão web) a partir de web/ e src/ic_robo/.

Uso (na raiz do repositório):

    python web/montar_site.py              # gera a pasta _site/
    python -m http.server -d _site 8000    # prévia em http://localhost:8000

O GitHub Actions (.github/workflows/site.yml) roda este mesmo script e
publica _site/ no GitHub Pages.

Só os módulos SEM Tkinter vão para o site: ic_robo/__init__.py,
ic_robo/sessao.py e ic_robo/nucleo/. A lista é gravada em py/manifest.json,
que o app.js lê para carregar os arquivos no Pyodide.
"""

import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "web"
PACOTE = RAIZ / "src" / "ic_robo"

ARQUIVOS_PAGINA = ["index.html", "estilo.css", "app.js"]


def modulos_python():
    """Caminhos (relativos a src/) dos .py que rodam no navegador."""
    arquivos = [PACOTE / "__init__.py", PACOTE / "sessao.py"]
    arquivos += sorted((PACOTE / "nucleo").glob("*.py"))
    return [p.relative_to(PACOTE.parent).as_posix() for p in arquivos]


def montar(destino):
    destino = Path(destino)
    if destino.exists():
        shutil.rmtree(destino)
    (destino / "py").mkdir(parents=True)

    for nome in ARQUIVOS_PAGINA:
        shutil.copy2(WEB / nome, destino / nome)

    manifesto = ["ponte.py"] + modulos_python()
    shutil.copy2(WEB / "ponte.py", destino / "py" / "ponte.py")
    for relativo in manifesto[1:]:
        alvo = destino / "py" / relativo
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PACOTE.parent / relativo, alvo)

    (destino / "py" / "manifest.json").write_text(
        json.dumps(manifesto, indent=2), encoding="utf-8")
    # Sem este arquivo o GitHub Pages ignora pastas que começam com "_".
    (destino / ".nojekyll").write_text("", encoding="utf-8")
    return manifesto


if __name__ == "__main__":
    pasta = sys.argv[1] if len(sys.argv) > 1 else RAIZ / "_site"
    arquivos = montar(pasta)
    print(f"Site montado em {pasta} ({len(arquivos)} arquivos Python).")
