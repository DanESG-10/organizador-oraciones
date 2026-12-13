// =========================
// ui-controller.js
// Responsabilidad única: gestionar el estado de modo y coordinar la UI.
// Depende de: corpus.js, dom.js, utils.js, app.js, drag-mode.js (deben cargarse antes).
// Coordina las acciones globales del HTML (las específicas de modo viven en app.js y drag-mode.js).
// Para agregar un modo: añadir una entrada en TITULOS, LABELS, ES_DRAG y ACCION_ENVIO.
// =========================

// ── ESTADO DE MODO ────────────────────────────────────
let modoActivo = 'animacion';

// Flag compartido con app.js y drag-mode.js.
// Se activa cuando el usuario envía una oración y recibe respuesta.
// cambiarModo() lo consulta para decidir si resetea los paneles.
let yaSeEnvio = false;
function marcarEnvio()   { yaSeEnvio = true;  }
function resetearEnvio() { yaSeEnvio = false; }

// ── CONFIGURACIÓN POR MODO ────────────────────────────
// Agregar un modo nuevo = una entrada en cada tabla, nada más.
// Ninguna función de abajo necesita saber qué modos existen.
const TITULOS = {
  animacion : 'Corrector de Oraciones',
  retro     : 'Retroalimentación',
  eval      : 'Evaluación'
};

const LABELS = {
  animacion : { superior: 'Oración ingresada', inferior: 'Oración corregida' },
  retro     : { superior: '',                  inferior: 'Tu oración'        },
  eval      : { superior: '',                  inferior: 'Tu oración'        }
};

// Qué función ejecutar al enviar según el modo activo.
// app.js y drag-mode.js deben cargarse antes para que estas referencias resuelvan.
const ACCION_ENVIO = {
  animacion : mostrarYProcesar,    // app.js
  retro     : cargarPalabrasDrag,  // drag-mode.js
  eval      : cargarPalabrasDrag,  // drag-mode.js
};

// Si el modo usa drag & drop — controla visibilidad de paneles y botones.
const ES_DRAG = {
  animacion : false,
  retro     : true,
  eval      : true,
};

// Cancela cualquier petición, vuelo o timer drag en curso y restaura controles.
function cancelarOperacionEnCurso() {
  ejecucion++;
  enviando = false;
  animandoVuelo = false;
  textoEnCurso = '';
  cancelarVuelos();
  cancelarTimeoutsDrag();
  ocultarEstado(elEstadoMsg);
  ocultarError(elErrorMsg);
  elBtnEnviar.disabled = false;
  elBtnRevelar.classList.remove('cargando', 'visible');
  elBtnRevelar.disabled = false;
  elBtnRevelar.setAttribute('aria-busy', 'false');
  elBtnVerificar.classList.remove('cargando');
  elBtnVerificar.setAttribute('aria-busy', 'false');
  _setOpcionesDeshabilitadas(false);
}

// ── CAMBIO DE MODO ────────────────────────────────────
function cambiarModo(modo) {
  cancelarOperacionEnCurso();

  modoActivo = modo;

  // Actualiza botones del selector
  document.querySelectorAll('.modo-btn').forEach(b => b.classList.remove('activo'));
  document.getElementById('modo' + _capitalize(modo)).classList.add('activo'); // dinámico — no puede ir a dom.js

  // Actualiza título y labels
  elTituloApp.textContent     = TITULOS[modo];
  elLabelSuperior.textContent = LABELS[modo].superior;
  elLabelSuperior.parentElement.style.display = LABELS[modo].superior ? '' : 'none';
  elLabelInferior.textContent = LABELS[modo].inferior;

  const esDrag = ES_DRAG[modo];

  // Si ya se envió una oración o había una petición en vuelo, resetea los paneles al cambiar de modo.
  // El input se conserva siempre — el profesor puede reutilizar la oración.
  if (yaSeEnvio || elInputWrap.classList.contains('colapsado')) {
    _resetearPaneles();
    resetearEnvio();
  }

  // Visibilidad de elementos exclusivos por modo
  // hayResultadoPendiente() — app.js expone su estado sin revelar la variable interna
  const hayPendiente = !esDrag && hayResultadoPendiente();
  elBtnRevelar.classList.toggle('visible', hayPendiente);
  elOpcionesWrap.open = false;
  elOpcionesWrap.style.display = 'none';
  elAccionesDrag.classList.toggle('visible', esDrag);

  // Paneles: activos como dropzone en drag; en animación el inferior espera respuesta
  elPanelSup.classList.toggle('panel-drag', esDrag);
  elPanelRes.classList.toggle('panel-drag', esDrag);
  elPanelRes.classList.toggle('panel-resultado', !esDrag);
  if (!esDrag) {
    elPanelSup.classList.remove('activa');
    elPanelRes.classList.remove('activa');
    elPanelRes.classList.remove('listo');
  }

  if (esDrag) iniciarDrag(); // drag-mode.js
}

