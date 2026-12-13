// =========================
// dom.js
// Responsabilidad única: resolver IDs principales del HTML a referencias vivas.
// Si un ID compartido cambia en el HTML, se corrige en un solo lugar.
//
// EXCEPCIONES:
// - ui-controller.js resuelve dinámicamente los botones de modo ('modo' + capitalize(modo)).
// - ejemplos-drawer.js encapsula sus propios IDs del drawer lateral (ejToggle, ejDrawer, etc.).
// =========================

// ── INPUT ─────────────────────────────────────────────
const elInput       = document.getElementById('inputTexto');
const elBtnEnviar   = document.getElementById('btnEnviar');
const elInputWrap   = document.getElementById('inputWrap');

// ── MENSAJES ──────────────────────────────────────────
const elEstadoMsg   = document.getElementById('estadoMsg');
const elEstadoTexto = document.getElementById('estadoTexto');
const elErrorMsg      = document.getElementById('errorMsg');
const elErrorTexto    = document.getElementById('errorTexto');
const elBtnReintentar = document.getElementById('btnReintentar');

// ── PANELES ───────────────────────────────────────────
const elZona        = document.getElementById('zona');
const elPanelSup    = document.getElementById('panelSuperior');
const elFichasOrig  = document.getElementById('fichasOrig');
const elFichasDest  = document.getElementById('fichasDest');
const elPanelRes    = document.getElementById('panelResultado');

// ── BOTONES DE ACCIÓN ─────────────────────────────────
const elBtnRevelar  = document.getElementById('btnRevelar');
const elBtnVerificar= document.getElementById('btnVerificar');
const elAccionesDrag= document.getElementById('accionesDrag');

// ── OPCIONES (modo animación) ─────────────────────────
const elOpcionesWrap = document.getElementById('opcionesWrap');
const elOpcionesLista= document.getElementById('opcionesLista');

// ── TEXTOS DE UI ──────────────────────────────────────
const elTituloApp     = document.getElementById('tituloApp');
const elLabelSuperior = document.getElementById('labelSuperior');
const elLabelInferior = document.getElementById('labelInferior');