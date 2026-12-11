
from config.settings import settings

from core.modelos.chunks import Chunks, CombinacionAmbigua
from core.modelos.token_datos import Token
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
        self.indices_usados: set[int] = set()
        self.total_dets: int = 0

    def generar_chunks(self, tokens: list[Token]) -> Chunks:
        """
        Clasifica los tokens en grupos verbales, nominales y otros elementos.
        """
        chunks = Chunks()

        # Cada etapa marca los tokens que consume para que las siguientes no los dupliquen.
        self._agregar_verbo(chunks, tokens)
        self._agregar_preposiciones(chunks, tokens)

        # Se cuenta antes de marcar tokens como usados; después, los determinantes ya consumidos no se contarían.
        # Con 2 o más determinantes los adjetivos se validan contra dos frases nominales; con menos, contra una.
        _, self.total_dets = self._extraer_determinantes(tokens)

        hay_amb, det_info, nouns, adjs = self._detectar_ambiguedad(tokens)

        # _detectar_ambiguedad solo devuelve hay_amb=True junto a una tupla (i_det, det), nunca None.
        if hay_amb and det_info is not None:
            self._procesar_ambiguedad(chunks, det_info, nouns, adjs)
        else:
            self._agregar_frases_nominales(chunks, tokens)
            self._agregar_det_huerfano(chunks, tokens)
            self._agregar_nouns_sin_articulos(chunks, tokens)

        # Se reservan primero para que "se", "me" y "le" no se clasifiquen también
        # como actantes propios.
        self._agregar_pronombres_impersonales(chunks, tokens)
        self._agregar_nombres_propios(chunks, tokens)
        self._agregar_adjetivos(chunks, tokens)
        self._agregar_adverbios(chunks, tokens)

        return chunks

    # BÚSQUEDA DEL VERBO

    def _agregar_verbo(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Busca primero AUX + participio, luego un verbo simple o no personal y,
        por último, un sustantivo verbal.
        """
        # Un auxiliar necesita un participio para formar el verbo compuesto.
        aux_idx = self._buscar_auxiliar(chunks, tokens)
        if aux_idx is not None:
            self._buscar_participio(chunks, tokens)
            self._buscar_gerundio_o_infinitivo(chunks, tokens)
            return

        if self._buscar_verbo_simple(chunks, tokens):
            # Si encontró el simple, intentamos agregarle un gerundio acompañante
            # sin salir de la función todavía.
            self._buscar_gerundio_o_infinitivo(chunks, tokens)
            return

        # Si no hay verbo conjugado, intenta añadir una forma no personal.
        if self._buscar_gerundio_o_infinitivo(chunks, tokens):
            return

        # Si tampoco hay forma no personal, busca un sustantivo con valor verbal.
        if not chunks.tiene_verbo():
            self._buscar_sustantivo_verbal(chunks, tokens)

    def _buscar_auxiliar(self, chunks: Chunks, tokens: list[Token]) -> int | None:
        """
        Añade el primer AUX libre al verbo y devuelve su índice, o None si no hay.
        """
        for i, token in enumerate(tokens):
            if token.pos == "AUX" and i not in self.indices_usados:
                chunks.agregar_verbo(token.texto)
                chunks.verbo_num = token.num or None
                self.indices_usados.add(i)
                return i
        return None

    def _buscar_participio(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Busca participio después de AUX, priorizando POS VERB, NOUN y ADJ.
        """
        for pos_objetivo in ("VERB", "NOUN", "ADJ"):
            for i, token in enumerate(tokens):
                if i in self.indices_usados:
                    continue
                if self._es_participio(token.texto) and token.pos == pos_objetivo:
                    chunks.agregar_verbo(token.texto)
                    chunks.verbo_gen = token.gen or None
                    self.indices_usados.add(i)
                    return

    def _buscar_verbo_simple(self, chunks: Chunks, tokens: list[Token]) -> bool:
        """
        Añade el primer verbo conjugado libre y devuelve si encontró uno.
        """
        for i, token in enumerate(tokens):
            if token.pos == "VERB" and i not in self.indices_usados:
                texto_min = token.texto.lower()

                # Las formas no personales no ocupan el lugar del verbo conjugado.
                if texto_min.endswith(settings.terminaciones_no_personales):
                    continue

                chunks.agregar_verbo(token.texto)
                chunks.verbo_num = token.num or None
                self.indices_usados.add(i)
                return True

        return False

    def _buscar_sustantivo_verbal(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Busca sustantivos verbales; el llamador garantiza que no hay verbo.
        """
        for i, token in enumerate(tokens):
            if i in self.indices_usados:
                continue

            if token.texto.lower() in settings.SUSTANTIVOS_VERBALES:
                chunks.agregar_verbo(token.texto)
                chunks.verbo_num = "Sing"
                self.indices_usados.add(i)
                return

    def _es_participio(self, palabra: str) -> bool:
        """Comprueba si la palabra termina con alguna terminación de participio configurada."""

        return any(palabra.endswith(t) for t in settings.TERMINACIONES_PARTICIPIO)

    def _buscar_gerundio_o_infinitivo(
        self, chunks: Chunks, tokens: list[Token]
    ) -> bool:
        """
        Busca un verbo gerundio o infinitivo. Devuelve True si encontró uno.
        """
        terminaciones_gerundio = ("ando", "iendo", "yendo")
        terminaciones_infinitivo = ("ar", "er", "ir")

        for i, token in enumerate(tokens):
            if i in self.indices_usados:
                continue

            texto_min = token.texto.lower()
            es_gerundio = texto_min.endswith(terminaciones_gerundio)
            es_infinitivo = texto_min.endswith(terminaciones_infinitivo)

            if (es_gerundio or es_infinitivo) and token.pos in ["VERB", "AUX"]:
                chunks.agregar_verbo(token.texto)
                self.indices_usados.add(i)
                return True
        return False

    # PREPOSICIONES
    def _agregar_preposiciones(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Añade al verbo la primera preposición libre de la oración; solo se añade una.
        Cuenta como preposición una palabra etiquetada ADP, o una etiquetada NOUN que figure en PREPOSICIONES_ESPECIALES.
        """
        for i, token in enumerate(tokens):
            if i in self.indices_usados:
                continue

            es_prepo = token.pos == "ADP" or (
                token.pos == "NOUN"
                and token.texto.lower() in settings.PREPOSICIONES_ESPECIALES
            )

            if es_prepo:
                chunks.agregar_verbo(token.texto)
                self.indices_usados.add(i)
                break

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
        dets_ordenados, total_dets = self._extraer_determinantes(tokens)

        # Debe haber exactamente 1 DET
        if total_dets != 1:
            return False, None, [], []

        i_det, det = dets_ordenados[0]

        # Buscar NOUNs compatibles con este DET
        nouns_compatibles = []
        for i, token in enumerate(tokens):
            if (
                token.pos == "NOUN"
                and i not in self.indices_usados
                and self.validador.validar_concordancia([det], token)
            ):
                nouns_compatibles.append((i, token))

        # Debe haber 2 o más NOUNs
        if len(nouns_compatibles) <= 1:
            return False, None, [], []

        # Buscar ADJs compatibles con alguno de los NOUNs
        adjs_compatibles = []
        for i, token in enumerate(tokens):
            if token.pos == "ADJ" and i not in self.indices_usados:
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
            self.indices_usados.add(i_adj)

        chunks.combinaciones_ambiguas = combinaciones

        # Estos tokens ya están representados en las combinaciones y no deben reutilizarse.
        self.indices_usados.update([i_det, i_noun1, i_noun2])

    # FRASES NOMINALES

    def _agregar_frases_nominales(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Construye frases nominales DET + NOUN.
        Por cada DET busca el primer NOUN que concuerde.
        Prioridad: NOUNs con morfología completa primero, None/None al final.
        El validador decide si concuerdan según lo que tenga cada token.
        Si un NOUN termina en -s pero tiene num=Sing y no hay otro NOUN
        plural disponible, se permite que concuerde con DET plural.
        """
        dets_ordenados, _ = self._extraer_determinantes(tokens)

        for i_det, det in dets_ordenados:
            if i_det in self.indices_usados:
                continue

            # La ordenación estable conserva el orden original entre prioridades iguales.
            nouns_ordenados = sorted(
                [
                    (i, t)
                    for i, t in enumerate(tokens)
                    if t.pos == "NOUN" and i not in self.indices_usados
                ],
                key=lambda par: par[1].tiene_gen() + par[1].tiene_num(),
                reverse=True,
            )

            for i_noun, noun in nouns_ordenados:
                permitir_plural = self._noun_puede_ser_plural(noun, tokens, i_noun)

                if not self.validador.validar_concordancia(
                    [det], noun, permitir_plural
                ):
                    continue

                chunks.agregar_frase_nominal(
                    texto=f"{det.texto} {noun.texto}",
                    genero=noun.gen if noun.tiene_gen() else det.gen,
                    numero=noun.num if noun.tiene_num() else det.num,
                )
                self.indices_usados.add(i_det)
                self.indices_usados.add(i_noun)
                break

    def _noun_puede_ser_plural(
        self, noun: Token, tokens: list[Token], i_noun: int
    ) -> bool:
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
            if token.pos != "NOUN" or i in self.indices_usados or i == i_noun:
                continue
            if token.num == "Plur" or token.texto.lower().endswith("s"):
                return False  # Hay competencia, no forzar plural

        return True

    def _agregar_det_huerfano(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Si quedó algún DET sin emparejar, busca un ADJ compatible.
        Cubre casos donde spaCy clasifica un sustantivo como ADJ.
        Ejemplo: "los químicos" → "químicos" etiquetado como ADJ
        Solo se activa si hay DETs sin usar Y no quedan NOUNs disponibles.
        Si aún hay NOUNs libres, el DET les pertenece a ellos.
        """
        # Si hay algún NOUN sin usar, no tocar ADJs
        hay_nouns_disponibles = any(
            token.pos == "NOUN" and i not in self.indices_usados
            for i, token in enumerate(tokens)
        )
        if hay_nouns_disponibles:
            return

        for i_det, det in enumerate(tokens):
            if det.pos != "DET" or i_det in self.indices_usados:
                continue

            for i_adj, adj in enumerate(tokens):
                if adj.pos != "ADJ" or i_adj in self.indices_usados:
                    continue

                if not self.validador.validar_concordancia([det], adj):
                    continue

                chunks.agregar_frase_nominal(
                    texto=f"{det.texto} {adj.texto}",
                    genero=adj.gen if adj.tiene_gen() else det.gen,
                    numero=adj.num if adj.tiene_num() else det.num,
                )
                self.indices_usados.add(i_det)
                self.indices_usados.add(i_adj)
                break

    def _extraer_determinantes(
        self, tokens: list[Token]
    ) -> tuple[list[tuple[int, Token]], int]:
        """
        Separa los determinantes libres entre los que tienen género y los que no.
        Devuelve la lista (primero los que tienen género) y el total de determinantes libres.
        """
        dets_indices = []
        for i, token in enumerate(tokens):
            if token.pos == "DET" and i not in self.indices_usados:
                dets_indices.append((i, token))

        # Se separan por género porque el género de un determinante permite validar mejor la concordancia con el sustantivo.
        dets_definidos = []
        dets_indefinidos = []

        for i, det in dets_indices:
            if det.tiene_gen():
                dets_definidos.append((i, det))
            else:
                dets_indefinidos.append((i, det))

        # Los determinantes con género van primero para que condicionen la validación antes que los que no lo tienen.
        dets_ordenados = dets_definidos + dets_indefinidos
        total_dets = len(dets_indices)

        return dets_ordenados, total_dets

    # OTROS ELEMENTOS

    def _agregar_nouns_sin_articulos(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Añade como actantes los sustantivos libres que no tienen determinante.
        """
        for i, token in enumerate(tokens):
            if i in self.indices_usados:
                continue

            if token.pos == "NOUN":
                chunks.agregar_frase_nominal(
                    texto=token.texto, genero=token.gen, numero=token.num
                )
                self.indices_usados.add(i)

    def _agregar_nombres_propios(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Agrega nombres propios y pronombres personales como actantes propios.

        Debe ejecutarse después de _agregar_pronombres_impersonales, para que
        "se/me/le" no queden como Actante(es_propio=True).
        """
        for i, token in enumerate(tokens):
            if i in self.indices_usados:
                continue

            # PROPN y PRON (él, ella, nosotros...) se tratan igual
            if token.pos in ("PROPN", "PRON"):
                chunks.agregar_frase_nominal(
                    texto=token.texto,
                    genero=token.gen or None,
                    numero=token.num or None,
                    es_propio=True,
                )
                self.indices_usados.add(i)

    def _agregar_pronombres_impersonales(
        self, chunks: Chunks, tokens: list[Token]
    ) -> None:
        """
        Reserva los clíticos reconocidos antes de clasificarlos como nombres propios.
        """
        # La posición en esta lista define la prioridad de selección.
        JERARQUIA = [
            "se",
            "te",
            "me",
            "le",
            "lo",
            "la",
            "nos",
            "os",
            "les",
            "las",
            "los",
        ]
        MAX_PRON_IMP = 3

        # Recolectar todos los pronombres impersonales presentes (sin usar)
        candidatos = []
        for i, token in enumerate(tokens):
            if i in self.indices_usados:
                continue
            if token.pos == "PRON" and token.texto.lower() in JERARQUIA:
                candidatos.append((i, token))

        # Se eligen primero los pronombres que aparecen antes en JERARQUIA.
        candidatos.sort(key=lambda x: JERARQUIA.index(x[1].texto.lower()))
        seleccionados = candidatos[:MAX_PRON_IMP]

        for i, token in seleccionados:
            chunks.pron_imp.append(token.texto)
            self.indices_usados.add(i)

    def _agregar_adjetivos(self, chunks: Chunks, tokens: list[Token]) -> None:
        """Coordina la lógica de adjetivos según el número de DETs en la oración.
        - 2 DETs → _adj_dos_dets (valida contra fn1 y fn2)
        - 1 DET  → _adj_un_det  (valida contra fn1, depende de PROPN)
        """

        if self.total_dets >= 2:
            self._adj_dos_dets(chunks, tokens)
        else:
            self._adj_un_det(chunks, tokens)

    def _agregar_adverbios(self, chunks: Chunks, tokens: list[Token]) -> None:
        """
        Añade el primer adverbio de negación libre que aparece en la oración.
        """
        adverbios_negacion = {"no", "nunca", "jamás", "tampoco", "ni"}

        for i, token in enumerate(tokens):
            if i in self.indices_usados:
                continue

            if token.pos == "ADV" and token.texto.lower() in adverbios_negacion:
                chunks.adv_negacion = token.texto
                self.indices_usados.add(i)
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
            if i in self.indices_usados or token.pos != "ADJ":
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

            self.indices_usados.add(i)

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
            if i in self.indices_usados or token.pos != "ADJ":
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

            self.indices_usados.add(i)
