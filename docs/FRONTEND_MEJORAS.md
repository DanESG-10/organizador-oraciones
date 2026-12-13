# Plan de mejoras del frontend (`docs/FRONTEND_MEJORAS.md`)

Plan de trabajo para llevar el frontend de **Corrector de Oraciones** a la **versión objetivo `1.1.0`**, manteniendo su arquitectura vanilla (`HTML` + `CSS` + `JS` sin frameworks ni build step) y respetando el backend FastAPI sin cambios.

## Qué significa "1.1.0 terminada"

La versión `1.1.0` se considera terminada cuando se cumplen todos estos puntos:

- Las Fases 1 a 4 quedan cerradas con sus commits correspondientes y sus listas de verificación manual marcadas en verde.
- La matriz de **Casos de prueba manual** pasa completa contra el backend FastAPI real (`http://127.0.0.1:8000`) sin errores en la consola del navegador.
- Las pruebas unitarias de `frontend/js/evaluador.js` pasan con `node --test`.
- Existe un `README.md` en la raíz con GIFs de los 3 modos, arranque en 3 comandos y limitaciones conocidas.
- El backend FastAPI permanece intacto (cero cambios fuera de `frontend/`, `tests/` de frontend y documentación).
- Los elementos marcados como **Decisión**, **Opcional** o ideas de **Pulido visual** no bloquean el cierre de `1.1.0` salvo que el desarrollador decida incorporarlos.

## Contexto y criterio rector

- **Alcance real medido en el repositorio**: `frontend/index.html` (157 líneas), 8 archivos en `frontend/js/` (~1.137 líneas) y 3 archivos en `frontend/css/` (~958 líneas). No existe todavía un `README.md` en la raíz del proyecto.
- **Referencia de números de línea**: todos los números de línea citados (`L...`) corresponden al código en su estado previo a iniciar la Fase 1.
- **Principio rector**: *"refactoriza cuando duele, no cuando es posible"*. Cada tarea de este documento existe porque resuelve un dolor concreto: un bug reproducible, una fricción de UX, una barrera de accesibilidad o claridad para quien revise el proyecto.
- **Conservación de estructura**: se mantiene la organización actual de archivos (`index.html`, 8 scripts en `frontend/js/`, 3 hojas en `frontend/css/`), con un único archivo nuevo en la Fase 4 (`frontend/js/evaluador.js` y sus pruebas en `tests/evaluador.test.js`).
- **Escala de esfuerzo** (para un solo desarrollador):
  - **S**: menos de 2 horas.
  - **M**: entre 2 y 4 horas.
  - **L**: entre 4 y 8 horas (tope por tarea; si requiere más o implica elegir dirección de producto, se marca como **Decisión** u **Opcional**).
- **Marcador de hipótesis**: todo comportamiento no verificado en ejecución viva o decisión abierta de producto/pedagogía se marca explícitamente como **por confirmar**.

---

## Ajustes detectados al contrastar el plan con el código real

Antes de ejecutar las fases, conviene tener presentes las causas y diferencias confirmadas al revisar `frontend/` y `backend/`:

1. **Causa confirmada del bug al cambiar de modo durante "Ver oración corregida" o a mitad de petición**: al llamar `cambiarModo()` durante `animarVuelo()` (`app.js:109-158`), `_resetearPaneles()` / `iniciarDrag()` vacían `#fichasOrig` y `#fichasDest`, desconectando los nodos `.ficha-ghost` y `.ficha` del DOM; en las iteraciones siguientes `getBoundingClientRect()` (`app.js:144,147`) devuelve `{ left: 0, top: 0, width: 0, height: 0 }` y las fichas voladoras salen hacia la esquina superior izquierda. Al acabar el bucle, `revelarResultado()` (`app.js:78-91`) ejecuta `elOpcionesWrap.style.display = "block"` (muestra "Otras posibilidades" en modo drag) y `elBtnEnviar.disabled = false` fuera de lugar. Adicionalmente, si se llama `cambiarModo()` mientras `consultarAPI()` sigue en curso, `yaSeEnvio` todavía es `false` (`ui-controller.js:66-69`), por lo que no entra a `_resetearPaneles()` y deja visible el spinner `#estadoMsg`, el input colapsado y `elBtnEnviar` deshabilitado.
2. **Causa confirmada de la zona de drop demasiado pequeña**: `drag-mode.js:445-446` registra `dragover`/`dragleave`/`drop` sobre `#fichasOrig` y `#fichasDest` (los contenedores internos `.fichas`), **no** sobre `#panelSuperior` ni `#panelResultado` (`.panel`). En `styles.css:213-222`, `.panel` tiene `padding: 28px 32px 32px` más el encabezado `.panel-label` (`margin-bottom: 18px`), de modo que toda esa superficie rechaza el drop; mientras `.fichas` (`styles.css:266-277`) solo mide `min-height: 72px` con `flex-wrap: nowrap`, `justify-content: center; align-items: center` y sin borde visible (porque `.dropzone` en `drag.css:64-78` no se usa). Además: (a) `ui-controller.js:79` solo alterna `.panel-drag` en `elPanelRes` (`#panelResultado`), no en `#panelSuperior`; (b) en Animación `#panelSuperior` siempre tiene `pointer-events: auto` y `#panelResultado.listo` (`styles.css:255-259`) también lo reactiva, por lo que los listeners en `.panel` deben validar `.panel-drag`; (c) mantener `min-height: 72px` y `flex-wrap: nowrap` de `styles.css` evita causar scroll vertical en `1366x768`, conservando cercanía en `_insertarFicha()`; y (d) `dragleave` en `drag-mode.js:178-180` quita `.activa` sin comprobar `panel.contains(e.relatedTarget)`, provocando parpadeo al cruzar hijos (comportamiento exacto en todos los navegadores **por confirmar**), mientras `dragend` (`L99-100`) y el `drop` de `_crearHueco` deben limpiar `.activa` en `.panel`.
3. **Manejadores `onclick` inline en `frontend/index.html`**: son **9** (no 8): líneas `23`, `26`, `29` (selector de modo), `51` (`btnEnviar`), `52` (`btnEditar`), `97` (`btnRevelar`), `101` (`btnVerificar`), `108` (`btnLimpiar`) y `116` (`btnReiniciarDrag`).
4. **Entradas extra de doble envío y reactivación prematura**:
   - `usarEjemplo()` en `frontend/js/ui-controller.js` (`L123-L126`) y la homónima dentro de la IIFE de `frontend/js/ejemplos-drawer.js` (`L22-L26`) llaman a `enviar()` sin verificar estado.
   - `editar()` en `frontend/js/ui-controller.js` (`L110-L113`) fuerza `elBtnEnviar.disabled = false` aunque haya una petición en curso.
   - `mostrarYProcesar()` en `frontend/js/app.js` (`L50`) rehabilita `elBtnEnviar` antes de que el usuario pulse "Ver oración corregida", así que durante `revelarResultado()` (`L63-L92`) y `animarVuelo()` el botón de envío y los botones de modo siguen activos.
