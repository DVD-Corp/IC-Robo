"""Testes da versão web (web/).

O navegador (Pyodide) não tem Tkinter. Por isso a ponte é testada em um
processo Python separado onde `import tkinter` é PROIBIDO: se algum módulo
enviado ao site depender de Tkinter, o teste falha.
"""

import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

import contexto

sys.path.insert(0, str(contexto.RAIZ / "web"))
import montar_site  # noqa: E402

from ic_robo.nucleo import cenarios  # noqa: E402
from ic_robo.nucleo.ambiente import Ambiente  # noqa: E402
from ic_robo.nucleo.reconstrucao import NOVO_CICLO, ReconstrucaoPorCiclos  # noqa: E402

ROTEIRO = textwrap.dedent("""
    import json, sys
    sys.modules["tkinter"] = None          # como no navegador: sem Tkinter
    sys.path.insert(0, sys.argv[1])
    import ponte

    saida = {}
    r = json.loads(ponte.iniciar("a", "0", "0", "0"))
    saida["aviso_invalido"] = r.get("aviso")

    r = json.loads(ponte.exemplo())
    saida["campos"] = r["campos"]
    r = json.loads(ponte.iniciar(*map(str, r["campos"])))
    saida["iniciou"] = r["continuar"]
    passos = 0
    while r["continuar"]:
        r = json.loads(ponte.passo())
        passos += 1
    saida["status"] = r["status"]
    saida["trilha"] = r["estado"]["trilha"]
    saida["passos"] = passos

    texto = json.loads(ponte.exportar())["arquivo"]
    ponte.resetar()
    ponte.limpar()
    r = json.loads(ponte.importar(texto, "[]"))
    saida["reimportados"] = len(r["estado"]["obstaculos"])
    r = json.loads(ponte.importar(texto, "[[0, 3]]"))
    saida["aviso_conflito"] = r.get("aviso")
    print(json.dumps(saida))
""")


class TestSiteWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.site = Path(cls._tmp.name) / "site"
        cls.manifesto = montar_site.montar(cls.site)

        roteiro = Path(cls._tmp.name) / "roteiro.py"
        roteiro.write_text(ROTEIRO, encoding="utf-8")
        processo = subprocess.run(
            [sys.executable, str(roteiro), str(cls.site / "py")],
            capture_output=True, text=True, encoding="utf-8")
        if processo.returncode != 0:
            raise AssertionError(processo.stderr)
        cls.saida = json.loads(processo.stdout)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_site_tem_pagina_e_manifesto(self):
        for nome in ("index.html", "estilo.css", "app.js", ".nojekyll", "py/manifest.json"):
            self.assertTrue((self.site / nome).exists(), nome)
        for relativo in self.manifesto:
            self.assertTrue((self.site / "py" / relativo).exists(), relativo)

    def test_interface_tkinter_nao_vai_para_o_site(self):
        self.assertFalse(any("interface" in p or "console" in p for p in self.manifesto))

    def test_exemplo_da_taca_igual_ao_desktop(self):
        ex = cenarios.EXEMPLO_TACA
        amb = Ambiente()
        amb.substituir_obstaculos(ex["obstaculos"])
        rec = ReconstrucaoPorCiclos(amb, ex["origem"], ex["destino"])
        while True:
            rec.simulacao.executar()
            if rec.concluir_ciclo().status != NOVO_CICLO:
                break

        self.assertTrue(self.saida["iniciou"])
        self.assertTrue(self.saida["status"].startswith("Loop concluído"), self.saida["status"])
        self.assertEqual([tuple(p) for p in self.saida["trilha"]], rec.rota_final)

    def test_avisos_e_importacao(self):
        self.assertEqual(self.saida["aviso_invalido"]["titulo"], "Dados inválidos")
        self.assertEqual(self.saida["reimportados"], len(cenarios.EXEMPLO_TACA["obstaculos"]))
        self.assertEqual(self.saida["aviso_conflito"]["titulo"], "Posição ocupada")


if __name__ == "__main__":
    unittest.main()
