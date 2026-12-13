"""Agrupa determinantes, sustantivos, pronombres y nombres propios en frases nominales.

Marca como usados los tokens que consume para que otras funciones del armado no los repitan.
No detecta ambigüedad ni coloca adjetivos.
"""
from core.lexico import JERARQUIA_CLITICOS, MAX_PRON_IMP
from core.modelos.chunks import Chunks
from core.modelos.token_datos import Token
from core.servicios.chunking.estado import EstadoOracion
from core.servicios.validar_concor import ValidarConcordancia


def extraer_determinantes(estado: EstadoOracion, tokens: list[Token]) -> tuple[list[tuple[int, Token]], int]:
    """
    Separa los determinantes libres entre los que tienen género y los que no.
    Devuelve la lista (primero los que tienen género) y el total de determinantes libres.
    """
    dets_indices = []
    for i, token in enumerate(tokens):
        if token.pos == "DET" and i not in estado.indices_usados:
            dets_indices.append((i, token))

    # Se separan por género porque el género de un determinante permite validar mejor la concordancia con el sustantivo.
    dets_con_genero = []
    dets_sin_genero = []

    for i, det in dets_indices:
        if det.tiene_gen():
            dets_con_genero.append((i, det))
        else:
            dets_sin_genero.append((i, det))

    # Los determinantes con género van primero para que condicionen la validación antes que los que no lo tienen.
    dets_ordenados = dets_con_genero + dets_sin_genero
    total_dets = len(dets_indices)

    return dets_ordenados, total_dets

def agregar_frases_nominales(estado: EstadoOracion, validador: ValidarConcordancia,
    chunks: Chunks, tokens: list[Token],) -> None:
    """
    Construye frases nominales DET + NOUN.
    Por cada DET busca el primer NOUN que concuerde.
    Prioridad: NOUNs con morfología completa primero, None/None al final.
    El validador decide si concuerdan según lo que tenga cada token.
    Si un NOUN termina en -s pero tiene num=Sing y no hay otro NOUN
    plural disponible, se permite que concuerde con DET plural.
    """
    dets_ordenados, _ = extraer_determinantes(estado, tokens)

    for i_det, det in dets_ordenados:
        if i_det in estado.indices_usados:
            continue

        # La ordenación estable conserva el orden original entre prioridades iguales.
        nouns_ordenados = sorted(
            [
                (i, t)
                for i, t in enumerate(tokens)
                if t.pos == "NOUN" and i not in estado.indices_usados
            ],
            key=lambda par: par[1].tiene_gen() + par[1].tiene_num(),
            reverse=True,
        )

        for i_noun, noun in nouns_ordenados:
            permitir_plural = _noun_puede_ser_plural(estado, noun, tokens, i_noun)

            if not validador.validar_concordancia([det], noun, permitir_plural):
                continue

            chunks.agregar_frase_nominal(
                texto=f"{det.texto} {noun.texto}",
                genero=noun.gen if noun.tiene_gen() else det.gen,
                numero=noun.num if noun.tiene_num() else det.num,
            )
            estado.indices_usados.add(i_det)
            estado.indices_usados.add(i_noun)
            break

def _noun_puede_ser_plural(estado: EstadoOracion, noun: Token, tokens: list[Token], i_noun: int) -> bool:
    """
    Determina si un NOUN que termina en -s pero tiene num=Sing
    puede tratarse como plural.
    Solo aplica si no hay otro NOUN disponible con num=Plur
    o que termine en -s que compita por el mismo DET.
    """
    # Una forma singular terminada en -s puede confundirse con un plural.
    if not noun.texto.lower().endswith("s"):
        return False
    if noun.num != "Sing":
        return False

    # Si hay otro sustantivo plural, no fuerces esta lectura para el actual.
    for i, token in enumerate(tokens):
        if token.pos != "NOUN" or i in estado.indices_usados or i == i_noun:
            continue
        if token.num == "Plur" or token.texto.lower().endswith("s"):
            return False  # Hay competencia, no forzar plural

    return True

def agregar_det_huerfano(estado: EstadoOracion,validador: ValidarConcordancia,
    chunks: Chunks, tokens: list[Token],) -> None:
    """
    Si quedó algún DET sin emparejar, busca un ADJ compatible.
    Cubre casos donde spaCy clasifica un sustantivo como ADJ.
    Ejemplo: "los químicos" → "químicos" etiquetado como ADJ
    Solo se activa si hay DETs sin usar Y no quedan NOUNs disponibles.
    Si aún hay NOUNs libres, el DET les pertenece a ellos.
    """
    # Si hay algún NOUN sin usar, no tocar ADJs
    hay_nouns_disponibles = any(
        token.pos == "NOUN" and i not in estado.indices_usados
        for i, token in enumerate(tokens)
    )
    if hay_nouns_disponibles:
        return

    for i_det, det in enumerate(tokens):
        if det.pos != "DET" or i_det in estado.indices_usados:
            continue

        for i_adj, adj in enumerate(tokens):
            if adj.pos != "ADJ" or i_adj in estado.indices_usados:
                continue

            if not validador.validar_concordancia([det], adj):
                continue

            chunks.agregar_frase_nominal(
                texto=f"{det.texto} {adj.texto}",
                genero=adj.gen if adj.tiene_gen() else det.gen,
                numero=adj.num if adj.tiene_num() else det.num,
            )
            estado.indices_usados.add(i_det)
            estado.indices_usados.add(i_adj)
            break

def agregar_nouns_sin_articulos(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> None:
    """
    Añade como actantes los sustantivos libres que no tienen determinante.
    """
    for i, token in enumerate(tokens):
        if i in estado.indices_usados:
            continue

        if token.pos == "NOUN":
            chunks.agregar_frase_nominal(
                texto=token.texto, genero=token.gen, numero=token.num
            )
            estado.indices_usados.add(i)

def agregar_pronombres_impersonales(estado: EstadoOracion, chunks: Chunks,
    tokens: list[Token]) -> None:
    """
    Reserva los clíticos reconocidos antes de clasificarlos como nombres propios.
    """
    # Recolectar todos los pronombres impersonales presentes (sin usar)
    candidatos = []
    for i, token in enumerate(tokens):
        if i in estado.indices_usados:
            continue
        if token.pos == "PRON" and token.texto.lower() in JERARQUIA_CLITICOS:
            candidatos.append((i, token))

    # Se eligen primero los clíticos que aparecen antes en JERARQUIA_CLITICOS.
    candidatos.sort(key=lambda x: JERARQUIA_CLITICOS.index(x[1].texto.lower()))
    seleccionados = candidatos[:MAX_PRON_IMP]

    for i, token in seleccionados:
        chunks.pron_imp.append(token.texto)
        estado.indices_usados.add(i)

def agregar_nombres_propios(estado: EstadoOracion, chunks: Chunks, tokens: list[Token]) -> None:
    """
    Agrega nombres propios y pronombres personales como actantes propios.

    Debe ejecutarse después de agregar_pronombres_impersonales, para que
    "se/me/le" no queden como Actante(es_propio=True).
    """
    for i, token in enumerate(tokens):
        if i in estado.indices_usados:
            continue

        # PROPN y PRON (él, ella, nosotros...) se tratan igual
        if token.pos in ("PROPN", "PRON"):
            chunks.agregar_frase_nominal(
                texto=token.texto,
                genero=token.gen or None,
                numero=token.num or None,
                es_propio=True,
            )
            estado.indices_usados.add(i)
