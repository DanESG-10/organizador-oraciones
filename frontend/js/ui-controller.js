// =========================
// ui-controller.js
// Responsabilidad única: gestionar el estado de modo y coordinar la UI.
// Para agregar un modo: añadir una entrada en TITULOS, LABELS, ES_DRAG y _ejecutarEnvioModo.
// =========================

import { obtenerEjemplosAleatorios } from './corpus.js';
import {
  elInput,
  elBtnEnviar,
  elInputWrap,
  elEstadoMsg,
  elErrorMsg,
  elPanelSup,
  elFichasOrig,
  elFichasDest,
  elPanelRes,
  elBtnRevelar,
  elBtnVerificar,
  elAccionesDrag,
  elOpcionesWrap,
  elTituloApp,
  elLabelSuperior,
  elLabelInferior,
} from './dom.js';
import { estado } from './estado.js';
import {
  cancelarVuelos,
  ocultarEstado,
  ocultarError,
  resetearEscala,
  expandirInput,
  mostrarError,
} from './utils.js';
import {
  mostrarYProcesar,
  hayResultadoPendiente,
  limpiarPendiente,
  setOpcionesDeshabilitadas,
} from './app.js';
import {
  cancelarTimeoutsDrag,
  cargarPalabrasDrag,
  verificarRespuesta,
  reiniciarDrag,
  iniciarDrag,
} from './drag-mode.js';

// ── ESTADO DE MODO (vive en estado.js) ────────────────
export function marcarEnvio()   { estado.yaSeEnvio = true;  }
export function resetearEnvio() { estado.yaSeEnvio = false; }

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
// Construida dentro de una función para evitar referencias cruzadas al evaluar módulos en ciclo.
function _ejecutarEnvioModo(modo) {
  const acciones = {
    animacion : mostrarYProcesar,    // app.js
    retro     : cargarPalabrasDrag,  // drag-mode.js
    eval      : cargarPalabrasDrag,  // drag-mode.js
  };
  acciones[modo]();
}

// Si el modo usa drag & drop — controla visibilidad de paneles y botones.
const ES_DRAG = {
  animacion : false,
  retro     : true,
  eval      : true,
};

// Cancela cualquier petición, vuelo o timer drag en curso y restaura controles.
export function cancelarOperacionEnCurso() {
  estado.ejecucion++;
  estado.enviando = false;
  estado.animandoVuelo = false;
  estado.textoEnCurso = '';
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
  setOpcionesDeshabilitadas(false);
}

// ── CAMBIO DE MODO ────────────────────────────────────
export function cambiarModo(modo) {
  cancelarOperacionEnCurso();

  estado.modoActivo = modo;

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
  if (estado.yaSeEnvio || elInputWrap.classList.contains('colapsado')) {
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
// Enlazadas desde main.js mediante addEventListener.

export function puedeEnviar() {
  return !estado.enviando && !estado.animandoVuelo && elInput.value.trim().length > 0;
}

export function enviar() {
  if (estado.enviando || estado.animandoVuelo) return;
  if (elInput.value.trim().length === 0) {
    mostrarError(elErrorMsg, 'Escribe o elige una oración primero.');
    elInput.focus();
    return;
  }
  if (!puedeEnviar()) return;
  _ejecutarEnvioModo(estado.modoActivo);
}

export function reintentarEnvio() {
  if (estado.enviando || estado.animandoVuelo) return;
  const texto = elInput.value.trim() || estado.ultimoTextoEnviado;
  if (!texto) return;
  elInput.value = texto;
  if (!puedeEnviar()) return;
  ocultarError(elErrorMsg);
  enviar();
}

export function verificar() {
  verificarRespuesta(estado.modoActivo); // le pasa el modo — drag-mode.js no lo lee solo
}

export function editar() {
  expandirInput(elInputWrap, elInput);
  if (!estado.enviando && !estado.animandoVuelo) elBtnEnviar.disabled = false;
}

// Coordina el reinicio completo del modo drag.
// drag-mode.js limpia su estado interno — ui-controller hace el resto.
export function reiniciar() {
  cancelarOperacionEnCurso();
  reiniciarDrag();       // drag-mode.js — limpia fichas, banco, estado interno
  resetearEnvio();       // ui-controller — resetea su propio flag
  renderizarEjemplos();  // ui-controller — rota los ejemplos del input
}

export function usarEjemplo(texto) {
  const limpio = texto.trim();
  if (!limpio) return;

  if (estado.enviando || estado.animandoVuelo) {
    const normalizarEspacios = (s) => s.trim().replace(/\s+/g, ' ');
    if (normalizarEspacios(limpio) === normalizarEspacios(estado.textoEnCurso)) return;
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
export function renderizarEjemplos() {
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