5. **Pérdida del mensaje de timeout de `api.js`**: `frontend/js/api.js` (`L34-L37`) lanza un error específico (`"La solicitud tardó demasiado en responder."`), pero `app.js` (`L54-L57`) y `drag-mode.js` (`L51-L54`) lo descartan y muestran siempre `"No se pudo conectar con el servidor."`.
6. **Reglas reales del backend FastAPI frente a tildes, puntuación y falta de verbo**:
   - Según `backend/core/servicios/analizador.py` (`L30-L35`), `generar_frases.py` (`L247`) y `baseline/resultado_fase4.json`, el backend conserva las tildes y mayúsculas originales de entrada (no capitaliza ni añade punto final), pero spaCy separa la puntuación pegada al final de una palabra (por ejemplo, `"casa."` pasa a ser `"casa"`). Como el frontend parte por espacios (`texto.split(/\s+/)`), `"casa."` no coincide con `"casa"`.
   - En entradas sin verbo (`baseline/resultado_fase4.json`, casos `12`, `13`, `14`), el backend responde **HTTP 200** con `texto_corregido: "No se pudo construir oración (falta verbo)"`, que el frontend actual toma como oración válida.
   - Queda **por confirmar** cómo tokeniza el servidor vivo signos de apertura pegados (`¿`, `¡`), si el evaluador pedagógico debe exigir o tolerar tildes ausentes, y si el mensaje `"No se pudo construir oración..."` debe mostrarse como aviso en lugar de generar fichas.
7. **Burbujeo de `animationend` y cierre faltante en CSS**:
   - `celebrar()` (`frontend/js/utils.js:167-169`) y `errorAnim()` (`L193-L195`) escuchan `animationend` sobre `panelEl` con `{ once: true }` sin filtrar `e.target === panelEl`; como las fichas hijas ejecutan `anim-glow` (0,85 s) dentro del panel (`brilloPulso`, 1,2 s), el evento de una ficha hija corta antes de tiempo la animación del panel.
   - En `frontend/css/drag.css` (`L346`) falta la llave de cierre `}` del bloque `@keyframes emojiSube`.
8. **Selectores huérfanos en `drag.css` con trampa**: `.dropzone` (`L64`), `.dropzone.activa` (`L81`), `.panel-drag.completo` (`L143-L149`) y `.resultado-drag*` (`L229-L268`) no están en el HTML, **pero** `drag-mode.js` (`L89-L90`, `L175`, `L179`, `L184`) sí agrega y quita `.activa` sobre `#fichasOrig` y `#fichasDest` (que tienen clase `.fichas`, no `.dropzone`).
9. **Limpieza de timeouts y homonimia en `ejemplos-drawer.js`**:
   - `cambiarModo()` (`ui-controller.js:83`) solo invoca `iniciarDrag()` cuando el destino es un modo drag; al cambiar de `retro`/`eval` a `animacion` debe cancelar explícitamente los timeouts escalonados pendientes de `drag-mode.js`.
   - En `ejemplos-drawer.js:22-26`, la función local dentro de la IIFE se llama exactamente `usarEjemplo`: al delegar a la `usarEjemplo` global de `ui-controller.js` hay que renombrar o eliminar la local para no causar recursión infinita sobre sí misma.

---

## Fase 1: Estabilizar (bugs) — COMPLETADA

**Objetivo**: evitar estados rotos, vuelos a la esquina al cambiar de modo, zonas de drop difíciles de atinar, respuestas tardías, doble envío y bloqueos de botones cuando el usuario interactúa rápido.

**Mecanismo base compartido** (sustenta las tareas 1 a 7):
- Definir `let ejecucion = 0;`, `let enviando = false;` y el helper `cancelarVuelos()` en **`frontend/js/utils.js`**, ya que `index.html` lo carga en `L150` — antes que `app.js` (`L151`), `drag-mode.js` (`L152`), `ui-controller.js` (`L153`) y `ejemplos-drawer.js` (`L154`) — sin necesidad de alterar el orden de `<script>`.
- Todo envío válido y todo `cambiarModo()` incrementan `ejecucion`. Cada función asíncrona guarda `const miEjecucion = ejecucion;` al inicio y comprueba `if (miEjecucion !== ejecucion) return;` después de cada `await` (incluyendo cada paso del bucle en `animarVuelo()` y `reanimar()`).
- Envolver los flujos asíncronos en `try / finally` para restablecer `enviando` y botones solo si la ejecución sigue vigente (`if (miEjecucion === ejecucion)`).
- Llevar un arreglo sencillo de timers activos en `drag-mode.js` (`let timeoutsActivos = []`) que se limpia al limpiar panel, reiniciar, reenviar o cambiar de modo.

