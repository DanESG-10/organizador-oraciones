# Plan de Factorización Fase 7 (v1.1.0) - Backend

Factorización estructural pura del `backend/` sin cambio de algoritmo ni de salidas.

## 1. Objetivo y regla

- La versión `1.1.0` reorganiza el `backend/` para separar responsabilidades,
  eliminar código muerto (YAGNI) y mejorar la legibilidad del pipeline.
- Regla inquebrantable: mantener exactamente la misma salida funcional y el resultado
  **50/56** sobre el corpus del Anexo A (`CORPUS` unificado con el estándar de oro
  de `backend/tests/pru.py:108` en la oración #27:
  `"La puerta fue cerrada con llave"`).
- Todo hallazgo que altere el comportamiento lingüístico, los puntajes, el orden de
  candidatas o la clasificación de errores queda **fuera de `1.1.0`** y se registra
  en la Sección 7.

## 2. Compuertas de verificación

Compuertas automáticas por cada commit:

1. Snapshot determinista sin GPT-2 (`Analizador` + `ConstructorDeChunks` +
   `GeneradorOraciones` sobre las 56 oraciones de `CORPUS` y las 15 entradas de
   `baseline/entradas.json`) idéntico al archivo de referencia en `baseline/`.
2. `ruff check backend` limpio (0 errores y 0 avisos).
3. `basedpyright backend` sin errores nuevos. La deuda técnica preexistente
   (`reportImplicitRelativeImport`, `reportMissingTypeArgument`, etc.) queda excluida
   de esta compuerta y no debe corregirse salvo que se esté modificando ese código
   específico. El comando de verificación puede ser
   `basedpyright backend/ | grep -v "reportImplicitRelativeImport" | grep -v "reportMissingTypeArgument"`
   o similar, para filtrar el ruido del pasado.

Compuerta manual intermedia ("Checkpoint 0–4"):

4. Al cerrar el Paso 4.2, antes de arrancar la Etapa 5, ejecutar snapshot sin GPT,
   `ruff check backend`, `basedpyright backend`, `coverage --branch` y el CSV manual
   con GPT-2 (**50/56**). Si algo falla, no se avanza a la Etapa 5. Al cerrarlo se
   crea el tag interno `v1.1.0-pre-split` (solo punto de control, no release pública).

Compuerta manual al cierre de cada etapa:

5. El autor ejecuta manualmente el CSV completo con GPT-2 y verifica **50/56** y las
   mismas 50 oraciones acertadas respecto a la línea base.

Regla de reversión: si algún commit altera el snapshot sin GPT o el CSV con GPT-2
falla en oraciones distintas a la referencia, se revierte (`git revert`) o se descarta
el commit antes de continuar.

## 3. Etapas 0 a 8 (un commit por paso)

### Etapa 0: Congelamiento y línea base de referencia

- [x] **0.1**: Extraer las 56 oraciones a `backend/tests/corpus.py` usando en la #27
  `"La puerta fue cerrada con llave"` (`pru.py:108`), e importar `CORPUS` en
  `backend/tests/pru.py` y `backend/tests/eva_or.py`.
- [x] **0.2**: Crear el script generador/comparador de snapshot sin GPT-2 y guardar la
  referencia canónica en `baseline/` (incluyendo `tokens`, `fn` con `es_propio`,
  `verbo_pre`, `verbo_num or None`, `verbo_gen or None`, `adj`, `pron_imp`,
  `adv_negacion`, `combinaciones_ambiguas` y `candidatas` en orden).
- [x] **0.3**: Crear `backend/requirements-dev.txt` con `coverage`, `ruff` y
  `basedpyright` (no va en `backend/requirements.txt`). El agente puede instalar
  `coverage` con `pip install --user coverage` o en el Python del sistema; el autor
  lo usa también fuera del `venv` para otros proyectos. Ejecutar `coverage run
  --branch` sobre el snapshot para registrar ramas sin cubrir antes de la Etapa 3,
  validar manualmente el CSV **50/56** con GPT-2 y crear el tag
  `v1.1.0-fase7-base`.

### Etapa 1: Borrado de código muerto confirmado (por grupos de dependencias)

Cada grupo elimina consumidores y proveedores juntos para no dejar roturas intermedias:

- [x] **1.1 (Grupo `Token` dict)**: Borrar `Analizador.analizar_oracion_dict`
  (`analizador.py:72-78`) y `ValidarConcordancia.validar_concordancia_dict`
  (`validar_concor.py:110-119`) junto con `Token.to_dict`, `Token.crear_diccionario`
  y `Token.para_diccionario` (`token_datos.py:45-65`); actualizar comentario en
  `main.py:114`.
- [x] **1.2 (Grupo `Chunks` / `Actantes` dict)**: Borrar
  `GeneradorOraciones.generar_frases_dict` (`generar_frases.py:304-317`) junto con
  `Chunks.from_dict` (`chunks.py:108-130`), y borrar `Chunks.to_dict`
  (`chunks.py:90-105`) junto con `Actantes.to_dict` (`chunks.py:31-37`). Conservar
  `Actantes.to_token` (`chunks.py:20-29`).
- [x] **1.3 (Grupo `Resultados` y campos muertos de `FraseGenerada`)**: Borrar
  `class Resultados` (`enunciado.py:46-84`), su exportación en
  `core/modelos/__init__.py:6,13` y `FraseGenerada.to_dict` (`enunciado.py:28-35`);
  borrar `FraseGenerada.tiempo_evaluacion` (`enunciado.py:16`), `import time` y la
  medición en `evaluador_oraciones.py:1,90,97-118`, más `FraseGenerada.es_ambigua`
  (`enunciado.py:17`, `generar_frases.py:299`).
