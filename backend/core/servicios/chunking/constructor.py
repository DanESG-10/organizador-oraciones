from core.lexico import (
    ADVERBIOS_NEGACION,
)
from core.modelos.chunks import Chunks, CombinacionAmbigua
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
        self._agregar_adjetivos(chunks, tokens)
        self._agregar_adverbios(chunks, tokens)

        return chunks

    # DETECCIÓN DE AMBIGÜEDAD
    def _detectar_ambiguedad(
        self, tokens: list[Token]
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
        dets_ordenados, total_dets = extraer_determinantes(self.estado, tokens)

        # Debe haber exactamente 1 DET
        if total_dets != 1:
            return False, None, [], []

        i_det, det = dets_ordenados[0]

        # Buscar NOUNs compatibles con este DET
        nouns_compatibles = []
        for i, token in enumerate(tokens):
            if (
                token.pos == "NOUN"
                and i not in self.estado.indices_usados
                and self.validador.validar_concordancia([det], token)
            ):
                nouns_compatibles.append((i, token))

        # Debe haber 2 o más NOUNs
        if len(nouns_compatibles) <= 1:
            return False, None, [], []

        # Buscar ADJs compatibles con alguno de los NOUNs
        adjs_compatibles = []
        for i, token in enumerate(tokens):
            if token.pos == "ADJ" and i not in self.estado.indices_usados:
                for _, noun in nouns_compatibles:
                    if self.validador.validar_concordancia([noun], token):
                        adjs_compatibles.append((i, token))
                        break

        return True, (i_det, det), nouns_compatibles, adjs_compatibles

    def _procesar_ambiguedad(
        self,
        chunks: Chunks,
        det_info: tuple[int, Token],
        nouns_compatibles: list[tuple[int, Token]],
        adjs_compatibles: list[tuple[int, Token]],
    ) -> None:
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
            self.estado.indices_usados.add(i_adj)

        chunks.combinaciones_ambiguas = combinaciones

        # Estos tokens ya están representados en las combinaciones y no deben reutilizarse.
        self.estado.indices_usados.update([i_det, i_noun1, i_noun2])

    def _agregar_adjetivos(self, chunks: Chunks, tokens: list[Token]) -> None:
        """Coordina la lógica de adjetivos según el número de DETs en la oración.
        - 2 DETs → _adj_dos_dets (valida contra fn1 y fn2)
        - 1 DET  → _adj_un_det  (valida contra fn1, depende de PROPN)
        """

        if self.estado.total_dets >= 2:
            self._adj_dos_dets(chunks, tokens)
        else:
            self._adj_un_det(chunks, tokens)

    def _agregar_adverbios(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Añade el primer adverbio de negación libre que aparece en la oración.
        """
        for i, token in enumerate(tokens):
            if i in self.estado.indices_usados:
                continue

            if token.pos == "ADV" and token.texto.lower() in ADVERBIOS_NEGACION:
                chunks.adv_negacion = token.texto
                self.estado.indices_usados.add(i)
                break

    def _adj_dos_dets(self, chunks: Chunks, tokens: list[Token]) -> None:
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
            if i in self.estado.indices_usados or token.pos != "ADJ":
                continue

            concuerda_fn1 = self.validador.validar_concordancia([fn1.to_token()], token)
            concuerda_fn2 = self.validador.validar_concordancia([fn2.to_token()], token)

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

            self.estado.indices_usados.add(i)

    def _adj_un_det(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Cuando hay 1 DET, busca ADJs y decide dónde colocarlos:
        - Si hay más de 1 actante (NOUN + PROPN/PRON) → adj se adjunta al NOUN que concuerde
        - Si solo hay 1 actante → adj es predicativo, queda suelto en chunks.adj
        """
        if len(chunks.fn) < 1:
            return

        hay_mas_de_un_actante = len(chunks.fn) > 1

        for i, token in enumerate(tokens):
            if i in self.estado.indices_usados or token.pos != "ADJ":
                continue

            fn_objetivo = None
            if hay_mas_de_un_actante:
                for fn in chunks.fn:
                    if fn.es_propio:
                        continue
                    if self.validador.validar_concordancia([fn.to_token()], token):
                        fn_objetivo = fn
                        break

            if fn_objetivo:
                fn_objetivo.texto = f"{fn_objetivo.texto} {token.texto}"
            else:
                chunks.adj.append(token.texto)

            self.estado.indices_usados.add(i)
