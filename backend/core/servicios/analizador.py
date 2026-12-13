"""Convierte el texto de entrada en tokens con categoría gramatical, género y número.

Usa spaCy para etiquetar cada palabra y una tabla propia para corregir las etiquetas
que spaCy asigna mal. No agrupa palabras en frases ni decide su orden.
"""
import logging

import spacy
from config.settings import settings

from core.lexico import CORRECCIONES_POS
from core.modelos.token_datos import Token

logger = logging.getLogger(__name__)


class Analizador:
    def __init__(self):
        """
        Inicializa el analizador léxico cargando el modelo de spaCy.
        """
        logger.info("🔄 Cargando modelo spaCy: %s...", settings.SPACY_MODEL)
        self.nlp = spacy.load(settings.SPACY_MODEL, exclude=["parser", "ner"])
        logger.info("✅ Modelo spaCy cargado correctamente")

    def extraer_token(self, palabra: str) -> Token:
        """
        Analiza una palabra con spaCy rodeada por marcadores para darle contexto.
        """
        doc = self.nlp(f"x {palabra} x")
        # Los marcadores ocupan los extremos; la palabra original queda en posición 1.
        token = doc[1]
        morph_dict = token.morph.to_dict()
        return Token(
            texto= token.text,
            pos= token.pos_,
            gen= morph_dict.get("Gender"),
            num= morph_dict.get("Number")
        )
    def _aplicar_correcciones_pos(self, token: Token) -> Token:
        """
        Corrige etiquetas POS configuradas para palabras que spaCy clasifica mal.
        """
        palabra_lower = token.texto.lower()
        if palabra_lower in CORRECCIONES_POS:
            c = CORRECCIONES_POS[palabra_lower]
            return Token(
                texto= token.texto,
                pos= c["pos"],
                gen= c.get("gen"),
                num= c.get("num")
            )
        return token

    def analizar_oracion(self, oracion: str) -> list[Token]:
        """
        Analiza cada palabra de la oración y devuelve sus tokens corregidos.
        """
        frase = oracion.split()
        tokens = []

        for palabra in frase:
            token = self.extraer_token(palabra)

            token = self._aplicar_correcciones_pos(token)

            tokens.append(token)

        return tokens