| Tarea | Problema | Solución mínima | Esfuerzo | Riesgo | Cómo probar |
|---|---|---|---|---|---|
| 1. Cambiar de modo durante "Ver oración corregida" y peticiones en vuelo (token `ejecucion` + cancelación) | Si se cambia de modo durante `animarVuelo()` (`app.js:109-158`), los paneles se vacían y `getBoundingClientRect()` da `0,0,0,0`, lanzando fichas hacia la esquina superior izquierda; al terminar, `revelarResultado()` (`L78-L91`) muestra "Otras posibilidades" (`#opcionesWrap`) en modo drag y reactiva `elBtnEnviar`. Además, si se cambia de modo mientras `consultarAPI()` espera (cuando `yaSeEnvio` aún es `false`), `cambiarModo()` (`ui-controller.js:50`) no limpia `#estadoMsg`, deja el input colapsado/`elBtnEnviar` deshabilitado y la respuesta tardía contamina `btnRevelar` u `oracionCorrecta`. | Definir `let ejecucion = 0`, `let enviando = false` y registro de vuelos activos en `utils.js`. Incrementar `ejecucion` en cada envío y en `cambiarModo()`, llamando además a `cancelarVuelos()` (`anim.cancel()` + `nodo.remove()`) y limpiando spinner `#estadoMsg`, error `#errorMsg`, `enviando = false`, `elBtnEnviar.disabled = false` e input expandido si había envío activo. Guardar `miEjecucion = ejecucion` al iniciar `mostrarYProcesar()`, `revelarResultado()`, `reanimar()` y `cargarPalabrasDrag()`, cortando tras cada `await` (y en cada iteración de `animarVuelo()`) si `miEjecucion !== ejecucion` antes de tocar `#opcionesWrap`, `btnRevelar`, `elBtnEnviar` o `oracionCorrecta`. | M | Medio: `.cancel()` en Web Animations API rechaza o evita `onfinish` según navegador; manejar `oncancel` o `finished.catch(() => {})` para no dejar promesas colgadas. | (a) Pulsar `Ver oración corregida` y cambiar a Retroalimentación a mitad del vuelo: las fichas voladoras desaparecen al instante, no vuelan a `(0,0)` ni aparece `#opcionesWrap`. (b) Con throttling lento en DevTools, enviar en Animación y cambiar de modo antes de la respuesta: desaparece el spinner, se reactiva Enviar y al llegar la respuesta no aparece `btnRevelar` ni se pisa `oracionCorrecta`. |
| 2. Zona de drop demasiado pequeña en paneles drag | Hay que soltar las fichas en el centro del panel inferior: `drag-mode.js:445-446` escucha solo en `#fichasOrig` y `#fichasDest` (`.fichas`, `min-height: 72px` en `styles.css:266-277`), dejando fuera el `padding: 28px 32px 32px` de `.panel` (`styles.css:213-222`) y `.panel-label`; `ui-controller.js:79` solo pone `.panel-drag` en `#panelResultado` (no en `#panelSuperior`); en Animación `.panel-resultado.listo` y `#panelSuperior` reciben eventos de puntero; y `dragleave` (`drag-mode.js:178-180`) quita `.activa` sin filtrar hijos, causando parpadeo (**por confirmar** detalle por navegador). | Añadir `elPanelSup` (`#panelSuperior`) en `dom.js`, alternar `.panel-drag` en ambos paneles desde `ui-controller.js`, y separar en `_configurarPanel(panel, contenedorFichas)` el nodo que escucha `dragover`/`dragleave`/`drop` (`elPanelSup` y `elPanelRes`) del contenedor `.fichas` (`elFichasOrig` y `elFichasDest`) donde inserta `_insertarFicha()`. Proteger los listeners con `if (!panel.classList.contains("panel-drag")) return;` para que nunca actúen en Animación. Conservar `min-height: 72px` y `flex-wrap: nowrap` de `styles.css` (ampliar la altura provocó scroll vertical en `1366x768`). En `_insertarFicha()` calcular cercanía 2D con las fichas y huecos del contenedor (aunque suelte en los márgenes), conservando la absorción de `.ficha-hueco` (imán). En `dragleave`, ignorar hijos con `if (e.relatedTarget && panel.contains(e.relatedTarget)) return;`, y limpiar `.activa` en `elPanelSup`/`elPanelRes` al hacer `dragend` o soltar en un hueco. | S | Bajo: cuidar que `.panel-drag.activa` dé feedback visual claro sin alterar el tamaño/aspecto base de `#panelSuperior` ni interferir con Animación. | En Retroalimentación a `1366x768`, comprobar que no hay scroll vertical, arrastrar una ficha y soltarla en las 4 esquinas, en el borde superior junto al título y sobre un `.ficha-hueco`; pasar sobre fichas ya colocadas sin parpadeo; y en Animación comprobar que los paneles no aceptan drops. |
| 3. Guard `puedeEnviar()` para Enter, botón, `editar()` y ejemplos | `app.js` (`L170-L172`) escucha `Enter` y llama a `enviar()` sin mirar si `elBtnEnviar.disabled` está activo; `usarEjemplo()` (`ui-controller.js:123`) tampoco lo comprueba; `editar()` (`ui-controller.js:110-113`) rehabilita `btnEnviar` aunque haya petición en vuelo. | Crear `puedeEnviar()` en `ui-controller.js` (`!enviando && elInput.value.trim().length > 0`). Usarlo en `enviar()`, en el `keydown` de `elInput` y en `usarEjemplo()`. En `editar()`, solo habilitar `elBtnEnviar` si `!enviando`. | S | Bajo: cuidar que `finally` siempre ponga `enviando = false` cuando la ejecución siga vigente. | Escribir una oración y pulsar `Enter` dos veces muy rápido (o clic en un ejemplo mientras carga): en Red solo debe salir 1 `POST /api/corregir`. |
| 4. Bloqueo de animaciones superpuestas en "Otras posibilidades" (`reanimar`) | Los botones de "Otras posibilidades" (`app.js:84-85`) llaman a `reanimar()` sin bloqueo; hacer clic varias veces seguidas superpone vuelos en pantalla y descoordina el panel inferior. | Al iniciar `revelarResultado()` o `reanimar()`, deshabilitar los botones `.opcion-btn` y bloquear `elBtnEnviar` (o comprobar un flag `animandoVuelo`) hasta concluir o cancelar el vuelo en `finally`. | S | Bajo: asegurar que si se salta o cancela el vuelo por cambio de modo, el flag se limpie en `finally`. | En Animación, revelar una oración con varias opciones y pulsar rápido 3 alternativas seguidas: solo debe ejecutarse un vuelo limpio a la vez. |
| 5. `try / finally` completo en flujos async y mensajes de error reales | `mostrarOriginales()` (`app.js:40`), `animarVuelo()` (`app.js:71`) y la preparación inicial de `cargarPalabrasDrag()` (`drag-mode.js:27-41`) están fuera del `try/catch`; no hay `finally`, así que cualquier fallo deja la UI trabada. Además se ignora `error.message` (el timeout de `api.js:35` nunca se muestra). | Envolver todo el flujo de `mostrarYProcesar()`, `revelarResultado()`, `reanimar()` y `cargarPalabrasDrag()` en `try / catch / finally`. En `catch`, mostrar `error.message` cuando sea legible (como timeout) o fallback `"No se pudo conectar con el servidor."`. En `finally`, restaurar `enviando = false` y `elBtnEnviar.disabled = false` solo si `miEjecucion === ejecucion`. | S | Bajo: asegura recuperación de UI incluso ante respuestas inesperadas del servidor. | Simular caída de backend o timeout (p. ej. devolviendo HTTP 500 o bloqueando `/api/corregir` en DevTools) y verificar que `btnEnviar` queda habilitado y el input expandido con el mensaje adecuado. |
| 6. Deshabilitar envío durante `cargarPalabrasDrag()` | `cargarPalabrasDrag()` (`drag-mode.js:20-57`) no deshabilita `elBtnEnviar` mientras espera `consultarAPI()`, permitiendo múltiples envíos simultáneos en Retroalimentación y Evaluación. | Compartir la misma bandera `enviando` y deshabilitar `elBtnEnviar = true` al inicio de `cargarPalabrasDrag()`, liberándolo en `finally` (respetando `miEjecucion === ejecucion`). | S | Bajo. | En Retroalimentación, enviar una frase con red lenta en DevTools y verificar que el botón Enviar queda deshabilitado hasta terminar la carga. |
| 7. Cancelar `setTimeout` escalonados en `drag-mode.js` | `_aplicarRetroalimentacion` (`drag-mode.js:247-265`) y `_aplicarEvaluacion` (`L338-L350`) programan `setTimeout` (`i * 120`, `i * 80` y `50 ms`) sin guardar IDs. Si el usuario pulsa Limpiar, Reiniciar o cambia de modo durante la animación, los callbacks tardíos insertan `.ficha-hueco`, mueven fichas o dejan `btnVerificar` mal calculado. | Guardar todos los IDs de `setTimeout` en `timeoutsActivos` y vaciarlos con `cancelarTimeoutsDrag()` en `limpiarPanelInferior()`, `reiniciarDrag()`, `iniciarDrag()`, `cargarPalabrasDrag()` y también explícitamente en `cambiarModo()` (incluso al pasar de drag a `animacion`). Añadir guarda al inicio de cada callback o comprobar que `miEjecucion === ejecucion`. | S | Bajo: elimina condiciones de carrera visuales en ambos modos drag. | En Retroalimentación con 6+ fichas mal ordenadas, pulsar `Verificar` y de inmediato `Limpiar panel`, `Reiniciar` o cambiar a `Animación`: no deben aparecer huecos grises ni activarse `Verificar` después. |
| 9. Cerrar `@keyframes emojiSube` en `drag.css` *(la antigua tarea 8 y el límite de confeti / `animationend` pasan a "Limitaciones conocidas")* | En `frontend/css/drag.css:346`, el bloque `@keyframes emojiSube` termina sin llave de cierre `}`. | Añadir `}` al final de `frontend/css/drag.css:346`. | S | Nulo. | Revisar `drag.css:342-347` y verificar en navegador que los estilos posteriores/animación de emoji parsean sin error CSS. |
| 10. Unificar `usarEjemplo` entre `ui-controller.js` y `ejemplos-drawer.js` | Existen dos `usarEjemplo`: una global en `ui-controller.js:123-126` y otra privada en la IIFE de `ejemplos-drawer.js:22-26`. Además de acceder directo a `document.getElementById("inputTexto")` y omitir futuros guards, conservar el mismo nombre dentro de la IIFE provocaría recursión si llama a `usarEjemplo(...)`. | Renombrar o eliminar la función interna en `ejemplos-drawer.js:22-26` (p. ej. `seleccionarEjemplo(frase)`), cerrar el drawer y delegar en la función global `usarEjemplo(frase)` (respetando `puedeEnviar()`). Dejar una única `usarEjemplo(texto)` en `ui-controller.js`. | S | Bajo. | Abrir el drawer lateral, pulsar una tarjeta de ejemplo y confirmar que cierra el drawer, rellena `#inputTexto` y respeta el bloqueo `puedeEnviar()` sin error de recursión. |
| 11. Hotfix: política "el último gana" en `usarEjemplo()` | Si hay una oración cargando o animando y el usuario abre el drawer lateral para elegir otro ejemplo, `puedeEnviar()` bloquea el cambio y obliga a esperar hasta que termine el análisis actual. | Extraer `cancelarOperacionEnCurso()` en `utils.js` (reutilizada en `cambiarModo()`, `reiniciar()` y `usarEjemplo()`): si el ejemplo elegido coincide con el que está en curso, solo cierra el drawer; si es distinto, cancela vuelos/timeouts/petición previa mediante token `ejecucion` y lanza el nuevo ejemplo en los 3 modos, manteniendo `Enter` y `Enviar` bloqueados contra doble envío. | S | Bajo: respuestas canceladas quedan descartadas por `miEjecucion === ejecucion`. | Enviar un ejemplo lento, abrir el drawer a mitad de carga/vuelo y elegir otro ejemplo distinto: debe cancelar el anterior y cargar el nuevo en los 3 modos. |
| 12. Hotfix drag: selección invisible y fantasma de arrastre por ficha (`7bf84df`) | Al arrastrar desde el espacio blanco alrededor de las fichas en modos drag se creaba una selección DOM invisible; al agarrar una ficha, Chromium renderizaba toda la fila encogida como fantasma aunque solo pegaba una ficha. | Añadir `.zona`, `.panel` y `.fichas` a `user-select: none` (manteniendo `#inputTexto` seleccionable), limpiar `window.getSelection()` en `mousedown`/`dragstart` y fijar `e.dataTransfer.setDragImage(ficha, ...)` en `_crearFichaDrag()`. | S | Bajo. | Arrastrar arriba/entre fichas hacia abajo y luego arrastrar un bloque en Retroalimentación y Evaluación: solo debe verse la ficha individual. |
| 13. Hotfix drag: activar `Verificar` si las fichas ya bajaron antes de responder la API (`4a4df0e`) | Si el estudiante bajaba todas las fichas al panel inferior mientras `consultarAPI()` seguía cargando, `elBtnVerificar` quedaba deshabilitado al llegar `oracionCorrecta` hasta mover otra ficha. | Llamar a `_actualizarVerificar()` justo después de asignar `oracionCorrecta` en `cargarPalabrasDrag()` (protegido por `if (miEjecucion !== ejecucion) return;`). | S | Bajo. | Con red lenta en DevTools, bajar todas las fichas mientras aparece `"Preparando..."`: `Verificar` se habilita automáticamente al terminar la API. |

