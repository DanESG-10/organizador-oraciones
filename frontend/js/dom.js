// =========================
// dom.js
// Responsabilidad única: resolver IDs principales del HTML a referencias vivas.
// Si un ID compartido cambia en el HTML, se corrige en un solo lugar.
//
// EXCEPCIONES:
// - ui-controller.js resuelve dinámicamente los botones de modo ('modo' + capitalize(modo)).
// - ejemplos-drawer.js encapsula sus propios IDs del drawer lateral (ejToggle, ejDrawer, etc.).
// =========================

// ── SELECTOR DE MODO ──────────────────────────────────
export const elModoAnimacion = document.getElementById('modoAnimacion');
export const elModoRetro     = document.getElementById('modoRetro');
export const elModoEval      = document.getElementById('modoEval');

// ── INPUT ─────────────────────────────────────────────
export const elInput       = document.getElementById('inputTexto');
export const elBtnEnviar   = document.getElementById('btnEnviar');
export const elBtnEditar   = document.getElementById('btnEditar');
export const elInputWrap   = document.getElementById('inputWrap');

// ── MENSAJES ──────────────────────────────────────────
export const elEstadoMsg     = document.getElementById('estadoMsg');
export const elEstadoTexto   = document.getElementById('estadoTexto');
export const elErrorMsg      = document.getElementById('errorMsg');
export const elErrorTexto    = document.getElementById('errorTexto');
export const elBtnReintentar = document.getElementById('btnReintentar');

// ── PANELES ───────────────────────────────────────────
export const elZona        = document.getElementById('zona');
export const elPanelSup    = document.getElementById('panelSuperior');
export const elFichasOrig  = document.getElementById('fichasOrig');
export const elFichasDest  = document.getElementById('fichasDest');
export const elPanelRes    = document.getElementById('panelResultado');

// ── BOTONES DE ACCIÓN ─────────────────────────────────
export const elBtnRevelar       = document.getElementById('btnRevelar');
export const elBtnVerificar     = document.getElementById('btnVerificar');
export const elBtnLimpiar       = document.getElementById('btnLimpiar');
export const elBtnReiniciarDrag = document.getElementById('btnReiniciarDrag');
export const elAccionesDrag     = document.getElementById('accionesDrag');

// ── OPCIONES (modo animación) ─────────────────────────
export const elOpcionesWrap  = document.getElementById('opcionesWrap');
export const elOpcionesLista = document.getElementById('opcionesLista');

// ── TEXTOS DE UI ──────────────────────────────────────
export const elTituloApp     = document.getElementById('tituloApp');
export const elLabelSuperior = document.getElementById('labelSuperior');
export const elLabelInferior = document.getElementById('labelInferior');