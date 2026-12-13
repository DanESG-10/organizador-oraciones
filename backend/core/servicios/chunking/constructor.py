"""Fachada que construye los chunks de una oración.

Llama a cada paso del armado en un orden fijo, porque cada uno depende de los tokens
que los anteriores ya consumieron. No contiene la lógica de clasificación: esa vive en
los módulos de esta carpeta.
"""

from core.modelos.chunks import Chunks
from core.modelos.token_datos import Token
from core.servicios.chunking.actantes import (
    agregar_det_huerfano,
    agregar_frases_nominales,
    agregar_nombres_propios,
    agregar_nouns_sin_articulos,
    agregar_pronombres_impersonales,
    extraer_determinantes,
)
from core.servicios.chunking.ambiguedad import (
    detectar_ambiguedad,
    procesar_ambiguedad,
)
from core.servicios.chunking.estado import EstadoOracion
from core.servicios.chunking.modificadores import agregar_adjetivos, agregar_adverbios
from core.servicios.chunking.verbo import agregar_preposiciones, agregar_verbo
from core.servicios.validar_concor import ValidarConcordancia


class ConstructorDeChunks:
    """
    Construye los chunks de una oración sin estado mutable compartido: puede
    vivir en app.state y usarse desde varios hilos a la vez sin mezclar datos.
    """

    def __init__(self):
        # El validador no conserva estado entre llamadas y puede compartirse.
        self.validador = ValidarConcordancia()

    def generar_chunks(self, tokens: list[Token]) -> Chunks:
        """
        Clasifica los tokens en grupos verbales, nominales y otros elementos.
        """
        # El estado se crea dentro del método para que cada oración tenga el suyo;
        # así el constructor puede compartirse entre hilos sin mezclar datos.
        estado = EstadoOracion()
        chunks = Chunks()

        # Cada paso marca los tokens que consume para que los siguientes no los dupliquen.
        agregar_verbo(estado, chunks, tokens)
        agregar_preposiciones(estado, chunks, tokens)

        # Se cuenta antes de marcar tokens como usados; después, los determinantes ya consumidos no se contarían.
        # Con 2 o más determinantes los adjetivos se validan contra dos frases nominales; con menos, contra una.
        _, estado.total_dets = extraer_determinantes(estado, tokens)

        hay_amb, det_info, nouns, adjs = detectar_ambiguedad(estado, self.validador, tokens)

        # detectar_ambiguedad solo devuelve hay_amb=True junto a una tupla (i_det, det), nunca None.
        if hay_amb and det_info is not None:
            procesar_ambiguedad(estado, chunks, det_info, nouns, adjs)
        else:
            agregar_frases_nominales(estado, self.validador, chunks, tokens)
            agregar_det_huerfano(estado, self.validador, chunks, tokens)
            agregar_nouns_sin_articulos(estado, chunks, tokens)

        # Se reservan primero para que "se", "me" y "le" no se clasifiquen también
        # como actantes propios.
        agregar_pronombres_impersonales(estado, chunks, tokens)
        agregar_nombres_propios(estado, chunks, tokens)
        agregar_adjetivos(estado, self.validador, chunks, tokens)
        agregar_adverbios(estado, chunks, tokens)
        return chunks