### Decisión (fuera del alcance obligatorio de Fase 1)

- **Soporte táctil en modos drag** (`utils.js`, `drag-mode.js`): decidido documentarlo en **Limitaciones conocidas** (no como tarea pendiente), ya que el uso previsto es escritorio/proyector con ratón.

**Commit sugerido al cerrar la Fase 1**:
`fix(frontend): estabilizar cambio de modo en vuelo, zona de drop y concurrencia`

**Lista de verificación manual (Fase 1)**:
- [x] Cambiar de modo a mitad de "Ver oración corregida" no dispara fichas a la esquina, no muestra "Otras posibilidades" en drag y mantiene el botón Enviar consistente.
- [x] Cambiar de modo durante una petición lenta en vuelo descarta la respuesta tardía sin mostrar `btnRevelar` ni pisar `oracionCorrecta`.
- [x] Soltar fichas cerca de bordes y esquinas del panel superior e inferior funciona sin apuntar al centro y sin parpadeo al pasar sobre fichas existentes.
- [x] Doble `Enter` rápido, `editar()` durante carga y clic repetido en `Enter`/`Enviar` solo disparan una petición HTTP.
- [x] Clics rápidos en "Otras posibilidades" no superponen vuelos ni dejan `.ficha-voladora` en pantalla.
- [x] Con backend apagado o timeout simulado, `btnEnviar` y el input recuperan su estado y muestran mensaje claro.
- [x] Pulsar `Limpiar` o `Reiniciar` justo tras `Verificar` en Retroalimentación/Evaluación no deja huecos tardíos.
- [x] `drag.css` cierra correctamente `@keyframes emojiSube`.
- [x] Al hacer clic en una tarjeta del drawer lateral se cierra el panel y se reutiliza `usarEjemplo` sin recursión.
- [x] Al elegir otro ejemplo distinto desde el drawer durante una carga o vuelo en curso, se cancela la operación previa ("el último gana") y el mismo ejemplo solo cierra el drawer.
- [x] Arrastrar desde el espacio blanco sobre los bloques y luego agarrar una ficha muestra solo esa ficha como fantasma de arrastre (tarea 12).
- [x] Bajar todas las fichas antes de que responda la API habilita automáticamente `Verificar` en cuanto llega la respuesta (tarea 13).

