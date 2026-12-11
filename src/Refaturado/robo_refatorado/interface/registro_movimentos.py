"""Registra eventos da simulação em JSON Lines para análise posterior."""

import json
from datetime import datetime, timezone
from pathlib import Path


class RegistroMovimentos:
    def __init__(self, pasta=None):
        raiz = Path(__file__).resolve().parents[2]
        self.pasta = Path(pasta) if pasta else raiz / "logs" / "movimentacoes"
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.arquivo = self.pasta / f"movimentos-{datetime.now():%Y%m%d-%H%M%S}.jsonl"

    def registrar(self, evento, **dados):
        linha = {"data_hora_utc": datetime.now(timezone.utc).isoformat(),
                 "evento": evento, **dados}
        with self.arquivo.open("a", encoding="utf-8") as destino:
            destino.write(json.dumps(linha, ensure_ascii=False, default=str) + "\n")
