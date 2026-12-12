"""Células Neurais Artificiais Paraconsistentes (CNAPs).

Referência: Tese de Doutorado de Cláudio R. Torres (2010), seção 3, e
docs/notas-estudo/Celulas_Neurais_Artificiais_Paraconsistentes.pdf.

Notação usada no código:
    mu   (μ) -> grau de evidência FAVORÁVEL à proposição
    lamb (λ) -> grau de evidência CONTRÁRIA à proposição
              ("lambda" é palavra reservada do Python, por isso "lamb")
"""

from .configuracao import FTC, FTCT


def _validar_intervalo(nome, valor):
    """Garante que um grau de evidência/fator está no intervalo [0, 1]."""
    if not 0.0 <= valor <= 1.0:
        raise ValueError(f"{nome} deve estar entre 0 e 1.")


class CNAPa:
    """Célula Neural Artificial Paraconsistente de ANALÍTICA (CNAPa).

    Recebe μ e λ e devolve o grau de evidência resultante (μE), aplicando a
    condição de controle definida pelos fatores FTC e FTCT.
    """

    def __init__(self, ftct=FTCT, ftc=FTC):
        _validar_intervalo("ftct", ftct)
        _validar_intervalo("ftc", ftc)
        self.ftct = ftct
        self.ftc = ftc

    # Equações (3.10) a (3.13): valores de controle. São propriedades para
    # continuarem corretos mesmo se ftc/ftct forem alterados depois.
    @property
    def vcve(self):
        """Valor de Controle de Veracidade."""
        return (1.0 + self.ftc) / 2.0

    @property
    def vcfa(self):
        """Valor de Controle de Falsidade."""
        return (1.0 - self.ftc) / 2.0

    @property
    def vcic(self):
        """Valor de Controle de Inconsistência."""
        return (1.0 + self.ftct) / 2.0

    @property
    def vcpa(self):
        """Valor de Controle de Paracompleteza."""
        return (1.0 - self.ftct) / 2.0

    def analisar(self, mu, lamb):
        """Executa a CNAPa conforme as equações (3.10) a (3.21) da tese.

        Retorna um dicionário com todos os valores intermediários, útil para
        depuração e para exibir os cálculos na interface. As chaves mais
        usadas são:
            "mu_e" (= "s1") -> grau de evidência resultante após o controle
            "phi_e" (= "s2") -> intervalo de evidência resultante
        """
        _validar_intervalo("mu", mu)
        _validar_intervalo("lamb", lamb)

        # Equações (3.14), (3.15), (3.17) e (3.19).
        grau_certeza = mu - lamb                 # Gc  ∈ [-1, 1]
        grau_contradicao = mu + lamb - 1.0       # Gct ∈ [-1, 1]
        mu_e_bruto = (grau_certeza + 1.0) / 2.0  # μE antes do controle
        mu_ctr = (mu + lamb) / 2.0               # μ de contradição
        phi_e = 1.0 - abs(grau_contradicao)      # φE

        # Condição de controle da saída S1 (página 67 da tese). Quando ela
        # não é satisfeita, a saída é indefinida (0,5).
        condicao_controle = (
            self.vcic > mu_ctr > self.vcpa
            and (self.vcve <= mu_e_bruto or mu_e_bruto <= self.vcfa)
        )
        mu_e = mu_e_bruto if condicao_controle else 0.5

        return {
            "gc": grau_certeza,
            "gct": grau_contradicao,
            "mu_ctr": mu_ctr,
            "mu_e_bruto": mu_e_bruto,
            "phi_e": phi_e,
            "vcve": self.vcve,
            "vcfa": self.vcfa,
            "vcic": self.vcic,
            "vcpa": self.vcpa,
            "condicao_controle": condicao_controle,
            "s1": mu_e,
            "s2": phi_e,
            "mu_e": mu_e,
        }

    def analisar_rede(self, evidencias):
        """Encadeia CNAPas: resultado = CNAPa(...CNAPa(e0, e1)..., en).

        Lista vazia devolve 1.0 (sem informação = tratar como bloqueado).

        ATENÇÃO (ver docs/Sugestoes_Melhoria.md): aqui a evidência da célula
        seguinte entra como λ (evidência contrária). Com FTCT = 1, uma
        janela totalmente livre [0, 0, 0] resulta em 0,75 e não em 0.
        """
        if not evidencias:
            return 1.0

        resultado = evidencias[0]
        for evidencia in evidencias[1:]:
            resultado = self.analisar(resultado, evidencia)["mu_e"]
        return resultado


class CNAPmax:
    """Célula Neural Artificial Paraconsistente de MAXIMIZAÇÃO (CNAPmax).

    Funciona como um operador lógico OU: devolve a MAIOR das duas evidências.
    """

    def analisar(self, mu_a, mu_b):
        """Compara duas evidências e devolve a maior.

        Pela tese: μE = (μa - μb + 1) / 2; se μE >= 0,5 a saída é μa,
        senão μb. Matematicamente isso equivale a max(μa, μb); a fórmula
        foi mantida para ficar fiel ao material de referência.
        """
        mu_e = (mu_a - mu_b + 1) / 2
        return mu_a if mu_e >= 0.5 else mu_b

    def analisar_rede(self, evidencias):
        """Aplica a CNAPmax em cadeia: maior evidência da lista (0.0 se vazia)."""
        if not evidencias:
            return 0.0

        resultado = evidencias[0]
        for evidencia in evidencias[1:]:
            resultado = self.analisar(resultado, evidencia)
        return resultado