---

## Fase 2: Interfaz, accesibilidad y animaciones — COMPLETADA

**Objetivo**: que la app sea operable por teclado, comprensible para lectores de pantalla y personas sordas, segura ante usuarios sensibles al movimiento, y con control explícito sobre carga y errores.

> **Estado — Fase 2 COMPLETADA**:
> - **2A**: escalado continuo de fichas para oraciones largas (`--escala`, `ajustarEscala()` con `ESCALA_MIN = 0.7`, `.zona-wrap` solo por debajo de `ESCALA_MIN`, recálculo en `resize` y fix de limpieza previa en drag `7c5f8a1`).
> - **2B**: bloqueo de selección de texto en interfaz (`user-select: none`, manteniendo `#inputTexto` seleccionable), cursores `grab`/`grabbing`/`default` y estado `.ficha.arrastrando` sin cambio de tamaño (`372d64e`).
> - **2C (Tarea 1)**: feedback gráfico accesible de 3 estados centrado y proporcional a pantalla (`clamp(140px, 22vmin, 220px)`), borde fino `1.5px` con fondo translúcido esmerilado, sin letras ni rojo — anillo verde al 100% + pulgar arriba + confeti moderado (32 piezas) en acierto total, anillo proporcional en ámbar suave (`#d49a3a`) con centro limpio en avance parcial de Retroalimentación, y dos flechas de intercambio azules (`#2563a8`) al volver a intentar — con limpieza de nodos previos, `animationend` filtrado + `setTimeout` de respaldo y `prefers-reduced-motion: reduce` en feedback drag, confeti y spinners (`4cd185f`–`24807fb`).
> - **Tarea 3 (accesibilidad básica)**: `role="status" aria-live="polite"` en `#estadoMsg`, `role="alert"` en `#errorMsg`, `aria-label` + `aria-hidden="true"` en los 3 botones de `.acciones-drag`, foco tenue estilo buscador en `#inputTexto` y `:focus-visible` morado tenue en botones/fichas (`ce12adc` + ajuste final de foco).
> - **Tarea 4 (estados explícitos)**: aviso `"Escribe o elige una oración primero."` en envío vacío (sin mover layout, `position: fixed`), botón único `#btnReintentar` respetando `puedeEnviar()` y token `ejecucion`, carga integrada como spinner en `#btnRevelar` (Animación) y `#btnVerificar` (drag), "Otras posibilidades" desplegable (`<details>`) plegado por defecto y rediseño visual de baja fatiga del panel de ejemplos (`0a74fa9`–`2f36076` + ajuste de paleta sin rojos).
>
> *Descartadas*: la antigua Tarea 5 (`"Saltar animación"`), la extensión de `prefers-reduced-motion` al vuelo pedagógico de Animación (ya cubierto en 2C donde hay confeti/sacudidas/spinners y riesgo de nodos colgados) y la Tarea 6 (teclado alterno en drag). Quedamos listos para iniciar la **Fase 3**.

| Tarea | Problema | Solución mínima | Esfuerzo | Riesgo | Cómo probar |
|---|---|---|---|---|---|
| 1. Feedback visual accesible para personas sordas *(COMPLETADA — Etapa 2C)* | Al acertar en drag solo había brillo + confeti y al fallar emojis `'🔄'`/`'🔂'` ambiguos. | Implementado sistema gráfico de 3 estados en `utils.js`, `drag-mode.js` y `drag.css` centrado y proporcional a pantalla (sin letras, sin `✗`, sin rojo): acierto total (anillo verde al 100% + pulgar arriba + brillo suave + confeti moderado de 32 piezas), avance parcial en Retroalimentación (anillo SVG proporcional ámbar suave `#d49a3a` con centro limpio) y volver a intentar (dos flechas de intercambio azules `#2563a8`), con limpieza previa de nodos/confeti, `animationend` filtrado (`e.target === panelEl`/`el`), `setTimeout` de respaldo y soporte `prefers-reduced-motion: reduce`. | S | Bajo. | Probado a mano en Retroalimentación y Evaluación con movimiento normal y `prefers-reduced-motion: reduce`. |
| 3. Accesibilidad básica (`aria-live`, `:focus-visible`, `aria-label`) *(COMPLETADA)* | `#estadoMsg` sin `aria-live`, `#errorMsg` sin `role="alert"`, botones solo-ícono sin `aria-label` ni `aria-hidden` en `<svg>`, y sin `:focus-visible`. | Añadidos `role="status" aria-live="polite"` en `#estadoMsg`, `role="alert"` en `#errorMsg`, `aria-label` claros y `aria-hidden="true"` en los `<svg>` de `.acciones-drag`, foco tenue en `#inputTexto` y `:focus-visible` morado tenue en botones, `<summary>` y `.ficha`. | S | Bajo. | Navegar con `Tab`/`Shift+Tab` e inspeccionar atributos ARIA en DevTools. |
| 4. Estados explícitos: cargando, error con "Reintentar" y vacío *(COMPLETADA)* | Envío vacío fallaba en silencio y error de red no ofrecía reintento directo; `#errorMsg` desplazaba el layout. | Aviso en envío vacío (`"Escribe o elige una oración primero."`) que se oculta al escribir, `#btnReintentar` único respetando `puedeEnviar()`/`ejecucion`, `#errorMsg` fijo sin empujar el layout, y carga como spinner en los botones verdes centrales (`#btnRevelar` y `#btnVerificar`). | S | Bajo. | Enviar vacío y simular caída de backend + `Reintentar`. |
| 6. Teclado alterno para mover fichas en drag (**DESCARTADA por ahora**) | Los modos Retroalimentación y Evaluación solo permiten reordenar arrastrando con ratón. | Descartada por ahora (ver **Qué NO haremos y por qué**): la app está pensada para estudiantes sordos y se usa con ratón en escritorio. | L | Medio. | N/A. |