- [x] **1.4 (Grupo huérfanos y bloques comentados)**: Borrar `Token.concuerda_con`
  (`token_datos.py:28-43`), `_ConstructorPorOracion._buscar_adj_compatible`
  (`construir_chunks.py:480-496`), `Chunks.adv` (`chunks.py:51`,
  `construir_chunks.py:608`) y bloques comentados (`generar_frases.py:217-228`,
  `settings.py:124-128`).
- [x] **1.5 (Grupo constantes muertas de `Settings`)**: Borrar `ARTICULOS_DEFINIDOS`
  (`settings.py:36`), `APP_NAME` (`settings.py:131`), `DEBUG` (`settings.py:133`),
  `USE_GPT2_EVALUATION` (`settings.py:137`) y `MAX_SENTENCES` (`settings.py:139`).
  Conservar `APP_VERSION` (`settings.py:132`) y definir `MAX_OPCIONES: int = 5`.

### Etapa 2 (ELIMINADA) — Reordenamiento por ejecución

Descartada: el reordenamiento por orden de ejecución se deshace en la Etapa 5, que
agrupa por responsabilidad. No se renumera el resto de etapas; ver Sección 4.

### Etapa 3: Simplificaciones verificadas (un commit por cambio)

- [x] **3.1**: Declarar `@dataclass(frozen=True, slots=True)` en `Token`
  (`token_datos.py:5`). Incluye docstrings y comentarios del código tocado; no se
  difieren a la Etapa 7.
- [x] **3.2**: Renombrar `Actantes` a `Actante` en `chunks.py:11,48,62` y
  `core/modelos/__init__.py:5,10` (sigue mutable por `construir_chunks.py:687`).
  Incluye docstrings y comentarios del código tocado; no se difieren a la Etapa 7.
- [x] **3.3**: Tipar `Chunks.combinaciones_ambiguas` con `CombinacionAmbigua(TypedDict)`
  (`sujeto: str`, `objeto: str`) en `chunks.py:57`. Incluye docstrings y comentarios
  del código tocado; no se difieren a la Etapa 7.
- [x] **3.4**: Asignar `None` en lugar de `""` en `verbo_num` y `verbo_gen`
  (`construir_chunks.py:104,119,128,137,155`). Incluye docstrings y comentarios del
  código tocado; no se difieren a la Etapa 7.
- [x] **3.5**: Quitar doble guarda `tiene_verbo()` en `construir_chunks.py:94,167` y
  unificar los 3 bucles de `_buscar_participio` (`construir_chunks.py:114-139`) en
  `for pos_objetivo in ("VERB", "NOUN", "ADJ"):`. Incluye docstrings y comentarios
  del código tocado; no se difieren a la Etapa 7.
- [x] **3.6**: Sustituir los 3 recorridos de `_agregar_frases_nominales`
  (`construir_chunks.py:344-368`) por un `sorted` estable descendente
  (`key=lambda par: par[1].tiene_gen() + par[1].tiene_num(), reverse=True`) dentro
  de cada iteración `for i_det, det in dets_ordenados:`. Incluye docstrings y
  comentarios del código tocado; no se difieren a la Etapa 7.
- [x] **3.7**: Unificar ramas `PROPN` y `PRON` en `_agregar_nombres_propios`
  (`construir_chunks.py:525-544`) con `if token.pos in ("PROPN", "PRON"):`
  manteniendo `genero=token.gen or None` y `numero=token.num or None`. Incluye
  docstrings y comentarios del código tocado; no se difieren a la Etapa 7.
- [x] **3.8**: Simplificar condiciones booleanas redundantes en
  `ValidarConcordancia._concordancia_parcial` (`validar_concor.py:79-108`),
  verificando con el reporte de `coverage --branch` del Paso 0.3 que las ramas
  tocadas tengan cobertura (o agregando entradas al verificador antes). Incluye
  docstrings y comentarios del código tocado; no se difieren a la Etapa 7.
- [x] **3.9**: En `generar_frases.py`, extraer `_permutar_dos_actantes` para CASO 1
  (`L86-L107`) y CASO 2 (`L123-L147`), quitar `and len(sujetos_posibles) == 0` en
  CASO 4 (`L166`) y CASO 5 (`L192`), quitar `adj` inalcanzable en CASO 4 (`L168`),
  quitar `if not chunks.combinaciones_ambiguas:` en `L280` y unificar
  `pron_imp = " ".join(chunks.pron_imp) if chunks.pron_imp else None` en `L285`.
  Incluye docstrings y comentarios del código tocado; no se difieren a la Etapa 7.
  El cambio de unir todos los pronombres se pospone fuera de 1.1.0; ver el registro
  7.
- [x] **3.10**: En `evaluador_oraciones.py:140-231`, separar predicados puros
  `(condicion(chunks) -> bool, bonus: float)` de
  `_bonificar_frase_con_propio_al_final`, conservando `len(verbo) >= 2` y la
  asignación sobre `frase.puntaje_naturalidad`. Incluye docstrings y comentarios del
  código tocado; no se difieren a la Etapa 7.

### Etapa 4: Extracción de `core/lexico.py` y limpieza de `config/settings.py`

- [x] **4.1**: Crear `backend/core/lexico.py` con conocimiento del idioma: `frozenset`
  (`SUSTANTIVOS_VERBALES`, `PREPOSICIONES_ESPECIALES`, `ADVERBIOS_NEGACION`,
  `VERBOS_COPULATIVOS`), `tuple` (`JERARQUIA_CLITICOS`,
  `TERMINACIONES_INFINITIVO`, `TERMINACIONES_GERUNDIO`,
  `TERMINACIONES_NO_PERSONALES`, `TERMINACIONES_PARTICIPIO`), `MappingProxyType`
  (`CORRECCIONES_POS`) y `MAX_PRON_IMP`; incluir también la función
  `es_participio(palabra: str) -> bool`. Las constantes `BONUS_*` siguen junto a su
  único consumidor en `evaluador_oraciones.py`, no se trasladan a `lexico.py`.
