# Changelog

Registro de cambios relevantes del proyecto **Corrector de Oraciones** a partir de la versión `1.1.0`.

## [1.1.0]

### Documentación
- Agregado `docs/FRONTEND_MEJORAS.md` con el plan por etapas del frontend y la sección de `Limitaciones conocidas`.

### Corregido
- **Etapa 1A — Invalidación de vuelos y peticiones al cambiar de modo o reiniciar** (`utils.js`, `app.js`, `drag-mode.js`, `ui-controller.js`): añadido token incremental `ejecucion` y `cancelarVuelos()` sobre las animaciones activas para evitar fichas volando a la esquina `(0,0)`, aparición de "Otras posibilidades" en modo drag y respuestas tardías que sobrescribían el estado al cambiar de modo o reiniciar en pleno vuelo/petición.
- **Etapa 1B (tarea 3) — Guard `puedeEnviar()` para evitar doble envío** (`utils.js`, `ui-controller.js`, `app.js`): agregada la bandera compartida `enviando` y `puedeEnviar()` en `Enter`, `enviar()`, `editar()` y `usarEjemplo()` para impedir envíos duplicados o reactivación prematura del botón mientras hay una solicitud en curso.
- **Etapa 1B (tarea 6) — Bloqueo de envío en modos drag** (`drag-mode.js`): deshabilitado `elBtnEnviar` y activada la bandera `enviando` dentro de `cargarPalabrasDrag()` mientras espera la respuesta de la API.
- **Etapa 1B (tarea 5) — `try / finally` completo y errores reales de red/timeout** (`utils.js`, `app.js`, `drag-mode.js`): cubierto el flujo completo de `mostrarYProcesar()` y `cargarPalabrasDrag()` en `try / catch / finally`, restableciendo el estado solo si `miEjecucion === ejecucion`, y añadido `obtenerMensajeError()` para mostrar mensajes de timeout o HTTP desde `api.js`.
- **Etapa 1B (tarea 4) — Bloqueo de animaciones superpuestas en alternativas** (`utils.js`, `ui-controller.js`, `app.js`, `styles.css`): añadida bandera `animandoVuelo`, deshabilitación visual y funcional de `.opcion-btn` y `elBtnEnviar` durante `revelarResultado()` y `reanimar()`, con limpieza en `finally` solo cuando `miEjecucion === ejecucion`.
- **Etapa 1C (tarea 2) — Zona de drop ampliada a todo el panel e inserción por cercanía 2D** (`dom.js`, `ui-controller.js`, `drag-mode.js`, `drag.css`): movidos los listeners de drag & drop a `#panelSuperior` y `#panelResultado`, filtrado de `dragleave` con `panel.contains(e.relatedTarget)`, ampliación de `.panel-drag .fichas` (`min-height: 120px`, `flex-wrap: wrap`), cálculo 2D de posición más cercana preservando `.ficha-hueco` e imán, y bloqueo explícito fuera de modos drag.
- **Etapa 1C (ajuste tarea 2) — Restauración de altura base en paneles drag** (`drag.css`): eliminado el bloque `.panel-drag .fichas` (`min-height: 120px; flex-wrap: wrap`) para volver a las dimensiones originales de `0d72ebd` y evitar scroll vertical en `1366x768`, conservando `.panel-drag.activa`, listeners en `.panel`, guard `relatedTarget` e inserción por cercanía.
- **Etapa 1D (tarea 7) — Cancelación de `setTimeout` escalonados en modos drag** (`drag-mode.js`, `ui-controller.js`): registrados todos los timers escalonados de Retroalimentación y Evaluación en `timeoutsActivos` para cancelarlos con `cancelarTimeoutsDrag()` al verificar, limpiar panel, reiniciar, reenviar o cambiar de modo.
- **Etapa 1D (tarea 10) — Unificación de `usarEjemplo`** (`ejemplos-drawer.js`): eliminada la función homónima local y el acceso directo a `#inputTexto`, renombrando el manejador a `seleccionarEjemplo()` para delegar en la `usarEjemplo()` única de `ui-controller.js` y respetar el guard de envío/vuelo.
- **Etapa 1D (tarea 9, alcance reducido) — Cierre de `@keyframes emojiSube`** (`drag.css`): agregada la llave `}` faltante al final de `@keyframes emojiSube`.
- **Etapa 2A — Escalado de fichas para oraciones largas** (`index.html`, `dom.js`, `utils.js`, `app.js`, `drag-mode.js`, `ui-controller.js`, `styles.css`, `drag.css`): agregado `data-tam` (`base`/`m`/`s`/`xs`) en `#zona` según el total de palabras al cargar la oración (estable al mover entre paneles), escalado progresivo de `.ficha`/`.ficha-ghost`/`.ficha-voladora`/`.ficha-hueco`, `safe center` y `flex-wrap: wrap` únicamente en el tramo `12+` sin alterar las oraciones de 1–5 palabras ni añadir altura extra.
