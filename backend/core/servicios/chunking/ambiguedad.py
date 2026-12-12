"""Detecta un determinante con dos o más sustantivos compatibles.

Genera las combinaciones posibles de sujeto y objeto, con el adjetivo si lo hay.
No construye frases nominales normales ni coloca adjetivos sueltos.
"""

from core.modelos.chunks import Chunks, CombinacionAmbigua
from core.modelos.token_datos import Token
from core.servicios.chunking.actantes import extraer_determinantes
from core.servicios.chunking.estado import EstadoOracion
from core.servicios.validar_concor import ValidarConcordancia


def detectar_ambiguedad(
    estado: EstadoOracion, validador: ValidarConcordancia, tokens: list[Token]
) -> tuple[
    bool, tuple[int, Token] | None, list[tuple[int, Token]], list[tuple[int, Token]]
]:
    """
    Detecta si hay ambigüedad sintáctica.
    Ambigüedad: UN DET + DOS+ NOUNs compatibles
    Ejemplo: "el perro come pescado"

    Devuelve si hay ambigüedad, el determinante y las listas de nombres
    y adjetivos compatibles.
    """
    dets_ordenados, total_dets = extraer_determinantes(estado, tokens)

    # Debe haber exactamente 1 DET
    if total_dets != 1:
        return False, None, [], []

    i_det, det = dets_ordenados[0]

    # Buscar NOUNs compatibles con este DET
    nouns_compatibles = []
    for i, token in enumerate(tokens):
        if (
            token.pos == "NOUN"
            and i not in estado.indices_usados
            and validador.validar_concordancia([det], token)
        ):
            nouns_compatibles.append((i, token))

    # Debe haber 2 o más NOUNs
    if len(nouns_compatibles) <= 1:
        return False, None, [], []

    # Buscar ADJs compatibles con alguno de los NOUNs
    adjs_compatibles = []
    for i, token in enumerate(tokens):
        if token.pos == "ADJ" and i not in estado.indices_usados:
            for _, noun in nouns_compatibles:
                if validador.validar_concordancia([noun], token):
                    adjs_compatibles.append((i, token))
                    break

    return True, (i_det, det), nouns_compatibles, adjs_compatibles

def procesar_ambiguedad(estado: EstadoOracion, chunks: Chunks, det_info: tuple[int, Token],
    nouns_compatibles: list[tuple[int, Token]], adjs_compatibles: list[tuple[int, Token]],) -> None:
    """
    Genera alternativas de sujeto y objeto, incluyendo el adjetivo si existe.
    """
    i_det, det = det_info
    det_token = det.texto

    # Tomar los primeros 2 NOUNs
    (i_noun1, noun1), (i_noun2, noun2) = nouns_compatibles[0], nouns_compatibles[1]
    sus1, sus2 = noun1.texto, noun2.texto

    combinaciones: list[CombinacionAmbigua] = []

    if not adjs_compatibles:
        # 2 COMBINACIONES SIN ADJ
        combinaciones = [
            {"sujeto": f"{det_token} {sus1}", "objeto": sus2},
            {"sujeto": f"{det_token} {sus2}", "objeto": sus1},
        ]
    else:
        # 4 COMBINACIONES CON ADJ
        i_adj, adj = adjs_compatibles[0]
        adj_token = adj.texto

        combinaciones = [
            {"sujeto": f"{det_token} {sus1} {adj_token}", "objeto": sus2},
            {"sujeto": f"{det_token} {sus2} {adj_token}", "objeto": sus1},
            {"sujeto": f"{det_token} {sus1}", "objeto": f"{sus2} {adj_token}"},
            {"sujeto": f"{det_token} {sus2}", "objeto": f"{sus1} {adj_token}"},
        ]

        # El adjetivo ya forma parte de estas combinaciones y no debe añadirse otra vez.
        estado.indices_usados.add(i_adj)

    chunks.combinaciones_ambiguas = combinaciones

    # Estos tokens ya están representados en las combinaciones y no deben reutilizarse.
    estado.indices_usados.update([i_det, i_noun1, i_noun2])