- [x] **4.2a**: Migrar `CORRECCIONES_POS` de `analizador.py` y `pru.py` a
  `core/lexico.py`; eliminar de `settings.py` ese dato léxico. Mantener allí la
  configuración que todavía usa la aplicación: `SPACY_MODEL`, `GPT2_MODEL`,
  `APP_VERSION` y `MAX_OPCIONES`.
- [x] **4.2b**: Migrar a `core/lexico.py` los datos léxicos usados por `chunks.py` y
  `construir_chunks.py`: sustantivos verbales, preposiciones, adverbios de negación,
  jerarquía y límite de clíticos, y todas las terminaciones. Eliminar de `settings.py`
  cada dato migrado en este subpaso. `chunks.tiene_participio` debe usar
  `es_participio` conservando su requisito de al menos dos palabras y dejar de
  importar `config.settings`.
- [x] **4.2c**: Migrar `VERBOS_COPULATIVOS` del set local de
  `_condicion_copulativa` a `core/lexico.py`. Mantener `BONUS_*` en
  `evaluador_oraciones.py`. Al cerrar la Etapa 4, comprobar con grep que
  `settings.py` contiene solo configuración del sistema: `SPACY_MODEL`, `GPT2_MODEL`,
  `APP_VERSION` y `MAX_OPCIONES`.

### Etapa 5: División de `construir_chunks.py` por alias temporales

Orden estricto: `estado` -> `constructor` -> `verbo` -> `actantes` ->
`ambiguedad` -> `modificadores`.

- [x] **5.1 (`estado.py`)**: Crear `core/servicios/chunking/__init__.py` y
  `chunking/estado.py` (`@dataclass class EstadoOracion` con `indices_usados` y
  `total_dets`). Hacer que `_ConstructorPorOracion` en `construir_chunks.py` delegue
  su estado en `EstadoOracion(...)`. El módulo nuevo en `chunking/` lleva un
  docstring de módulo de 2–4 líneas explicando su responsabilidad y qué NO hace.
  Incluye docstrings y comentarios del código tocado; no se difieren a la Etapa 7.
- [x] **5.2 (`constructor.py` + alias externo)**: Crear `chunking/constructor.py` con
  `ConstructorDeChunks` y el flujo de `generar_chunks`, reexportando
  `ConstructorDeChunks` en `chunking/__init__.py`. Convertir `construir_chunks.py` en
  alias temporal (`from core.servicios.chunking.constructor import ConstructorDeChunks`)
  mientras los pasos aún no migrados se invocan por alias internos. El módulo nuevo en
  `chunking/` lleva un docstring de módulo de 2–4 líneas explicando su responsabilidad
  y qué NO hace. Incluye docstrings y comentarios del código tocado; no se difieren a
  la Etapa 7.
- [x] **5.3 (`verbo.py`)**: Mover `agregar_verbo`, `_buscar_auxiliar`,
  `_buscar_participio`, `_buscar_verbo_simple`, `_buscar_gerundio_o_infinitivo`,
  `_buscar_sustantivo_verbal` y `agregar_preposiciones` a `chunking/verbo.py`
  recibiendo `estado: EstadoOracion`; conectar `constructor.py` y retirar sus alias
  internos. El módulo nuevo en `chunking/` lleva un docstring de módulo de 2–4 líneas
  explicando su responsabilidad y qué NO hace. Incluye docstrings y comentarios del
  código tocado; no se difieren a la Etapa 7.
- [x] **5.4 (`actantes.py`)**: Mover `extraer_determinantes`,
  `agregar_frases_nominales`, `_noun_puede_ser_plural`, `agregar_det_huerfano`,
  `agregar_nouns_sin_articulos`, `agregar_pronombres_impersonales` y
  `agregar_nombres_propios` a `chunking/actantes.py`; dejar alias temporal de
  `extraer_determinantes` para ambigüedad hasta el paso 5.5. El módulo nuevo en
  `chunking/` lleva un docstring de módulo de 2–4 líneas explicando su responsabilidad
  y qué NO hace. Incluye docstrings y comentarios del código tocado; no se difieren a
  la Etapa 7.
- [x] **5.5 (`ambiguedad.py`)**: Mover `detectar_ambiguedad` y `procesar_ambiguedad` a
  `chunking/ambiguedad.py` importando `extraer_determinantes` desde `chunking.actantes`;
  retirar el alias interno de `extraer_determinantes`. El módulo nuevo en `chunking/`
  lleva un docstring de módulo de 2–4 líneas explicando su responsabilidad y qué NO
  hace. Incluye docstrings y comentarios del código tocado; no se difieren a la Etapa 7.
- [x] **5.6 (`modificadores.py`)**: Mover `agregar_adjetivos`, `_adj_dos_dets`,
  `_adj_un_det` y `agregar_adverbios` a `chunking/modificadores.py`; conectar
  `constructor.py` y retirar la clase puente `_ConstructorPorOracion`. El módulo nuevo
  en `chunking/` lleva un docstring de módulo de 2–4 líneas explicando su
  responsabilidad y qué NO hace. Incluye docstrings y comentarios del código tocado;
  no se difieren a la Etapa 7.
- [x] **5.7 (Retiro del alias `construir_chunks.py`)**: Actualizar imports en
  `main.py`, `pru.py`, `eva_or.py`, `test.py` y script de snapshot a
  `from core.servicios.chunking import ConstructorDeChunks`, y borrar
  `core/servicios/construir_chunks.py`. El módulo nuevo en `chunking/` lleva un
  docstring de módulo de 2–4 líneas explicando su responsabilidad y qué NO hace.
  Incluye docstrings y comentarios del código tocado; no se difieren a la Etapa 7.

### Etapa 6: `logging`, `precargar_modelo()`, fachada y ajustes de `main.py` / `test.py`