### Pulido visual (propuestas de gamificación — solo para elegir)

Propuestas pequeñas y opcionales para enriquecer la experiencia; **no se implementan** hasta que el desarrollador elija cuáles incorporar:

| Idea | Qué aporta | Esfuerzo | Riesgo |
|---|---|---|---|
| 1. Contador de intentos y racha | Muestra cuántos intentos lleva la oración actual y cuántas oraciones seguidas se resolvieron al primer intento en la sesión. | S | Bajo: solo estado en memoria y una línea discreta sobre el panel. |
| 2. Estrellas por oración sin errores | Otorga de 1 a 3 estrellas según los intentos al completar una oración en Retroalimentación o Evaluación. | S | Bajo: requiere definir los umbrales (p. ej. 1 intento = 3★, 2 = 2★, 3+ = 1★). |
| 3. Efecto de "encaje" al soltar ficha | Micro-animación breve (escala o pulso corto) al soltar una ficha en el panel inferior o cuando absorbe un hueco con el imán; respeta `prefers-reduced-motion`. | S | Bajo: una clase CSS transitoria al insertar la ficha. |
| 4. Progreso entre oraciones del corpus | Muestra avance en el corpus de ejemplos (p. ej. `4 / 25`) y marca las tarjetas ya completadas dentro del drawer lateral (persistencia en `localStorage` vs solo sesión **por confirmar**). | M | Bajo: exige asociar cada ejemplo del `CORPUS` con su estado completado. |
| 5. Reordenamiento en vivo al arrastrar | Cuando la ficha pasa sobre la oración, las demás se apartan para abrir un espacio donde caerá, en lugar de que la ficha arrastrada se vea translúcida encima de otra. Va después de cerrar la Fase 2. | M-L | Medio-alto (interactúa con el imán, los huecos y la escala). |

**Commit sugerido al cerrar la Fase 2**:
`feat(frontend): feedback visual accesible, reduced-motion, reintento y saltar animacion`

**Lista de verificación manual (Fase 2)**:
- [x] **(Etapa 2A)** Oraciones de 1 a 5 palabras conservan tamaño original (`--escala: 1`) y oraciones de 8–15 palabras se ajustan dentro del panel en los 3 modos sin scroll vertical.
- [x] **(Etapa 2B)** La interfaz no selecciona texto al hacer clic/arrastrar (salvo `#inputTexto`) y las fichas muestran cursor `grab`/`grabbing`/`default` y aspecto elevado sin deformarse.
- [x] **(Etapa 2C)** Feedback visual de 3 estados (anillo verde 100% + pulgar arriba + confeti moderado; anillo parcial proporcional ámbar suave con centro limpio; flechas azules de intercambio) centrado, proporcional a pantalla, sin `🔄`/`🔂` ni rojo, y respetando `prefers-reduced-motion: reduce`.
- [x] Toda la interfaz es navegable con `Tab` y foco visible morado tenue; los botones solo-ícono tienen `aria-label` claro.
- [x] Enviar vacío avisa al usuario sin mover layout; un fallo de servidor muestra botón `Reintentar` funcional; la carga se muestra como spinner en los botones verdes centrales.

---

## Fase 3: Limpieza barata (con tiempo acotado)

**Objetivo**: eliminar deuda técnica pequeña que confunde a quien lee el código (tokens CSS sin uso, reglas rotas, comentarios que mienten y lógica de envío duplicada) sin reescribir la arquitectura.

| Tarea | Problema | Solución mínima | Esfuerzo | Riesgo | Cómo probar |
|---|---|---|---|---|---|
| 1. Tokens únicos de color en CSS/JS *(COMPLETADA)* | `styles.css` definía `--c1`..`--c7` sin uso; `ejemplos.css` ya quedó alineado con `:root` en `2f36076`/`2e808bc`. | Eliminados `--c1`..`--c7` muertos de `styles.css`, anotado `COLORES` en `utils.js` como paleta única de las fichas del tablero y comprobado contraste WCAG AA con texto blanco (`>= 3.0:1` en los 9 colores). | S | Bajo. | Cargar ejemplos en los 3 modos y comprobar que los colores de fichas y drawer no cambian. |
| 2. Quitar `!important`, borrar selectores huérfanos y unificar breakpoints *(COMPLETADA)* | `drag.css` conservaba selectores sin uso, 5 `!important` y breakpoint `600px` distinto al `640px` de `ejemplos.css`. | Eliminados `.dropzone*`, `.panel-drag.completo*` y `.resultado-drag*`; movido `cursor: grab` al CSS quitando `ficha.style.cursor` y los 5 `!important` de `drag.css`; unificado `@media (max-width: 640px)` en 3 commits independientes. | S | Bajo. | Probado en los 3 modos en `1366×768` y `375px`. |
| 3. Corregir comentarios que contradicen el código | `dom.js:4` dice que ningún módulo usa `getElementById` (pero `ejemplos-drawer.js:2-6,23` y `ui-controller.js:55` sí lo usan); `app.js:3,44` y `drag-mode.js:3,44` dicen que `consultarAPI` está en `utils.js` (vive en `api.js`); `drag.css:4` dice que nunca sobreescribe `styles.css`; `ui-controller.js:5` dice que el HTML solo llama funciones suyas (`index.html:97,108` llaman a `app.js` y `drag-mode.js`). | Actualizar esos comentarios para que describan la realidad actual y retirar notas internas de borrador (`app.js:5`, `utils.js:3-4`). | S | Nulo (solo comentarios). | Lectura rápida de cabecera de cada archivo tras editar. |
| 4. Extraer parte común del flujo de envío (`app.js` y `drag-mode.js`) | `mostrarYProcesar()` (`app.js:23-61`) y `cargarPalabrasDrag()` (`drag-mode.js:20-57`) duplican validación de input, ocultado de error, colapso de input, `mostrarEstado`, llamada a `consultarAPI`, manejo de error y desbloqueo. Esto duplica los fixes de la Fase 1. | Extraer una única función auxiliar (p. ej. `solicitarCorreccion(texto, textoCarga, onExito)` en `ui-controller.js` o `utils.js`) que encapsule token de ejecución, `puedeEnviar`, estado de carga, `consultarAPI` y `try/catch/finally`, dejando a cada modo solo su renderizado previo y posterior. | M | Medio: si se extrae mal, puede mezclar tiempos de `mostrarOriginales()` (que hoy corre antes de `consultarAPI` en Animación). Mantener el callback o paso previo simple. | Ejecutar los casos de prueba de envío en Animación y Retroalimentación/Evaluación, incluyendo errores de red. |
| 5. Migración a `type="module"` + `main.js` + quitar los 9 `onclick` (**Opcional**) | El HTML tiene 9 `onclick="..."` inline y 8 `<script>` en orden manual; todo vive en `window`. No causa un bug inmediato si la Fase 1 está hecha, por lo que no debe bloquear lo demás. | **Solo si sobra tiempo al final**: añadir `<script type="module" src="./js/main.js">`, usar `import`/`export` explícitos entre los archivos existentes y enlazar los 9 botones con `addEventListener` desde `main.js` (quitando los `onclick` del HTML). | L | Medio: obliga a servir siempre vía servidor HTTP (FastAPI ya lo hace en `127.0.0.1:8000`, no `file://`) y revisar referencias cruzadas entre los 8 archivos. | Probar toda la app servida por FastAPI (`uvicorn`) sin errores de consola y comprobar que la lista de verificación manual pasa intacta. |