// ── RESET DE PANELES ──────────────────────────────────
// Limpia ambos paneles al cambiar de modo tras un envío previo.
// El input se expande para que el profesor pueda reenviar si quiere.
function _resetearPaneles() {
  elFichasOrig.innerHTML = '<span class="ph">Aquí aparecerá tu oración...</span>';
  elFichasDest.innerHTML = '<span class="ph">Esperando resultado...</span>';
  resetearEscala();
  expandirInput(elInputWrap, elInput);
  elBtnEnviar.disabled = false;
  elBtnRevelar.classList.remove('visible');
  limpiarPendiente(); // app.js — no tocamos estadoPendiente directamente
}

// ── ACCIONES ──────────────────────────────────────────
// Acciones principales enlazadas desde index.html
// (revelarResultado vive en app.js y limpiarPanelInferior en drag-mode.js).

function puedeEnviar() {
  return !enviando && !animandoVuelo && elInput.value.trim().length > 0;
}

function enviar() {
  if (enviando || animandoVuelo) return;
  if (elInput.value.trim().length === 0) {
    mostrarError(elErrorMsg, 'Escribe o elige una oración primero.');
    elInput.focus();
    return;
  }
  if (!puedeEnviar()) return;
  ACCION_ENVIO[modoActivo]();
}

function reintentarEnvio() {
  if (enviando || animandoVuelo) return;
  const texto = elInput.value.trim() || ultimoTextoEnviado;
  if (!texto) return;
  elInput.value = texto;
  if (!puedeEnviar()) return;
  ocultarError(elErrorMsg);
  enviar();
}

elInput.addEventListener('input', () => {
  if (elErrorMsg.style.display !== 'none') ocultarError(elErrorMsg);
});

function verificar() {
  verificarRespuesta(modoActivo); // le pasa el modo — drag-mode.js no lo lee solo
}

function editar() {
  expandirInput(elInputWrap, elInput);
  if (!enviando && !animandoVuelo) elBtnEnviar.disabled = false;
}

// Coordina el reinicio completo del modo drag.
// drag-mode.js limpia su estado interno — ui-controller hace el resto.
function reiniciar() {
  cancelarOperacionEnCurso();
  reiniciarDrag();       // drag-mode.js — limpia fichas, banco, estado interno
  resetearEnvio();       // ui-controller — resetea su propio flag
  renderizarEjemplos();  // ui-controller — rota los ejemplos del input
}

function usarEjemplo(texto) {
  const limpio = texto.trim();
  if (!limpio) return;

  if (enviando || animandoVuelo) {
    const normalizarEspacios = (s) => s.trim().replace(/\s+/g, ' ');
    if (normalizarEspacios(limpio) === normalizarEspacios(textoEnCurso)) return;
    cancelarOperacionEnCurso();
  }

  elInput.value = limpio;
  enviar();
}

// ── HELPERS PRIVADOS ──────────────────────────────────

function _capitalize(s) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

// ── EJEMPLOS ALEATORIOS ───────────────────────────────
function renderizarEjemplos() {
  const fila = document.querySelector('.ejemplos-row');
  fila.innerHTML = '';
  obtenerEjemplosAleatorios(4).forEach(texto => {
    const btn = document.createElement('button');
    btn.className = 'ej-btn';
    btn.textContent = texto.length > 24 ? texto.slice(0, 24) + '...' : texto;
    btn.title = texto; // muestra el texto completo en hover
    btn.onclick = () => usarEjemplo(texto);
    fila.appendChild(btn);
  });
}

// Carga ejemplos al iniciar la página
renderizarEjemplos();