- [x] **6.1**: Reemplazar `print()` por `logging.getLogger(__name__)` en
  `analizador.py`, `evaluador_oraciones.py` y `main.py`; exponer
  `EvaluadorNaturalidad.precargar_modelo()` público y usarlo en `main.py:56`.
- [x] **6.2**: Crear `OrquestadorOraciones` y
  `ResultadoAnalisis(tokens, chunks, candidatas, mejor)` en
  `core/servicios/orquestador.py`; integrarlo en `main.py` (conservando
  `lock_inferencia`, `tokens=[]`, `MAX_OPCIONES = 5` y
  `(resultado.mejor or frases[0]).texto if frases else request.texto`) y en
  `pru.py`, `eva_or.py` y `test.py` (`snapshot.py` se mantiene independiente sin
  GPT-2).
- [x] **6.3**: En `backend/tests/test.py:41-45,76-79`, instanciar `Analizador()` una
  sola vez fuera del bucle y alinear `mostrar_logs`; en `backend/app/main.py:86`,
  usar `static_path / "index.html"` en vez de `os.path.join(...)` (conservando
  `import os` para `os.getenv`), silenciando además `httpx` en `WARNING`.

### Etapa 7: Comentarios y docstrings desactualizados

Solo se corrigen comentarios y docstrings que el refactor dejó obsoletos; los
comentarios del código nuevo se escriben en sus etapas (3 y 5).

- [x] **7.1**: Actualizar docstrings y comentarios que el refactor dejó obsoletos.
  Verificar que las restricciones importantes estén explicadas en el código con
  comentarios de lógica (qué hace y por qué), sin citar el plan, tests ni invariantes
  numerados. El comentario `# CASO 1` de `generar_frases.py` ya se corrigió en 3.9a.

### Etapa 8: Cierre de `v1.1.0`

- [x] **8.1**: Actualizar `APP_VERSION: str = "1.1.0"` en `backend/config/settings.py`.
- [x] **8.2**: Ejecutar todas las compuertas finales (`snapshot` sin GPT, `ruff`,
  `basedpyright`, `coverage --branch`, arranque del servidor HTTP y CSV manual con
  GPT-2 en **50/56**) y crear el tag `v1.1.0`.

## 4. Tabla de decisiones

| Punto | Estado | Evidencia | Cómo se verifica |
| :--- | :---: | :--- | :--- |
| Capa *_dict, to_dict, para_diccionario | SEGURO | token_datos.py:45-65 | grep + snapshot |
| Resultados, concuerda_con, adv | SEGURO | enunciado.py:46; chunks.py:51 | grep+snap |
| _buscar_adj_compatible | SEGURO | construir_chunks.py:480 | grep + snapshot |
| tiempo_evaluacion y time | SEGURO | evaluador_oraciones.py:1,90 | grep 6d + snap |
| es_ambigua | SEGURO | enunciado.py:17; generar_frases.py:299 | grep + snapshot |
| Constantes Settings + MAX=5 | SEGURO | settings.py:36,131-139 | grep + TestClient |
| APP_VERSION en FastAPI | FUERA | settings.py:9; main.py:73 | pospuesto secc. 7 (ítem 9) |
| tokens=[] y TokenResponse | FUERA | main.py:29-40,116 | TestClient schema |
| if frases + (mejor or frases[0]) | SEGURO | main.py:100-108 | TestClient + CSV |
| Token(frozen=True, slots=True) | SEGURO | token_datos.py:5-18 | check 6a + pyright |
| Renombrar Actantes a Actante | SEGURO | chunks.py:11,48,62 | grep + pyright |
| CombinacionAmbigua(TypedDict) | SEGURO | chunks.py:57 | pyright + snapshot |
| verbo_num/gen solo None | SEGURO | construir_chunks.py:104-155 | check 6e + snap |
| Doble tiene_verbo y participios | SEGURO | construir_chunks.py:94,114 | 6b + snap |
| sorted estable en FN | SEGURO | construir_chunks.py:344-368 | snapshot |
| Unificar PROPN/PRON con or None | SEGURO | construir_chunks.py:525-544 | snapshot |
| Simplif. _concordancia_parcial | SEGURO | validar_concor.py:79-108 | dif. 6g |
| Helpers/guardas generar_frases | SEGURO | generar_frases.py:86-285 | dif. 6h |
| Predicados puros evaluador | SEGURO | evaluador_oraciones.py:140 | CSV GPT-2 |
| core/lexico.py y pru.py | SEGURO | core/lexico.py; migración de CORRECCIONES_POS en pru.py | snapshot + pru.py |
| Reordenar métodos (Etapa 2) | FUERA | construir_chunks.py:34-691 | descartada |
| Dividir chunking/ con EstadoOracion | SEGURO | construir_chunks.py:25-691 | snap x paso |
| No unir ambiguedad/_adj_dos | FUERA | construir_chunks.py:278,612 | revisión código |
| logging, precargar y orquestador | SEGURO | orquestador.py, main.py, tests/ | TestClient + CSV |
| Fixes test.py y Path main.py | SEGURO | test.py:76; main.py:86 | correr test.py |
| Protocol para evaluador | FUERA | evaluador_oraciones.py:14 | pospuesto secc. 7 |
| Tipado estricto (0 errores) en legacy | FUERA | basedpyright backend/ | Se permite deuda preexistente |

## 5. Invariantes obligatorios

1. **Sin estado mutable compartido a nivel de módulo ni de instancia**: cada petición o
   análisis crea un `EstadoOracion` propio (`indices_usados` y `total_dets`
   aislados por oración).
2. **Orden inalterado de `generar_chunks`**: las etapas corren exactamente en la misma
   secuencia; en particular, `agregar_pronombres_impersonales` se ejecuta siempre antes
   que `agregar_nombres_propios` para evitar que `"se/me/le"` se etiqueten como
   `Actante(es_propio=True)`.
