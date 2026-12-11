
from core.modelos.chunks import Actante, Chunks
from core.modelos.enunciado import FraseGenerada


class GeneradorOraciones:
    """
    Generador de frases/oraciones a partir de chunks sintácticos.

    Genera frases válidas siguiendo el orden sintáctico del español:
    Sujeto + Negación + Pronombre + Verbo + Objeto + Adjetivo
    """

    def generar_frases(self, chunks: Chunks) -> list[FraseGenerada]:
        """
        Decide si hay ambigüedad y llama al método correspondiente.
        """

        if chunks.tiene_ambiguedad():
            return self._generar_frases_ambiguas(chunks)
        else:
            return self._generar_frases_normales(chunks)

    def _permutar_dos_actantes(
        self,
        actante1: str,
        actante2: str,
        adv_negacion: str | None,
        pron_imp: str | None,
        verbo_completo: str,
    ) -> list[FraseGenerada]:
        """Genera (actante1, verbo, actante2) y luego la inversa, ambas sin adj."""
        frase1 = self._construir_frase(
            sujeto=actante1,
            adv_negacion=adv_negacion,
            pron_imp=pron_imp,
            verbo_completo=verbo_completo,
            objeto=actante2,
            adj=None,
        )
        frase2 = self._construir_frase(
            sujeto=actante2,
            adv_negacion=adv_negacion,
            pron_imp=pron_imp,
            verbo_completo=verbo_completo,
            objeto=actante1,
            adj=None,
        )
        return [FraseGenerada(texto=frase1), FraseGenerada(texto=frase2)]

    # GENERACIÓN DE FRASES NORMALES

    def _generar_frases_normales(self, chunks: Chunks) -> list[FraseGenerada]:
        """
        Genera alternativas según la concordancia y la posición posible de cada actante.
        """
        frases: list[FraseGenerada] = []

        # Construir verbo completo
        verbo_completo = " ".join(chunks.verbo_pre) if chunks.verbo_pre else None
        adv_negacion = chunks.adv_negacion
        pron_imp = " ".join(chunks.pron_imp) if chunks.pron_imp else None

        if not verbo_completo:
            frase_error = FraseGenerada(
                texto="No se pudo construir oración (falta verbo)"
            )
            return [frase_error]

        # Identificar posibles sujetos (que concuerden con el verbo)
        sujetos_posibles: list[Actante] = []
        otras_fn: list[Actante] = []
        # La concordancia por participio determina qué actantes pueden ser sujetos seguros.
        tiene_participio = chunks.tiene_participio()

        for fn in chunks.fn:
            # Por defecto, nadie es sujeto seguro a menos que se demuestre lo contrario
            es_sujeto_seguro = False

            # Sin participio, la morfología no basta para descartar un sujeto.
            if tiene_participio:
                # La concordancia solo es concluyente si están presentes los cuatro rasgos.
                datos_completos = all(
                    [fn.genero, fn.numero, chunks.verbo_gen, chunks.verbo_num]
                )

                if datos_completos:
                    concuerda_gen = fn.genero == chunks.verbo_gen
                    concuerda_num = fn.numero == chunks.verbo_num

                    if concuerda_gen and concuerda_num:
                        es_sujeto_seguro = True

            # Clasificación
            if es_sujeto_seguro:
                sujetos_posibles.append(fn)
            else:
                # Se conserva como alternativa si no puede confirmarse como sujeto seguro.
                otras_fn.append(fn)

        # LÓGICA DE CONSTRUCCIÓN

        # CASO 1: dos actantes sin concordancia segura.
        if len(otras_fn) >= 2:
            frases.extend(
                self._permutar_dos_actantes(
                    otras_fn[0].texto,
                    otras_fn[1].texto,
                    adv_negacion,
                    pron_imp,
                    verbo_completo,
                )
            )
        # Un solo actante con adjetivo: el actante es el sujeto y el adjetivo va al final de la frase.
        elif len(otras_fn) == 1 and len(sujetos_posibles) == 0 and chunks.adj:
            sujeto = otras_fn[0].texto
            adj = chunks.adj[0]
            frase = self._construir_frase(
                sujeto=sujeto,
                adv_negacion=adv_negacion,
                pron_imp=pron_imp,
                verbo_completo=verbo_completo,
                objeto=None,
                adj=adj,
            )
            frases.append(FraseGenerada(texto=frase))

        # CASO 2: dos o más sujetos posibles.
        elif len(sujetos_posibles) >= 2:
            frases.extend(
                self._permutar_dos_actantes(
                    sujetos_posibles[0].texto,
                    sujetos_posibles[1].texto,
                    adv_negacion,
                    pron_imp,
                    verbo_completo,
                )
            )

        # CASO 3: Hay 1 sujeto posible
        elif len(sujetos_posibles) == 1:
            sujeto = sujetos_posibles[0].texto
            objeto = otras_fn[0].texto if otras_fn else None
            adj = chunks.adj[0] if chunks.adj else None

            frase = self._construir_frase(
                sujeto=sujeto,
                adv_negacion=adv_negacion,
                pron_imp=pron_imp,
                verbo_completo=verbo_completo,
                objeto=objeto,
                adj=adj,
            )
            frases.append(FraseGenerada(texto=frase))

        # El orden de estas ramas determina el orden de las candidatas: CASO 4 produce
        # primero (sin sujeto, verbo, actante) y luego (actante, verbo, sin sujeto);
        # CASO 5 produce el orden inverso. No las inviertas ni las unas: cambia las
        # alternativas y el orden de desempate al elegir la mejor frase.
        # CASO 4: actante único con pronombre impersonal.
        # Aquí no hay adjetivo: si lo hubiera, el caso del actante único con adjetivo
        # (más arriba) ya lo habría atendido.
        elif len(otras_fn) == 1 and pron_imp:
            actante = otras_fn[0].texto

            frase = self._construir_frase(
                sujeto=None,
                adv_negacion=adv_negacion,
                pron_imp=pron_imp,
                verbo_completo=verbo_completo,
                objeto=actante,
                adj=None,
            )
            frases.append(FraseGenerada(texto=frase))

            frase2 = self._construir_frase(
                sujeto=actante,
                adv_negacion=adv_negacion,
                pron_imp=pron_imp,
                verbo_completo=verbo_completo,
                objeto=None,
                adj=None,
            )
            frases.append(FraseGenerada(texto=frase2))

        # CASO 5: actante único sin pronombre impersonal.
        elif len(otras_fn) == 1:
            actante = otras_fn[0].texto

            # Frase 1: fn actúa como sujeto (sujeto + verbo, objeto implícito)
            frase1 = self._construir_frase(
                sujeto=actante,
                adv_negacion=adv_negacion,
                pron_imp=pron_imp,
                verbo_completo=verbo_completo,
                objeto=None,
                adj=None,
            )
            frases.append(FraseGenerada(texto=frase1))

            # Frase 2: fn actúa como objeto (sujeto tácito en la conjugación verbal)
            frase2 = self._construir_frase(
                sujeto=None,
                adv_negacion=adv_negacion,
                pron_imp=pron_imp,
                verbo_completo=verbo_completo,
                objeto=actante,
                adj=None,
            )
            frases.append(FraseGenerada(texto=frase2))

        return frases

    def _construir_frase(
        self,
        sujeto: str | None,
        adv_negacion: str | None,
        pron_imp: str | None,
        verbo_completo: str,
        objeto: str | None,
        adj: str | None = None,
    ) -> str:
        """
        Une sujeto, negación, pronombre, verbo, objeto y adjetivo en ese orden.
        """
        partes = []

        # Los pronombres preceden al verbo; el objeto y el adjetivo van después.

        if sujeto:
            partes.append(sujeto)

        if adv_negacion:
            partes.append(adv_negacion)

        if pron_imp:
            partes.append(pron_imp)

        partes.append(verbo_completo)

        if objeto:
            partes.append(objeto)

        if adj:
            partes.append(adj)

        return " ".join(partes)

    # GENERACIÓN DE FRASES AMBIGUAS

    def _generar_frases_ambiguas(self, chunks: Chunks) -> list[FraseGenerada]:
        """
        Genera una frase por combinación de un DET compatible con varios NOUNs.
        Si hay pronombres impersonales, coloca solo el primero antes del verbo.
        """
        verbo_completo = " ".join(chunks.verbo_pre) if chunks.verbo_pre else ""
        adv_negacion = chunks.adv_negacion
        pron_imp = chunks.pron_imp[0] if chunks.pron_imp else None

        frases = []

        for combo in chunks.combinaciones_ambiguas:
            frase = self._construir_frase(
                sujeto=combo["sujeto"],
                adv_negacion=adv_negacion,
                pron_imp=pron_imp,
                verbo_completo=verbo_completo,
                objeto=combo["objeto"],
                adj=None,
            )

            frase_generada = FraseGenerada(texto=frase)
            frases.append(frase_generada)

        return frases
