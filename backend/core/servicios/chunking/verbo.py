"""Detecta el verbo de la oración y las preposiciones que se guardan junto a él.

Cubre auxiliar con participio, verbo simple, formas no personales y sustantivos con
valor verbal. No toca sustantivos, adjetivos ni la ambigüedad entre actantes.
"""
from core.lexico import (
    PREPOSICIONES_ESPECIALES,
    SUSTANTIVOS_VERBALES,
    TERMINACIONES_GERUNDIO,
    TERMINACIONES_INFINITIVO,
    TERMINACIONES_NO_PERSONALES,
    es_participio,
)
from core.modelos.chunks import Chunks
from core.modelos.token_datos import Token
from core.servicios.chunking.estado import EstadoOracion


def agregar_verbo(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> None:
    """
    Busca primero AUX + participio, luego un verbo simple o no personal y,
    por último, un sustantivo verbal.
    """
    # Un auxiliar necesita un participio para formar el verbo compuesto.
    aux_idx = _buscar_auxiliar(estado, chunks, tokens)
    if aux_idx is not None:
        _buscar_participio(estado, chunks, tokens)
        _buscar_gerundio_o_infinitivo(estado, chunks, tokens)
        return

    if _buscar_verbo_simple(estado, chunks, tokens):
        # Si encontró el simple, intentamos agregarle un gerundio acompañante
        # sin salir de la función todavía.
        _buscar_gerundio_o_infinitivo(estado, chunks, tokens)
        return

    # Si no hay verbo conjugado, intenta añadir una forma no personal.
    if _buscar_gerundio_o_infinitivo(estado, chunks, tokens):
        return

    # Si tampoco hay forma no personal, busca un sustantivo con valor verbal.
    if not chunks.tiene_verbo():
        _buscar_sustantivo_verbal(estado, chunks, tokens)

def _buscar_auxiliar(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> int | None:
    for i, token in enumerate(tokens):
        if token.pos == "AUX" and i not in estado.indices_usados:
            chunks.agregar_verbo(token.texto)
            chunks.verbo_num = token.num or None
            estado.indices_usados.add(i)
            return i
    return None

def _buscar_participio(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> None:
    """
    Busca participio después de AUX, priorizando POS VERB, NOUN y ADJ.
    """
    for pos_objetivo in ("VERB", "NOUN", "ADJ"):
        for i, token in enumerate(tokens):
            if i in estado.indices_usados:
                continue
            if es_participio(token.texto) and token.pos == pos_objetivo:
                chunks.agregar_verbo(token.texto)
                chunks.verbo_gen = token.gen or None
                estado.indices_usados.add(i)
                return

def _buscar_verbo_simple(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> bool:
    """
    Añade el primer verbo conjugado libre y devuelve si encontró uno.
    """
    for i, token in enumerate(tokens):
        if token.pos == "VERB" and i not in estado.indices_usados:
            texto_min = token.texto.lower()

            # Las formas no personales no ocupan el lugar del verbo conjugado.
            if texto_min.endswith(TERMINACIONES_NO_PERSONALES):
                continue

            chunks.agregar_verbo(token.texto)
            chunks.verbo_num = token.num or None
            estado.indices_usados.add(i)
            return True
    return False

def _buscar_sustantivo_verbal(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> None:
    """
    Busca sustantivos verbales; el llamador garantiza que no hay verbo.
    """
    for i, token in enumerate(tokens):
        if i in estado.indices_usados:
            continue

        if token.texto.lower() in SUSTANTIVOS_VERBALES:
            chunks.agregar_verbo(token.texto)
            chunks.verbo_num = "Sing"
            estado.indices_usados.add(i)
            return

def _buscar_gerundio_o_infinitivo(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> bool:
    """
    Busca un verbo gerundio o infinitivo. Devuelve True si encontró uno.
    """
    for i, token in enumerate(tokens):
        if i in estado.indices_usados:
            continue

        texto_min = token.texto.lower()
        es_gerundio = texto_min.endswith(TERMINACIONES_GERUNDIO)
        es_infinitivo = texto_min.endswith(TERMINACIONES_INFINITIVO)

        if (es_gerundio or es_infinitivo) and token.pos in ["VERB", "AUX"]:
            chunks.agregar_verbo(token.texto)
            estado.indices_usados.add(i)
            return True
    return False

# PREPOSICIONES
def agregar_preposiciones(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> None:
    """
    Añade al verbo la primera preposición libre de la oración; solo se añade una.
    Cuenta como preposición una palabra etiquetada ADP, o una etiquetada NOUN que figure en PREPOSICIONES_ESPECIALES.
    """
    for i, token in enumerate(tokens):
        if i in estado.indices_usados:
            continue

        es_prepo = token.pos == "ADP" or (
            token.pos == "NOUN"
            and token.texto.lower() in PREPOSICIONES_ESPECIALES
        )

        if es_prepo:
            chunks.agregar_verbo(token.texto)
            estado.indices_usados.add(i)
            break
