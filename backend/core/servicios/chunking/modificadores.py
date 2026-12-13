"""Coloca los adjetivos según cuántos determinantes tiene la oración y registra la negación.

Un adjetivo se une a la frase nominal con la que concuerda o queda suelto como predicativo.
No forma frases nominales ni detecta ambigüedad entre sustantivos.
"""

from core.lexico import ADVERBIOS_NEGACION
from core.modelos.chunks import Chunks
from core.modelos.token_datos import Token
from core.servicios.chunking.estado import EstadoOracion
from core.servicios.validar_concor import ValidarConcordancia


def agregar_adjetivos(estado: EstadoOracion, validador: ValidarConcordancia,
    chunks: Chunks, tokens: list[Token]) -> None:
    """Coordina la lógica de adjetivos según el número de DETs en la oración.
    - 2 DETs → _adj_dos_dets (valida contra fn1 y fn2)
    - 1 DET  → _adj_un_det  (valida contra fn1, depende de PROPN)
    """

    if estado.total_dets >= 2:
        _adj_dos_dets(estado, validador, chunks, tokens)
    else:
        _adj_un_det(estado, validador, chunks, tokens)


def _adj_dos_dets(
    estado: EstadoOracion,
    validador: ValidarConcordancia,
    chunks: Chunks,
    tokens: list[Token],
) -> None:
    """
    Cuando hay 2 DETs, busca ADJs y valida concordancia contra fn1 y fn2.
    - Concuerda con ambas  → 4 combinaciones ambiguas
    - Concuerda con una    → 2 combinaciones ambiguas
    - No concuerda con ninguna → chunks.adj (fallback)
    """
    # Las combinaciones de dos actantes requieren dos frases nominales.
    if len(chunks.fn) < 2:
        return

    fn1 = chunks.fn[0]
    fn2 = chunks.fn[1]

    for i, token in enumerate(tokens):
        if i in estado.indices_usados or token.pos != "ADJ":
            continue

        concuerda_fn1 = validador.validar_concordancia([fn1.to_token()], token)
        concuerda_fn2 = validador.validar_concordancia([fn2.to_token()], token)

        if concuerda_fn1 and concuerda_fn2:
            # 4 combinaciones: adj puede modificar cualquiera de las dos FNs
            chunks.combinaciones_ambiguas = [
                {"sujeto": f"{fn1.texto} {token.texto}", "objeto": fn2.texto},
                {"sujeto": f"{fn2.texto} {token.texto}", "objeto": fn1.texto},
                {"sujeto": fn1.texto, "objeto": f"{fn2.texto} {token.texto}"},
                {"sujeto": fn2.texto, "objeto": f"{fn1.texto} {token.texto}"},
            ]

        elif concuerda_fn1:
            # 2 combinaciones: adj solo modifica fn1
            chunks.combinaciones_ambiguas = [
                {"sujeto": f"{fn1.texto} {token.texto}", "objeto": fn2.texto},
                {"sujeto": fn2.texto, "objeto": f"{fn1.texto} {token.texto}"},
            ]

        elif concuerda_fn2:
            # 2 combinaciones: adj solo modifica fn2
            chunks.combinaciones_ambiguas = [
                {"sujeto": fn1.texto, "objeto": f"{fn2.texto} {token.texto}"},
                {"sujeto": f"{fn2.texto} {token.texto}", "objeto": fn1.texto},
            ]

        else:
            chunks.adj.append(token.texto)

        estado.indices_usados.add(i)

def _adj_un_det(
    estado: EstadoOracion,
    validador: ValidarConcordancia,
    chunks: Chunks,
    tokens: list[Token],
) -> None:
    """
    Cuando hay 1 DET, busca ADJs y decide dónde colocarlos:
    - Si hay más de 1 actante (NOUN + PROPN/PRON) → adj se adjunta al NOUN que concuerde
    - Si solo hay 1 actante → adj es predicativo, queda suelto en chunks.adj
    """
    if len(chunks.fn) < 1:
        return

    hay_mas_de_un_actante = len(chunks.fn) > 1

    for i, token in enumerate(tokens):
        if i in estado.indices_usados or token.pos != "ADJ":
            continue

        fn_objetivo = None
        if hay_mas_de_un_actante:
            for fn in chunks.fn:
                if fn.es_propio:
                    continue
                if validador.validar_concordancia([fn.to_token()], token):
                    fn_objetivo = fn
                    break

        if fn_objetivo:
            fn_objetivo.texto = f"{fn_objetivo.texto} {token.texto}"
        else:
            chunks.adj.append(token.texto)

        estado.indices_usados.add(i)

def agregar_adverbios(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> None:
    """
    Añade el primer adverbio de negación libre que aparece en la oración.
    """
    for i, token in enumerate(tokens):
        if i in estado.indices_usados:
            continue

        if token.pos == "ADV" and token.texto.lower() in ADVERBIOS_NEGACION:
            chunks.adv_negacion = token.texto
            estado.indices_usados.add(i)
            break