3. **Orden de candidatas en CASO 4 y CASO 5 (`generar_frases.py:166-215`)**: CASO 4
   (`pron_imp` presente) genera primero `(None, verbo, actante)` y luego
   `(actante, verbo, None)`; CASO 5 genera el orden inverso. No invertir ni fusionar
   porque altera `opciones` en la API y los desempates de `max()`.
4. **Asignación de `frase.puntaje_naturalidad`**: `_puntuar_frases` y
   `_bonificar_frase_con_propio_al_final` (`evaluador_oraciones.py:91,229`) deben
   seguir escribiendo `frase.puntaje_naturalidad` en cada candidata porque
   `eva_or.py:284-305` lo lee tras `elegir_mejor_frase`.
5. **`JERARQUIA_CLITICOS` es `tuple[str, ...]` ordenada**: la prioridad depende de
   `.index()` (`construir_chunks.py:576`).
6. **`tokens=[]` se conserva**: forma parte del contrato HTTP obligatorio de
   `CorreccionResponse` (`main.py:29-40,116`).
7. **Argumentos de `endswith()` son siempre tuplas**: nunca pasar `frozenset` ni
   `set` a `str.endswith(...)` (provocaría `TypeError` en ejecución).

## 6. Cierre de CONDICIONALES (evidencia ejecutada)

Nota de formato: las líneas de salida de `grep` que superaban 88 caracteres se parten
con `\` al final de línea sin alterar el contenido.

### 6a) `Token.__post_init__` y asignaciones a atributos de `Token` (`=` simple)

Comando `sed -n '12,18p' backend/core/modelos/token_datos.py`:

```python
    def __post_init__(self):
        """Validación básica después de inicialización"""
        if not self.texto:
            raise ValueError("El texto del token no puede estar vacío")
        if not self.pos:
            raise ValueError("El POS tag es obligatorio")
```

Comando `grep` de asignaciones a atributos de `Token` (`=` simple):

```text
$ grep -rnE --exclude-dir=__pycache__ \
  "\.(texto|pos|gen|num)[[:space:]]*=[^=]" backend/

backend/core/servicios/construir_chunks.py:687: \
    fn_objetivo.texto = f"{fn_objetivo.texto} {token.texto}"
```

Dictamen 6a: `__post_init__` no asigna atributos y la única reasignación `.texto =`
en todo el proyecto ocurre sobre `fn_objetivo` (`Actantes`, no `Token`). Por tanto,
`Token(frozen=True, slots=True)` queda **SEGURO** y `Actante(frozen=True)` queda
**FUERA** (debe seguir mutable).

### 6b) Cuerpo de `tiene_verbo()` y usos de `Actantes.to_token()`

Comando `sed -n '69,71p' backend/core/modelos/chunks.py`:

```python
    def tiene_verbo(self) -> bool:
        """Verifica si hay al menos un verbo"""
        return len(self.verbo_pre) > 0
```

Comando `grep -rn --exclude-dir=__pycache__ "tiene_verbo" backend/`:

```text
backend/core/modelos/chunks.py:69:    def tiene_verbo(self) -> bool:
backend/core/servicios/construir_chunks.py:94:        if not chunks.tiene_verbo():
backend/core/servicios/construir_chunks.py:167:        if chunks.tiene_verbo():
backend/tests/eva_or.py:230:    if not chunks.tiene_verbo():
```

Comando `sed -n '20,29p' backend/core/modelos/chunks.py`:

```python
    def to_token(self) -> Token:
        """
        Convierte Actantes a Token para poder usar ValidarConcordancia.
        """
        return Token(
            texto=self.texto,
            pos="NOUN",
            gen=self.genero,
            num=self.numero
        )
```

Comando `grep -rn --exclude-dir=__pycache__ "to_token" backend/`:

```text
backend/core/modelos/chunks.py:20:    def to_token(self) -> Token:
backend/core/servicios/construir_chunks.py:631: \
    concuerda_fn1 = self.validador.validar_concordancia([fn1.to_token()], token)
backend/core/servicios/construir_chunks.py:632: \
    concuerda_fn2 = self.validador.validar_concordancia([fn2.to_token()], token)
backend/core/servicios/construir_chunks.py:682: \
    if self.validador.validar_concordancia([fn.to_token()], token):