**Commit sugerido al cerrar la Fase 3**:
`chore(frontend): limpiar CSS muerto, comentarios desactualizados y flujo comun de envio`

**Lista de verificación manual (Fase 3)**:
- [ ] `grep` confirma cero referencias residuales a selectores CSS eliminados.
- [ ] Los 3 modos funcionan en escritorio y móvil (`<= 640px`) sin solapamiento entre selector de modo y botón de ejemplos.
- [ ] Ningún comentario de cabecera en `frontend/js/` o `frontend/css/` contradice al código.
- [ ] Envío en Animación y en modos drag funciona igual que al final de la Fase 1 tras extraer la función común.

---

## Fase 4: Presentación del proyecto

**Objetivo**: demostrar capacidad de prueba en la lógica pura sin sobreingeniería y dejar el repositorio presentable y ejecutable en menos de 2 minutos para cualquier revisor.

| Tarea | Problema | Solución mínima | Esfuerzo | Riesgo | Cómo probar |
|---|---|---|---|---|---|
| 1. Extraer lógica pura a `frontend/js/evaluador.js` + 5–6 tests con `node --test` | Hoy la comparación de respuestas (`_aplicarRetroalimentacion`, `_aplicarEvaluacion`) y el filtrado de alternativas (`app.js:73-76`) están mezclados con llamadas al DOM (`dataset`, `classList`), impidiendo probar las reglas sin navegador. | Crear **un solo archivo nuevo**, `frontend/js/evaluador.js`, con funciones puras sin DOM: `normalizarPalabra`, `evaluarPosiciones(usuario, esperada)`, `evaluarCompleta(usuario, esperada)` y `filtrarOpciones(opciones, principal)`. Cargarlo en `index.html` antes de `app.js`/`drag-mode.js` y exportarlo condicionalmente (`if (typeof module !== 'undefined') module.exports = ...`) para importarlo desde `tests/evaluador.test.js` con `node --test` (requiere Node >= 18, **por confirmar** versión disponible en el entorno). Escribir 5–6 tests: coincidencia exacta, mayúsculas/puntuación, palabras repetidas, posición parcial en retroalimentación, orden totalmente incorrecto y filtrado de opción principal duplicada. | M | Bajo: mantener compatibilidad con `<script>` clásico en navegador si no se hizo el opcional de `type="module"`. | Ejecutar `node --test tests/evaluador.test.js` y verificar 100% en verde; además probar Retroalimentación, Evaluación y Alternativas en el navegador. |
| 2. Crear `README.md` en la raíz | No existe `README.md` en el proyecto; quien abre el repositorio no ve de inmediato qué hace la aplicación, cómo correrla ni las decisiones técnicas de backend/frontend. | Escribir `README.md` conciso con: (1) qué resuelve la app y los 3 modos pedagógicos; (2) 3 GIFs cortos (uno por modo: Animación, Retroalimentación, Evaluación); (3) cómo levantarlo en **3 comandos** (activar venv, instalar requisitos si aplica, `uvicorn backend.app.main:app` o `python backend/app/main.py` — **por confirmar** comando exacto recomendado); (4) mapa corto de estructura (`backend/`, `frontend/`, `baseline/`, `tests/`); (5) decisiones de diseño (por qué vanilla JS sin framework, tokens de color con base bibliográfica, lock/precarga en backend); (6) limitaciones conocidas (solo escritorio en HTML5 Drag & Drop si se decidió no hacer Pointer Events, dependencia del analizador morfológico y comportamiento sin verbo). | M | Bajo: revisar que los GIFs pesen poco y las rutas/comandos funcionen en una clonación limpia. | Seguir los 3 comandos en una terminal limpia, abrir `http://127.0.0.1:8000` y validar que todos los enlaces y GIFs del `README.md` renderizan bien. |

**Commit sugerido al cerrar la Fase 4**:
`test+docs(frontend): extraer evaluador puro con tests y agregar README`

**Lista de verificación manual (Fase 4)**:
- [ ] `node --test tests/evaluador.test.js` ejecuta los 5–6 casos y todos pasan.
- [ ] Los 3 modos siguen funcionando en el navegador usando `evaluador.js`.
- [ ] `README.md` se lee claro, muestra los 3 GIFs y sus 3 comandos arrancan el proyecto sin pasos ocultos.

---

## Casos de prueba manual (suite de aceptación final)

Ejecutar esta matriz completa en el navegador (`http://127.0.0.1:8000`) tras completar las fases:

