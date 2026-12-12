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
    Fachada sin estado mutable compartido: puede vivir en app.state y usarse
    desde varios hilos a la vez sin mezclar datos entre oraciones.
    """

    def __init__(self):
        # El validador no conserva estado entre llamadas y puede compartirse.
        self.validador = ValidarConcordancia()

    def generar_chunks(self, tokens: list[Token]) -> Chunks:
        # Un constructor por llamada evita compartir índices y contadores entre solicitudes.
        return _ConstructorPorOracion(self.validador).generar_chunks(tokens)


class _ConstructorPorOracion:
    """Construye los chunks de una oración con estado aislado de otras solicitudes."""

    def __init__(self, validador: ValidarConcordancia):
        self.validador = validador
        # Estos valores pertenecen a esta oración y no se comparten entre análisis simultáneos.
        self.estado = EstadoOracion()

    def generar_chunks(self, tokens: list[Token]) -> Chunks:
        """
        Clasifica los tokens en grupos verbales, nominales y otros elementos.
        """
        chunks = Chunks()

        # Cada etapa marca los tokens que consume para que las siguientes no los dupliquen.
        agregar_verbo(self.estado, chunks, tokens)
        agregar_preposiciones(self.estado, chunks, tokens)

        # Se cuenta antes de marcar tokens como usados; después, los determinantes ya consumidos no se contarían.
        # Con 2 o más determinantes los adjetivos se validan contra dos frases nominales; con menos, contra una.
        _, self.estado.total_dets = extraer_determinantes(self.estado, tokens)

        hay_amb, det_info, nouns, adjs = detectar_ambiguedad(self.estado, self.validador, tokens)

        # _detectar_ambiguedad solo devuelve hay_amb=True junto a una tupla (i_det, det), nunca None.
        if hay_amb and det_info is not None:
            procesar_ambiguedad(self.estado, chunks, det_info, nouns, adjs)
        else:
            agregar_frases_nominales(self.estado, self.validador, chunks, tokens)
            agregar_det_huerfano(self.estado, self.validador, chunks, tokens)
            agregar_nouns_sin_articulos(self.estado, chunks, tokens)

        # Se reservan primero para que "se", "me" y "le" no se clasifiquen también
        # como actantes propios.
        agregar_pronombres_impersonales(self.estado, chunks, tokens)
        agregar_nombres_propios(self.estado, chunks, tokens)
        agregar_adjetivos(self.estado, self.validador, chunks, tokens)
        agregar_adverbios(self.estado, chunks, tokens)
        return chunks
