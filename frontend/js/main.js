// =========================
// main.js
// Punto de entrada único (ES module).
// Enlaza los manejadores de eventos del HTML e inicializa los módulos de la app.
// =========================

import {
  elModoAnimacion,
  elModoRetro,
  elModoEval,
  elInput,
  elBtnEnviar,
  elBtnEditar,
  elErrorMsg,
  elBtnReintentar,
  elBtnRevelar,
  elBtnVerificar,
  elBtnLimpiar,
  elBtnReiniciarDrag,
} from './dom.js';
import { iniciarAjusteEscala, ocultarError } from './utils.js';
import { revelarResultado } from './app.js';
import { iniciarPanelesDrag, limpiarPanelInferior } from './drag-mode.js';
import {
  cambiarModo,
  enviar,
  reintentarEnvio,
  editar,
  verificar,
  reiniciar,
  renderizarEjemplos,
} from './ui-controller.js';
import { iniciarDrawerEjemplos } from './ejemplos-drawer.js';

// ── EVENTOS DE SELECTOR DE MODO ───────────────────────
elModoAnimacion.addEventListener('click', () => cambiarModo('animacion'));
elModoRetro.addEventListener('click', () => cambiarModo('retro'));
elModoEval.addEventListener('click', () => cambiarModo('eval'));

// ── EVENTOS DE INPUT Y ACCIONES ───────────────────────
elBtnReintentar.addEventListener('click', reintentarEnvio);
elBtnEnviar.addEventListener('click', enviar);
elBtnEditar.addEventListener('click', editar);
elBtnRevelar.addEventListener('click', revelarResultado);
elBtnVerificar.addEventListener('click', verificar);
elBtnLimpiar.addEventListener('click', limpiarPanelInferior);
elBtnReiniciarDrag.addEventListener('click', reiniciar);

elInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') enviar();
});

elInput.addEventListener('input', () => {
  if (elErrorMsg.style.display !== 'none') ocultarError(elErrorMsg);
});

// ── ARRANQUE DE MÓDULOS ───────────────────────────────
iniciarAjusteEscala();
iniciarPanelesDrag();
renderizarEjemplos();
iniciarDrawerEjemplos();