| # | Escenario | Pasos | Resultado esperado |
|---|---|---|---|
| 1 | **Envío vacío** | Dejar `#inputTexto` vacío (o solo espacios) y pulsar `Enviar` o `Enter`. | No llama a `/api/corregir`; muestra aviso claro al usuario y mantiene foco en el input. |
| 2 | **Enter doble / doble clic** | Escribir `"casa la es grande"` y pulsar `Enter` dos veces rápido (o clic en un ejemplo mientras carga). | Solo se envía **1** petición `POST /api/corregir`; `btnEnviar` queda deshabilitado hasta terminar. |
| 3 | **Cambiar de modo a mitad de petición o de vuelo** | (a) Con throttling lento en DevTools, enviar en Animación y cambiar a Retroalimentación antes de la respuesta. (b) En Animación pulsar `Ver oración corregida` y cambiar a Evaluación a mitad del vuelo. | En (a) la respuesta tardía se descarta sin mostrar `btnRevelar` ni rellenar `oracionCorrecta`. En (b) las fichas no vuelan a `(0,0)`, no aparece "Otras posibilidades" y no queda `.ficha-voladora` ni errores en consola. |
| 4 | **Zona de drop amplia sin parpadeo** | En Retroalimentación, arrastrar una ficha sobre el panel inferior, cruzar por encima de fichas existentes y soltarla cerca de los bordes superior, inferior, izquierdo y derecho. | Acepta el drop en toda el área del `.panel` (no solo en el centro), inserta en la posición más cercana y `.activa` no parpadea al cruzar hijos. |
| 5 | **Clics repetidos en alternativas** | En Animación revelar una oración con varias opciones (p. ej. `"libros los leen niños los"`), desplegar `"Otras posibilidades"` y hacer clic rápido 3 veces en distintos botones. | Las animaciones no se superponen; las fichas no desaparecen ni quedan `.ficha-voladora` pegadas en pantalla. |
| 6 | **Backend apagado, timeout y Reintentar** | Apagar el backend (o bloquear `/api/corregir` / simular timeout >31 s), enviar oración; luego restaurar backend y pulsar `Reintentar`. | Muestra mensaje comprensible (diferenciando timeout si ocurrió), desbloquea input y botones; al pulsar `Reintentar` procesa la oración sin errores. |
| 7 | **Palabras repetidas** | Probar `"libros los leen niños los"` o `"juega niña la con pelota amarilla la"` en Animación y Retroalimentación. | En Animación vuelan dos fichas distintas para `"los"`/`"la"` (no siempre la misma); en Retroalimentación la validación evalúa cada posición independientemente. |
| 8 | **Tildes, puntuación y entrada sin verbo** *(diferido — ver Limitaciones conocidas)* | Probar `"él come manzana una"`, `"casa. la es grande"` y `"casa"` (sin verbo) contra el backend real. | **Fuera de Fase 1**: actualmente `"casa."` no empareja con `"casa"` y `"falta verbo"` se muestra como fichas; su resolución queda registrada en **Limitaciones conocidas**. |
| 9 | **Verificar durante animaciones (Retro y Eval)** | En Retroalimentación enviar oración de 6+ palabras, desordenar todas, pulsar `Verificar` e inmediatamente pulsar `Limpiar panel` o `Reiniciar`. | Los `setTimeout` pendientes se cancelan: no aparecen `.ficha-hueco` rezagados, no quedan fichas mal movidas y `btnVerificar` permanece deshabilitado. |
| 10 | **Feedback visual accesible, confeti y `prefers-reduced-motion`** | Acertar, avanzar parcialmente y fallar en Evaluación/Retroalimentación; repetir luego con `prefers-reduced-motion: reduce` activo. | Anillo verde al 100% + pulgar arriba + confeti moderado al acertar; anillo ámbar parcial en Retroalimentación; flechas azules al reintentar. Con movimiento reducido no quedan nodos huérfanos. |

---

## Limitaciones conocidas

Aspectos detectados y contrastados con el código que quedan **fuera de la Fase 1** (pendientes de decisión o de fases futuras):

1. **Puntuación pegada y entradas sin verbo (antigua tarea 8)**:
   - `animarVuelo()` (`app.js:135-136`) y el evaluador en `drag-mode.js` (`L235`, `L323-326`) comparan palabras con `toLowerCase()` exacto. Según `backend/core/servicios/analizador.py:30-35`, `generar_frases.py:247` y `baseline/resultado_fase4.json`, el backend conserva tildes y mayúsculas originales pero spaCy separa la puntuación final pegada (`"casa."` → `"casa"`), mientras el frontend parte con `split(/\s+/)` y conserva `"casa."`, impidiendo el vuelo o la coincidencia.
   - En entradas sin verbo (`baseline/resultado_fase4.json`, casos `12`, `13`, `14`), el backend responde HTTP 200 con `texto_corregido: "No se pudo construir oración (falta verbo)"`, que el frontend hoy trata como fichas normales.
   - Queda **por confirmar** contra el servidor vivo cómo tokeniza signos de apertura pegados (`¿`, `¡`), si la normalización futura debe tolerar o exigir tildes, y si el mensaje de falta de verbo debe mostrarse como aviso en vez de fichas.
2. **Soporte táctil en modos drag**: HTML5 Drag & Drop (`utils.js`, `drag-mode.js`) no opera en dispositivos táctiles sin migrar a Pointer Events o añadir fallback de toque. Se documenta como limitación conocida (no como tarea pendiente) al estar orientada a escritorio/proyector con ratón.

---

## Qué NO haremos y por qué

Para que el plan quepa en fines de semana y no introduzca complejidad artificial en una app de ~1.100 líneas de JS:

- **No implementaremos teclado alterno para mover fichas en drag (antigua Tarea 6 de Fase 2) por ahora**: la app está pensada para estudiantes sordos y se usa con ratón en escritorio; añadir selección y reordenamiento completo por teclado en drag implica complejidad desproporcionada para el uso real actual.

- **No usaremos frameworks ni bundlers (React, Vue, SvelteKit, Vite, Webpack)**: el proyecto no tiene build step, se sirve directo desde FastAPI y un bundler añadiría configuración y dependencias sin resolver ninguno de los bugs reales.
- **No aplicaremos Strategy pattern ni inyección de dependencias**: con solo 3 modos (donde dos comparten casi toda la mecánica), las tablas declarativas de `ui-controller.js` y funciones simples son suficientes; abstraer interfaces y factorías añadiría ceremonia para un solo desarrollador.
- **No crearemos un store central reactivo**: basta con centralizar el token `ejecucion`, el flag `enviando` y eliminar estados duplicados en lo imprescindible; un bus de eventos o store genérico complicaría depurar el flujo lineal.
- **No dividiremos en una estructura de 20+ archivos ni aplicaremos ITCSS en 5 capas**: 8 archivos JS y 3 CSS están en el tamaño ideal para navegar rápido; partirlos en microarchivos dispersaría el código sin ganancia real para un proyecto de esta escala.
