import logging
from collections.abc import Callable

import torch
from config.settings import settings
from transformers import AutoModelForCausalLM, AutoTokenizer

from core.lexico import VERBOS_COPULATIVOS
from core.modelos import Chunks
from core.modelos.enunciado import FraseGenerada

logger = logging.getLogger(__name__)

BONUS_VOZ_PASIVA = 1.0
BONUS_COPULATIVA = 2.5
BONUS_PRON_IMPERSONAL = 1.0

class EvaluadorNaturalidad:
    """
    Evalúa y elige la mejor frase usando GPT-2 de forma perezosa (Lazy Loading).
    Aplica reglas sintácticas para ajustar puntajes cuando hay PROPN/PRON.
    """

    def __init__(self, mostrar_logs: bool = True):
        self.mostrar_logs = mostrar_logs
        self.tokenizador = None
        self.modelo = None

    # -------------------------------------------------------------------------
    # CARGA DEL MODELO
    # -------------------------------------------------------------------------

    def _cargar_modelo_si_es_necesario(self) -> None:
        """
        Carga GPT-2 solo la primera vez que se necesita (Lazy Loading).
        """
        if self.modelo is None:
            if self.mostrar_logs:
                logger.info("🔄 Cargando modelo GPT-2 por primera vez: %s...", settings.GPT2_MODEL)

            self.tokenizador = AutoTokenizer.from_pretrained(settings.GPT2_MODEL)
            self.modelo = AutoModelForCausalLM.from_pretrained(settings.GPT2_MODEL)
            self.modelo.eval()

            if self.mostrar_logs:
                logger.info("✅ Modelo GPT-2 cargado en memoria correctamente.")

    def precargar_modelo(self) -> None:
        """Carga GPT-2 en memoria para que la primera evaluación no espere."""
        self._cargar_modelo_si_es_necesario()

    # -------------------------------------------------------------------------
    # PUNTO DE ENTRADA PRINCIPAL
    # -------------------------------------------------------------------------

    def elegir_mejor_frase(self, frases: list[FraseGenerada], chunks: Chunks) -> FraseGenerada | None:
        """
        Elige la mejor frase. Si solo hay una, la devuelve sin cargar GPT-2.
        Si hay varias, GPT-2 puntúa y se aplican reglas sintácticas si hay PROPN/PRON.
        """
        if not frases:
            return None

        if len(frases) == 1:
            if self.mostrar_logs:
                logger.info("💡 Solo hay una opción disponible. Saltando evaluación de GPT-2.")
            return frases[0]

        # Puntuar todas las frases con GPT-2
        self._cargar_modelo_si_es_necesario()
        self._puntuar_frases(frases)

        # Aplicar bonus si hay PROPN/PRON y alguna regla aplica
        if self._hay_nombre_propio(chunks):
            self._aplicar_bonus_si_aplica_regla(frases, chunks)

        # Los puntajes de GPT-2 son negativos (-loss); nunca usar `or 0.0` porque 0.0 superaría
        # a cualquier puntaje real (y además 0.0 es falso en Python). -inf es menor que todo float.
        mejor_frase = max(
            frases,
            key=lambda f: (
                f.puntaje_naturalidad
                if f.puntaje_naturalidad is not None
                else float("-inf")
            ),
        )
        return mejor_frase

    # -------------------------------------------------------------------------
    # PUNTUACIÓN GPT-2
    # -------------------------------------------------------------------------

    def _puntuar_frases(self, frases: list[FraseGenerada]) -> None:
        """Asigna puntaje base a todas las candidatas antes de aplicar bonus."""
        for frase in frases:
            puntaje = self._medir_naturalidad(frase.texto)
            # Cada candidata se puntúa antes de aplicar bonus.
            frase.puntaje_naturalidad = puntaje

            if self.mostrar_logs:
                texto_corto = frase.texto[:50].ljust(50)
                logger.info("📝 '%s' → Score: %.4f", texto_corto, puntaje)

    def _medir_naturalidad(self, texto: str) -> float:
        """
        Mide la naturalidad de un texto con GPT-2.
        Retorna el puntaje de naturalidad (más alto = más natural).
        """
        # Garantizado por elegir_mejor_frase, que llama antes a _cargar_modelo_si_es_necesario().
        assert self.tokenizador is not None and self.modelo is not None, (
            "GPT-2 debe cargarse antes de medir naturalidad"
        )
        entrada_tokenizada = self.tokenizador(texto, return_tensors="pt")

        with torch.no_grad():
            resultados = self.modelo(
                **entrada_tokenizada,
                labels=entrada_tokenizada["input_ids"]
            )
            puntaje_naturalidad = -resultados.loss.item()

        return puntaje_naturalidad

    # -------------------------------------------------------------------------
    # DETECCIÓN DE PROPN/PRON
    # -------------------------------------------------------------------------

    def _hay_nombre_propio(self, chunks: Chunks) -> bool:
        """
        Verifica si hay algún PROPN o PRON en las frases nominales.
        """
        return any(fn.es_propio for fn in chunks.fn)

    def _obtener_textos_propios(self, chunks: Chunks) -> list[str]:
        """
        Retorna los textos de las FNs que son PROPN o PRON.
        """
        return [fn.texto for fn in chunks.fn if fn.es_propio]

    # -------------------------------------------------------------------------
    # ORQUESTADOR DE REGLAS
    # -------------------------------------------------------------------------

    def _aplicar_bonus_si_aplica_regla(self, frases: list[FraseGenerada], chunks: Chunks) -> None:
        """
        Evalúa las reglas en orden y suma el bonus a la frase donde el PROPN/PRON
        está al final. Solo aplica la primera regla que coincida.
        """
        # El orden es significativo: la primera condición verdadera gana.
        reglas: list[tuple[Callable[[Chunks], bool], float]] = [
            (self._condicion_voz_pasiva, BONUS_VOZ_PASIVA),
            (self._condicion_copulativa, BONUS_COPULATIVA),
            (self._condicion_pronombre_impersonal, BONUS_PRON_IMPERSONAL),
        ]

        for condicion, bonus in reglas:
            if condicion(chunks):
                self._bonificar_frase_con_propio_al_final(frases, chunks, bonus)
                return

    # -------------------------------------------------------------------------
    # PREDICADOS DE REGLAS SINTÁCTICAS
    # -------------------------------------------------------------------------

    @staticmethod
    def _condicion_voz_pasiva(chunks: Chunks) -> bool:
        """
        Requiere dos elementos en verbo_pre y la preposición exacta "por".
        Ej.: "el perro fue encontrado por José" → el agente va al final.
        """
        verbo = chunks.verbo_pre
        tiene_aux_participio = len(verbo) >= 2
        tiene_por = "por" in verbo
        return tiene_aux_participio and tiene_por

    @staticmethod
    def _condicion_copulativa(chunks: Chunks) -> bool:
        """
        Verbo copulativo ("es", "parece") y la preposición exacta "de".
        Ej.: "el libro es de Juan" → el complemento va al final.
        """
        verbo = chunks.verbo_pre

        tiene_copulativo = any(v.lower() in VERBOS_COPULATIVOS for v in verbo)
        tiene_de = "de" in verbo
        return tiene_copulativo and tiene_de

    @staticmethod
    def _condicion_pronombre_impersonal(chunks: Chunks) -> bool:
        """
        Pronombre impersonal y la preposición exacta "a".
        Ej.: "le di el libro a María" → el destinatario va al final.
        """
        tiene_pron_imp = len(chunks.pron_imp) > 0
        tiene_a = "a" in chunks.verbo_pre
        return tiene_pron_imp and tiene_a

    # -------------------------------------------------------------------------
    # APLICACIÓN DEL BONUS
    # -------------------------------------------------------------------------

    def _bonificar_frase_con_propio_al_final(self, frases: list[FraseGenerada], chunks: Chunks, bonus: float) -> None:
        """
        Suma el bonus al puntaje existente de cada candidata que termina en PROPN/PRON.
        """
        textos_propios = self._obtener_textos_propios(chunks)

        for frase in frases:
            palabras = frase.texto.strip().split()
            ultima_palabra = palabras[-1] if palabras else ""

            if ultima_palabra in textos_propios:
                # elegir_mejor_frase puntúa todas las candidatas antes de aplicar reglas, por eso aquí ya tienen puntaje.
                assert frase.puntaje_naturalidad is not None, (
                    "La frase debe estar puntuada antes de aplicar bonus"
                )
                # El bonus se suma al puntaje base de la candidata; no lo reemplaza.
                frase.puntaje_naturalidad += bonus
                if self.mostrar_logs:
                    logger.info("✅ Bonus (%s) aplicado a: '%s'", bonus, frase.texto)
