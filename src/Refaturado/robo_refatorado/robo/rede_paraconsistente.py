"""Analisadores CNAPa e CNAPmax conforme a versão de referência."""

from .configuracao import FTC, FTCT


class CNAPa:
    def __init__(self, ftct=FTCT, ftc=FTC):
        self.ftct = ftct
        self.ftc = ftc

    def analisar(self, mu, lamb):
        if not 0.0 <= mu <= 1.0 or not 0.0 <= lamb <= 1.0:
            raise ValueError("mu e lamb devem estar entre 0 e 1.")
        if not 0.0 <= self.ftct <= 1.0 or not 0.0 <= self.ftc <= 1.0:
            raise ValueError("ftct e ftc devem estar entre 0 e 1.")
        vcve, vcfa = (1 + self.ftc) / 2, (1 - self.ftc) / 2
        vcic, vcpa = (1 + self.ftct) / 2, (1 - self.ftct) / 2
        gc, gct = mu - lamb, mu + lamb - 1
        mu_e_bruto, mu_ctr = (gc + 1) / 2, (mu + lamb) / 2
        phi_e = 1 - abs(gct)
        controle = vcic > mu_ctr > vcpa and (vcve <= mu_e_bruto or mu_e_bruto <= vcfa)
        mu_e = mu_e_bruto if controle else 0.5
        return {"gc": gc, "gct": gct, "mu_ctr": mu_ctr, "mu_e_bruto": mu_e_bruto,
                "phi_e": phi_e, "vcve": vcve, "vcfa": vcfa, "vcic": vcic,
                "vcpa": vcpa, "condicao_controle": controle, "s1": mu_e,
                "s2": phi_e, "mu_e": mu_e}


class CNAPmax:
    def analisar(self, mu_a, mu_b):
        return mu_a if (mu_a - mu_b + 1) / 2 >= 0.5 else mu_b

    def analisar_rede(self, evidencias):
        if not evidencias:
            return 0.0
        resultado = evidencias[0]
        for evidencia in evidencias[1:]:
            resultado = self.analisar(resultado, evidencia)
        return resultado
