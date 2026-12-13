"""Coordina en secuencia todas las etapas del procesamiento de una oración.

Encadena análisis léxico, armado de chunks, generación de candidatas y selección
de la mejor frase. No maneja concurrencia HTTP, rutas web ni respuestas JSON.
"""

from dataclasses import dataclass

from core.modelos.chunks import Chunks
from core.modelos.enunciado import FraseGenerada
from core.modelos.token_datos import Token
from core.servicios.analizador import Analizador
from core.servicios.chunking import ConstructorDeChunks
from core.servicios.evaluador_oraciones import EvaluadorNaturalidad
from core.servicios.generar_frases import GeneradorOraciones


@dataclass(frozen=True, slots=True)
class ResultadoAnalisis:
    """Agrupa el resultado de cada etapa para una oración procesada.

    Permite obtener la frase ganadora sin perder las salidas intermedias
    (tokens, chunks y lista completa de candidatas con sus puntajes).
    """

    tokens: list[Token]
    chunks: Chunks
    candidatas: list[FraseGenerada]
    mejor: FraseGenerada | None


class OrquestadorOraciones:
    """Punto de entrada único que encadena las cuatro capas del motor.

    Cada componente mantiene su responsabilidad aislada; esta clase solo fija
    el orden de ejecución para que todos los consumidores ejecuten exactamente
    la misma secuencia.
    """

    def __init__(
        self,
        *,
        analizador: Analizador | None = None,
        constructor_chunks: ConstructorDeChunks | None = None,
        generador: GeneradorOraciones | None = None,
        evaluador: EvaluadorNaturalidad | None = None,
        mostrar_logs_evaluador: bool = True,
    ) -> None:
        """Crea o recibe los componentes del motor una sola vez.

        Acepta instancias externas opcionales para poder sustituir componentes
        (por ejemplo, un evaluador simulado) sin modificar la clase. No precarga
        GPT-2 aquí: esa decisión queda en manos de quien llama.
        """
        self.analizador: Analizador = (
            analizador if analizador is not None else Analizador()
        )
        self.constructor_chunks: ConstructorDeChunks = (
            constructor_chunks
            if constructor_chunks is not None
            else ConstructorDeChunks()
        )
        self.generador: GeneradorOraciones = (
            generador if generador is not None else GeneradorOraciones()
        )
        self.evaluador: EvaluadorNaturalidad = (
            evaluador
            if evaluador is not None
            else EvaluadorNaturalidad(mostrar_logs=mostrar_logs_evaluador)
        )

    def precargar_modelo(self) -> None:
        """Carga GPT-2 en memoria para evitar latencia en la primera evaluación."""
        self.evaluador.precargar_modelo()

    def procesar(self, texto: str) -> ResultadoAnalisis:
        """Ejecuta las cuatro etapas en orden fijo sobre el texto de entrada.

        El evaluador puntúa las candidatas directamente sobre la lista devuelta
        por el generador, por lo que los puntajes quedan disponibles en
        `ResultadoAnalisis.candidatas`.
        """
        # 1. Etiquetado morfosintáctico y corrección de categorías POS.
        tokens = self.analizador.analizar_oracion(texto)
        # 2. Agrupación de tokens en verbo, frases nominales y modificadores.
        chunks = self.constructor_chunks.generar_chunks(tokens)
        # 3. Generación de candidatas ordenadas según reglas sintácticas.
        candidatas = self.generador.generar_frases(chunks)
        # 4. Selección de la mejor candidata (con carga perezosa de GPT-2 si hay varias).
        mejor = self.evaluador.elegir_mejor_frase(candidatas, chunks)
        return ResultadoAnalisis(
            tokens=tokens,
            chunks=chunks,
            candidatas=candidatas,
            mejor=mejor,
        )