```

Dictamen 6b: `tiene_verbo()` solo evalúa `len(self.verbo_pre) > 0`, por lo que quitar
la doble guarda en `L94` y `L167` tras retornos tempranos queda **SEGURO**.
`Actantes.to_token()` tiene 3 llamadas vivas en adjetivos y construye un `Token` sin
mutaciones ni `""`: conservar `to_token()` es obligatorio (eliminarlo queda **FUERA**)
y es compatible con `Token(frozen=True)` (**SEGURO**).

### 6c) `coverage --branch` sobre el snapshot y ramas sin cubrir

Comandos `./venv/bin/coverage run --branch backend/tests/snapshot.py --generar` y `./venv/bin/coverage report -m`:

```text
Name                                         Stmts   Miss Branch BrPart  Cover   Missing
----------------------------------------------------------------------------------------
backend/config/__init__.py                       2      0      0      0   100%
backend/config/settings.py                      17      0      0      0   100%
backend/core/__init__.py                         0      0      0      0   100%
backend/core/modelos/__init__.py                 4      0      0      0   100%
backend/core/modelos/chunks.py                  60     16      8      0    74%   33, 75, 94, 110-130, 133
backend/core/modelos/enunciado.py               36     17     10      1    43%   22, 26, 30, 38-40, 43, 64, 68-77, 80-84
backend/core/modelos/token_datos.py             34     14     10      2    50%   15, 17, 33-43, 47, 55, 60, 68, 71
backend/core/servicios/__init__.py               0      0      0      0   100%
backend/core/servicios/analizador.py            30      2      4      0    94%   77-78
backend/core/servicios/construir_chunks.py     303     37    178     18    84%   91, 94->exit, 168, 170->exit, 172, 271->269, 272->271, 341, 370->339, 405-411, 434-449, 489-496, 573, 580-581, 606->602, 622, 658, 679-684, 687
backend/core/servicios/generar_frases.py       100     26     40      6    74%   44-47, 124-147, 166-215, 251->254, 258, 281, 311-317
backend/core/servicios/validar_concor.py        47     10     28      7    75%   43->50, 44->43, 51, 82, 90-92, 98, 108, 116-119
backend/tests/__init__.py                        0      0      0      0   100%
backend/tests/corpus.py                          1      0      0      0   100%
backend/tests/snapshot.py                       96     46     32      3    43%   26->29, 128-187, 192-213, 245, 248->exit
----------------------------------------------------------------------------------------
TOTAL                                          730    168    310     37    74%
```

Dictamen 6c: **Reporte generado (74% de cobertura total de sentencias/ramas sobre el snapshot)**.
Existen ramas clave sin cubrir (0%) en los módulos de los pasos condicionales:
- `validar_concor.py` (**75%**, ramas sin cubrir en `43->50, 44->43, 51, 82, 90-92, 98, 108, 116-119`): en `_concordancia_parcial` (Paso 3.8) quedan sin cubrir la rama `permitir_plural` de CASO 1 (`L82`), todo CASO 2 (`L90-92`, solo género) y los retornos de respaldo `return True` de CASO 3 (`L98`) y CASO 4 (`L108`) cuando falta la referencia (`116-119` pertenecen a `validar_concordancia_dict`, código muerto del Paso 1.1).
- `generar_frases.py` (**74%**, ramas sin cubrir en `44-47, 124-147, 166-215, 251->254, 258, 281, 311-317`): en `_generar_frases_normales` y `_generar_frases_ambiguas` (Paso 3.9) quedan sin cubrir la guarda sin verbo (`L44-47`), todo CASO 2 (`L124-147`, `len(sujetos_posibles) >= 2`), todo CASO 4 (`L166-188`, `pron_imp`) y todo CASO 5 (`L192-215`, actante único), además de las ramas `sujeto=None` / `pron_imp` en `_construir_frase` (`L251->254`, `L258`) y la guarda vacía de `_generar_frases_ambiguas` (`L281`) (`L311-317` pertenecen a `generar_frases_dict`, código muerto del Paso 1.2).

Por tanto, **Pasos 3.8 y 3.9 permanecen en estado CONDICIONAL**: ninguna de esas ramas sin cobertura podrá simplificarse en la Etapa 3 sin ampliar primero la cobertura (añadiendo casos de prueba antes de tocar la lógica).

Actualización: los Pasos 3.8 y 3.9 quedaron cerrados por los tests diferenciales exhaustivos 6g y 6h, no por cobertura del snapshot.

### 6d) Usos de `time` en `evaluador_oraciones.py` además de `_medir_naturalidad`

Comando `grep -nE "\btime\b|tiempo" backend/core/servicios/evaluador_oraciones.py`:

```text
1:import time
100:        Retorna (puntaje, tiempo). Puntaje más alto = más natural.
102:        tiempo_inicio = time.time()
117:        tiempo_total = time.time() - tiempo_inicio
118:        return puntaje_naturalidad, tiempo_total
```

Dictamen 6d: no existe ningún otro uso de `time` fuera de `_medir_naturalidad`.
Además del `grep` local, se ejecutó `grep -rn --exclude-dir=__pycache__` para
`'tiempo_evaluacion'` en `backend/` y confirmar que ningún consumidor (p. ej.
`eva_or.py`) lo lee:

```text
$ grep -rn --exclude-dir=__pycache__ 'tiempo_evaluacion' backend/

backend/core/modelos/enunciado.py:11: \
    tiempo_evaluacion: Tiempo que tardó en evaluar (segundos)
backend/core/modelos/enunciado.py:16:    tiempo_evaluacion: float | None = None
backend/core/modelos/enunciado.py:33: \
    "tiempo_evaluacion": self.tiempo_evaluacion,
```

Solo figura en `enunciado.py` (docstring, atributo y `to_dict` del Paso 1.3), con 0
lecturas externas. Eliminar `import time`, el cronómetro de `_medir_naturalidad` y
`FraseGenerada.tiempo_evaluacion` queda **SEGURO**.

### 6e) Comparaciones de `verbo_num` y `verbo_gen` (Paso 3.4)

Motivo: el snapshot serializa `verbo_num or None`, por lo que enmascara la diferencia
entre `""` y `None`.

```text
$ grep -rnE --exclude-dir=__pycache__ \
  'verbo_(num|gen)[[:space:]]*(==|!=|is|is[[:space:]]+not)' backend/

(sin coincidencias)
```

Verificación simétrica con `verbo_(num|gen)` a la derecha del operador:

```text
$ grep -rnE --exclude-dir=__pycache__ \
  '(==|!=|\bis\b).*verbo_(num|gen)' backend/

backend/core/servicios/generar_frases.py:69: \
    concuerda_gen = fn.genero == chunks.verbo_gen
backend/core/servicios/generar_frases.py:70: \
    concuerda_num = fn.numero == chunks.verbo_num
```

Dictamen 6e: a la izquierda del operador no hay coincidencias; a la derecha solo
aparecen `generar_frases.py:69-70`, protegidas por `if datos_completos:`
(`all([fn.genero, fn.numero, chunks.verbo_gen, chunks.verbo_num])` en `L63-L67`),
donde ni `""` ni `None` entran nunca. Revisado cada uso, el Paso 3.4 queda **SEGURO**.

**Cierre de Paso 1.4 (`_buscar_adj_compatible` y `Chunks.adv`):**

```text
$ grep -rn --exclude-dir=__pycache__ '_buscar_adj_compatible' backend/

