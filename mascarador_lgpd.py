# =====================================================================
# MÓDULO DE MASCARAMENTO LGPD (Minimização de Dados)
# =====================================================================
import re
from typing import Dict, Tuple

class MascaradorLGPD:
    def __init__(self):
        # Padrões comuns de dados pessoais brasileiros
        self.padroes = {
            "CPF": r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b",
            "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
            "TELEFONE": r"\b(?:\+?55\s?)?(?:\(?\d{2}\)?\s?)?(?:9\d{4}|\d{4})-?\d{4}\b",
            "MATRICULA": r"\bRA[:\s-]?\d{5,10}\b|\b\d{8,10}\b"
        }

    def mascarar(self, texto: str) -> Tuple[str, Dict[str, str]]:
        mapa_reverso: Dict[str, str] = {}
        texto_limpo = texto

        for tipo, regex in self.padroes.items():
            matches = list(re.finditer(regex, texto_limpo, flags=re.IGNORECASE))
            # Substitui de trás para frente para não alterar os índices da string
            for idx, match in reversed(list(enumerate(matches, start=1))):
                valor_original = match.group(0)
                token = f"[{tipo}_{idx}]"
                mapa_reverso[token] = valor_original
                texto_limpo = texto_limpo[:match.start()] + token + texto_limpo[match.end():]

        return texto_limpo, mapa_reverso

    def desmascarar(self, texto: str, mapa_reverso: Dict[str, str]) -> str:
        texto_final = texto
        for token, valor_original in mapa_reverso.items():
            texto_final = texto_final.replace(token, valor_original)
        return texto_final