backend/core/servicios/construir_chunks.py:480:    def _buscar_adj_compatible(
```

```text
$ grep -rnE --exclude-dir=__pycache__ '\.adv\b' backend/

backend/core/modelos/chunks.py:98:            "ADV": self.adv,
backend/core/modelos/chunks.py:122:        chunks.adv = data.get("ADV", [])
backend/core/servicios/construir_chunks.py:608: \
    chunks.adv.append(token.texto)
```

Dictamen cierre 1.4: `_buscar_adj_compatible` solo aparece en su definición
(**SEGURO**). Para `Chunks.adv` (definido en `chunks.py:51`), `.adv` solo figura en
`to_dict` y `from_dict` (eliminados en el Paso 1.2) y en `chunks.adv.append(...)` de
`construir_chunks.py:608` (eliminado junto al atributo en el Paso 1.4), con 0
lecturas vivas; ambos quedan **SEGURO**.

### 6f) Unificación PROPN/PRON (Paso 3.7)

Commit `73df576`, solo `construir_chunks.py`. Snapshot idéntico byte a
byte (70262 bytes), `ruff check backend` limpio y basedpyright en **51 errores /
306 warnings**, sin diferencias normalizadas respecto al baseline.

### 6g) Simplificación de `_concordancia_parcial` (Paso 3.8)

Commit `5ad4b54`, solo `validar_concor.py`. El diferencial exhaustivo recorrió
**2048 combinaciones** y obtuvo **0 diferencias**. Snapshot idéntico byte a byte
(70262 bytes), Ruff limpio y basedpyright **51 errores / 306 warnings**, sin
diferencias normalizadas respecto al baseline.

### 6h) Simplificaciones de `generar_frases.py` (Paso 3.9)

Commits `a8c58ac`, `376703f` y `1da7339`, cada uno validado por separado y tocando
solo `generar_frases.py`. En cada commit: snapshot idéntico byte a byte (70262
bytes), Ruff limpio y diferencial de **531360 combinaciones / 0 diferencias**.
Basedpyright quedó en **51 errores / 249 warnings**, sin diagnósticos nuevos; el
3.9a se comparó también contra el baseline anterior de 51 errores / 306 warnings,
sin diagnósticos nuevos.

### 6i) Extracción de predicados puros del evaluador (Paso 3.10)

Commit `a9abeaa`, solo `evaluador_oraciones.py`. Snapshot idéntico byte a byte
(70262 bytes), Ruff limpio y basedpyright en **51 errores / 249 warnings**, con
**0 diagnósticos nuevos** en la comparación normalizada. El diferencial ampliado
comparó **3960 combinaciones de chunks** y **17424 candidatas**, con **0
diferencias** exactas de puntaje, texto o logs. La condición copulativa tuvo **1080
activaciones**, incluyendo `"Es"` y `"Parece"` con mayúscula inicial; también se
comprobó que `"Por"` y `"De"` con mayúscula no activan sus respectivas reglas.

Compuerta manual de cierre de Etapa 3 ejecutada por el autor: EMR 50/56 y las mismas 50
oraciones acertadas respecto de v1.1.0-fase7-base.

### 6j) Extracción de `core/lexico.py` (Etapa 4)

Commit de código `bbb4cdd` (7 archivos, 127 inserciones, 162 borrados). Snapshot
idéntico byte a byte (70262 bytes), Ruff limpio y basedpyright con **0 errores / 241
warnings** tanto en la base como en el árbol nuevo, con el mismo comando
(`PYTHONPATH=backend`): **5 diagnósticos nuevos**, todos `reportMissingTypeStubs` de
`core.lexico`, y **5 desaparecidos** (3 stubs de `config.settings`, un
`reportUnknownArgumentType` del `.index` y un `reportUnannotatedClassAttribute`).
`coverage --branch`: `lexico.py`, `settings.py` y `analizador.py` al 100 %.
`settings.py` queda solo con `SPACY_MODEL`, `GPT2_MODEL`, `APP_VERSION` y
`MAX_OPCIONES`. Los `BONUS_*` se quedan en `evaluador_oraciones.py`.

Checkpoint 0-4 ejecutado por el autor: EMR 50/56 y las mismas 50 oraciones. Tag
`v1.1.0-pre-split`.

### 6k) División de `construir_chunks.py` en `core/servicios/chunking/` (Etapa 5)

Commits `5.1` a `5.7c`. El paquete queda con `estado.py` (`EstadoOracion`),
`verbo.py`, `actantes.py`, `ambiguedad.py`, `modificadores.py` y `constructor.py`
(`ConstructorDeChunks`, reexportado en `__init__.py`). Cambios de diseño respecto del
plan: `contexto.py`/`ContextoChunking` pasó a `estado.py`/`EstadoOracion` y solo guarda
`indices_usados` y `total_dets`; `verbal`, `nominal` y `adjetivos` pasaron a `verbo`,
`actantes` y `modificadores`, y `modificadores` incluye el adverbio de negación; se
movió el archivo entero en 5.2 para evitar un import circular, y `_es_participio` se
sustituyó por `es_participio`. Renombrado `dets_definidos`/`dets_indefinidos` a
`dets_con_genero`/`dets_sin_genero`. La clase puente `_ConstructorPorOracion` y el alias
`construir_chunks.py` se retiraron.

Snapshot idéntico byte a byte (70262 bytes) en cada paso, Ruff limpio, AST idéntico
ignorando docstrings en el commit de documentación. basedpyright: 0 errores en base y
nuevo; los warnings pasan de 241 a 283 por deuda trasladada y por parámetros sin anotar
en `modificadores.py`. `coverage --branch`: total 79 %, igual que antes.

Checkpoint 0-5 ejecutado por el autor: EMR 50/56 y las mismas 50 oraciones.

### 6l) Etapas 6, 7 y 8 (`logging`, orquestador, ajustes, tipos, comentarios y versión)

Commits aplicados desde `v1.1.0-pre-logging` (`cecf077`):
- `6.1` (`e379186`, `05a0f23`, `885ed38`): migración de `print()` a `logging` en
  `analizador.py`, `evaluador_oraciones.py` y `main.py`, más `precargar_modelo()`
  público.
- `6.2` (pendiente de commit del autor): `OrquestadorOraciones` y `ResultadoAnalisis`
  en `core/servicios/orquestador.py`, integrado en `main.py`, `pru.py`, `eva_or.py` y
  `test.py` (`snapshot.py` permanece independiente sin GPT-2).
- `6.3` (`87fe9ce`, `097e70f`): `Path` para `index.html` y `httpx` en `WARNING` en
  `main.py`; instanciación única sin wrappers y `logging.basicConfig` en `test.py`.
- Tipos (`185162e`): anotaciones de `estado`/`validador` en `modificadores.py` y
  `-> None` en `chunks.py`.
- `7.1` (`f614261`): actualización de comentarios y docstrings obsoletos en
  `chunks.py`, `actantes.py`, `constructor.py`, `eva_or.py` y `snapshot.py`, con AST
  idéntico ignorando docstrings en los 5 archivos.
- `8.1` (`8559279`): `APP_VERSION = "1.1.0"` en `backend/config/settings.py`.

Verificación ejecutada por el autor hasta `8559279`: snapshot idéntico (70262 bytes),
Ruff limpio, `basedpyright` contra `v1.1.0-pre-logging` con **0 errores**, **0 nuevos
no-stubs** y warnings reducidos de **283 a 254** (-29), `coverage --branch` en **79 %**
y `pru.py` (GPT-2) en **50/56 (89.3 %)** con las mismas 50 oraciones. Tras integrar
`6.2` (`orquestador.py`), la re-ejecución de `/tmp/verificar_final.sh`, CSV GPT-2,
arranque del servidor y creación del tag `v1.1.0` quedan pendientes de confirmar por
el autor.

## 7. Registro de hallazgos pospuestos (fuera de 1.1.0)

1. **`.lower()` asimétrico en participios** (`construir_chunks.py:183`,
   `chunks.py:85`): `endswith` se evalúa sensible a mayúsculas, a diferencia de
   gerundios e infinitivos.
2. **Sufijo `"do"` solapado en `TERMINACIONES_PARTICIPIO`** (`core/lexico.py`,
   `TERMINACIONES_PARTICIPIO`):
   `"do"` subsume a `"ado"` e `"ido"` y acepta palabras no participiales terminadas en
   `-do`.
3. **Preposición sin verbo activa `tiene_verbo()`** (`construir_chunks.py:209-225`,
   `chunks.py:69-71`): `_agregar_preposiciones` inserta en `verbo_pre` aunque no se
   haya detectado verbo.
4. **Clasificación `E2`/`E3` en `eva_or.py:234-239`**: en casos ambiguos de 1 `DET`
   con 2 o más `NOUN`, `chunks.fn` queda vacío y un fallo de GPT-2 se clasificaría
   como `E2` en vez de `E3`.
5. **Triple llamada a `_extraer_determinantes`** (`construir_chunks.py:46,245,337`):
   se recalcula hasta tres veces seguidas sin cambios en `indices_usados`.
6. **`typing.Protocol` para el evaluador** (`evaluador_oraciones.py:14`): pospuesto
   hasta que exista un segundo selector o pruebas unitarias con dobles de prueba.
7. **`pron_imp[0]` frente a `" ".join(...)`** en `_generar_frases_ambiguas`:
   unir dos o más pronombres impersonales cambia la salida. Ejemplo:
   `"Ana se leyó la novela"` → `"Ana se le leyó la novela"`. Pospuesto fuera de
   `1.1.0`.
8. **Cadenas de texto sueltas tras `import`**: `token_datos.py:3`, `chunks.py:7-9`
   (con errata `"apartir"`) y `validar_concor.py:4-10` contienen literales
   `"""..."""` después de los `import` que Python no trata como docstrings de módulo.
   Se dejan intactas en `1.1.0` para no alterar el AST durante la limpieza de
   comentarios.
9. **`version=settings.APP_VERSION` sin conectar en `FastAPI(...)`**
   (`backend/app/main.py:73`): `APP_VERSION` pasa a `"1.1.0"` en `settings.py`, pero
   `FastAPI(...)` no recibe todavía `version=`, por lo que `/openapi.json` muestra
   `0.1.0`. Conectar cuando se decida versionar formalmente el esquema OpenAPI.

## 8. Decisiones del autor ya tomadas

1. Conservar `tokens=[]` y `TokenResponse` en `backend/app/main.py:29-40,116` para no
   romper el esquema de `CorreccionResponse`.
2. Aceptar el log de `"Solo hay una opción disponible..."` en `main.py` al unificar
   el flujo en `if frases: mejor = ...; texto_corregido = (mejor or frases[0]).texto`.
3. Corregir `backend/tests/test.py` (instanciar `Analizador()` una sola vez fuera del
   bucle en `test.py:44-45,76-79` y alinear `mostrar_logs`) y usar
   `static_path / "index.html"` en `backend/app/main.py:86`.
4. Los pesos de puntuación (`BONUS_*`) permanecen en `evaluador_oraciones.py`: no son
   conocimiento del idioma.
5. Nombrar la fachada del Paso 6.2 como `OrquestadorOraciones` (`core/servicios/orquestador.py`),
   mantener `snapshot.py` independiente sin GPT-2 y posponer las cadenas sueltas tras
   `import` y el parámetro `version=` de `FastAPI(...)` a la Sección 7 (ítems 8–9).
