// =========================
// utils.js
// colores, animaciones, fichas y feddback
// pueden separarse pero por ahora se mantienen en utils.
// =========================

// ── CONTROL DE EJECUCIÓN Y VUELOS ACTIVOS ──────────────────────────────────
// Token incremental compartido: invalida peticiones y animaciones al cambiar de modo o reenviar.
let ejecucion = 0;
let enviando = false;
let animandoVuelo = false;
let textoEnCurso = '';
const vuelosActivos = new Set();

function cancelarVuelos() {
  const activos = [...vuelosActivos];
  vuelosActivos.clear();
  activos.forEach(({ anim, finalizar }) => {
    anim.cancel();
    finalizar();
  });
}

// ── COLORES ──────────────────────────────────────────────────────────────────
//
// Sin rojo — genera fatiga visual en sesiones largas.
// Saturación moderada — señala relevancia sin sobrecargar.
const COLORES = [
  '#2563a8', // azul medio
  '#2d7d4f', // verde bosque
  '#6d3fa8', // violeta suave
  '#b06820', // ámbar oscuro
  '#1a7a7a', // teal
  '#7a6020', // dorado oscuro
  '#5c4ab0', // índigo
  '#6B7C93',
  '#C97A5A',
];

// Asocia cada palabra a un color durante la sesión.
// Si la palabra ya tiene color asignado, reutiliza el mismo.
// ¿Por qué un mapa y no solo idx % COLORES.length?
// Porque la misma palabra puede aparecer en posiciones distintas al corregir.
// El mapa garantiza que "casa" siempre sea el mismo color en ambos paneles.
let mapaColor = {};

function resetColores() {
  // Limpia el mapa al inicio de cada oración nueva.
  // Sin esto, los colores de una sesión anterior "contaminarían" la siguiente.
  mapaColor = {};
}

function getColor(palabra, idx) {
  const clave = palabra.toLowerCase();
  if (!mapaColor[clave]) {
    mapaColor[clave] = COLORES[idx % COLORES.length];
  }
  return mapaColor[clave];
}


// ── FICHAS ───────────────────────────────────────────────────────────────────
//
// Crea un elemento visual a partir de una palabra.
// Es compartida por app.js (fichas estáticas) y drag-mode.js (fichas arrastrables).
// ¿Por qué está aquí y no en cada módulo?
// Porque duplicar esta lógica en dos sitios significa que un cambio visual
// (padding, clase CSS, color) hay que hacerlo dos veces — fuente garantizada de bugs.
function crearFicha(texto, idx, draggable = false) {
  const ficha = document.createElement('div');
  ficha.className = 'ficha anim-aparecer';
  ficha.textContent = texto;
  ficha.dataset.palabra = texto;
  ficha.style.background = getColor(texto, idx);
  ficha.style.animationDelay = `${idx * 70}ms`;

  if (draggable) {
    ficha.draggable = true;
    ficha.style.cursor = 'grab';
  }

  return ficha;
}

// Escala mínima antes de activar wrap en varias filas (ajustable entre 0.55 y 0.8).
const ESCALA_MIN = 0.7;

function resetearEscala() {
  elZona.style.setProperty('--escala', '1');
  elZona.classList.remove('zona-wrap');
}

function ajustarEscala() {
  // Restaurar a escala 1 y una sola fila, y forzar reflow antes de medir el ancho natural real
  elZona.style.setProperty('--escala', '1');
  elZona.classList.remove('zona-wrap');
  void elZona.offsetWidth;

  const estilosPanel = getComputedStyle(elPanelSup);
  const padH = parseFloat(estilosPanel.paddingLeft) + parseFloat(estilosPanel.paddingRight);
  const disponible = elPanelSup.clientWidth - padH;
  if (disponible <= 0) return;

  const estilosFichas = getComputedStyle(elFichasOrig);
  const gap = parseFloat(estilosFichas.columnGap || estilosFichas.gap) || 12;

  const medirFila = (fichas) => {
    if (fichas.length === 0) return 0;
    let total = 0;
    for (const f of fichas) {
      // offsetWidth ignora transform: scale(.86) de anim-aparecer
      total += f.offsetWidth;
    }
    return total + (fichas.length - 1) * gap;
  };

  const orig = [...elFichasOrig.querySelectorAll('.ficha')];
  const dest = [...elFichasDest.querySelectorAll('.ficha')];
  const esDrag = elPanelRes.classList.contains('panel-drag');

  // En drag las palabras se reparten entre ambos paneles; en animación ambos tienen la oración completa.
  const necesario = esDrag
    ? medirFila([...orig, ...dest])
    : Math.max(medirFila(orig), medirFila(dest));

  if (necesario <= 0) return;

  // Margen de 4px solo al reducir para absorber redondeos de tipografía en calc()
  let escala = necesario <= disponible ? 1 : (disponible - 4) / necesario;
  if (escala < ESCALA_MIN) {
    escala = ESCALA_MIN;
    elZona.classList.add('zona-wrap');
  }

  elZona.style.setProperty('--escala', escala === 1 ? '1' : escala.toFixed(4));
}

let resizeEscalaTimer = null;
window.addEventListener('resize', () => {
  clearTimeout(resizeEscalaTimer);
  resizeEscalaTimer = setTimeout(ajustarEscala, 150);
});


// ── ANIMACIONES ──────────────────────────────────────────────────────────────

// wait(ms) — pausa asíncrona legible.
// Alternativa a setTimeout anidados: permite escribir "await wait(300)"
// dentro de funciones async en vez de callbacks dentro de callbacks.
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

// Agita todas las fichas de un contenedor para llamar la atención.
async function agitarFichas(contenedor) {
  contenedor.querySelectorAll('.ficha').forEach(ficha => {
    ficha.classList.remove('anim-shake');
    void ficha.offsetWidth; // fuerza reflow para reiniciar la animación CSS
    ficha.classList.add('anim-shake');
  });
  await wait(450);
}

// Hace brillar una ficha en verde para confirmar posición correcta.
function brillarFicha(ficha) {
  ficha.classList.remove('anim-glow');
  void ficha.offsetWidth; // mismo truco: reflow para reiniciar la animación
  ficha.classList.add('anim-glow');
}

// Anima una ficha volando entre dos posiciones absolutas en pantalla.
// Usada en modo animación para el vuelo de corrección.
// Recibe rectángulos del DOM (getBoundingClientRect) para saber de dónde a dónde volar.
function volarFicha(palabra, color, rectO, rectD) {
  return new Promise(resolve => {
    const fichaVoladora = document.createElement('div');
    fichaVoladora.className = 'ficha-voladora';
    const escalaActual = elZona.style.getPropertyValue('--escala');
    if (escalaActual) {
      fichaVoladora.style.setProperty('--escala', escalaActual);
    }
    fichaVoladora.textContent = palabra;
    fichaVoladora.style.background = color;
    fichaVoladora.style.left  = rectO.left + 'px';
    fichaVoladora.style.top   = rectO.top  + 'px';
    fichaVoladora.style.width = rectO.width + 'px';
    document.body.appendChild(fichaVoladora);

    const dx = rectD.left - rectO.left;
    const dy = rectD.top  - rectO.top;

    const anim = fichaVoladora.animate([
      { transform: 'translate(0,0) scale(1)',                                           opacity: 1 },
      { transform: `translate(${dx*0.5}px,${dy*0.4 - 45}px) scale(1.10)`, opacity: 1, offset: 0.45 },
      { transform: `translate(${dx}px,${dy}px) scale(1)`,                              opacity: 1 },
    ], {
      duration: 560,
      easing: 'cubic-bezier(0.25, 0.46, 0.45, 0.94)',
      fill: 'forwards'
    });

    let terminado = false;
    let vuelo;
    const finalizar = () => {
      if (terminado) return;
      terminado = true;
      vuelosActivos.delete(vuelo);
      fichaVoladora.remove();
      resolve();
    };

    vuelo = { anim, el: fichaVoladora, finalizar };
    vuelosActivos.add(vuelo);
    anim.onfinish = finalizar;
    anim.oncancel = finalizar;
  });
}

// ── UI FEEDBACK ──────────────────────────────────────────────────────────────
//
// Estas funciones reciben los elementos como parámetros en vez de acceder
// a variables globales directamente.
// ¿Por qué? Porque así son más fáciles de reutilizar y de testear:
// puedes llamarlas con cualquier elemento, no solo los específicos del HTML.

function mostrarEstado(elEstadoMsg, elEstadoTexto, msg) {
  elEstadoTexto.textContent = msg;
  elEstadoMsg.style.display = 'flex';
}

function ocultarEstado(elEstadoMsg) {
  elEstadoMsg.style.display = 'none';
}

function mostrarError(elErrorMsg, msg) {
  elErrorMsg.textContent = msg;
  elErrorMsg.style.display = 'block';
}

function ocultarError(elErrorMsg) {
  elErrorMsg.style.display = 'none';
}

function obtenerMensajeError(error) {
  if (!error || error instanceof TypeError || !error.message) {
    return 'No se pudo conectar con el servidor.';
  }
  return error.message;
}

function colapsarInput(elInputWrap) {
  elInputWrap.classList.add('colapsado');
}

function expandirInput(elInputWrap, elInput) {
  elInputWrap.classList.remove('colapsado');
  elInput.focus();
}

// ── CELEBRACIÓN Y ERROR VISUAL ───────────────────────────────────────────────

const CONFETI_CANTIDAD = 40;

const SVG_ACIERTO =
  '<svg viewBox="0 0 24 24" width="46" height="46" fill="currentColor" aria-hidden="true">' +
  '<path d="M1 21h4V9H1v12zm22-11c0-1.1-.9-2-2-2h-6.31l.95-4.57.03-.32c0-.41-.17-.79-.44-1.06L14.17 1 7.59 7.59C7.22 7.95 7 8.45 7 9v10c0 1.1.9 2 2 2h9c.83 0 1.54-.5 1.84-1.22l3.02-7.05c.09-.23.14-.47.14-.73v-2z"/>' +
  '</svg>';

const SVG_ERROR =
  '<svg viewBox="0 0 24 24" width="44" height="44" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" aria-hidden="true">' +
  '<line x1="6" y1="6" x2="18" y2="18"/>' +
  '<line x1="18" y1="6" x2="6" y2="18"/>' +
  '</svg>';

const animacionPanelActiva = new WeakMap();
let feedbackIconoActivo = null;
let confetiActivo = [];

function _prefiereMovimientoReducido() {
  return (
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );
}

function _limpiarAnimacionPanel(panelEl) {
  const previa = animacionPanelActiva.get(panelEl);
  if (!previa) return;
  animacionPanelActiva.delete(panelEl);
  clearTimeout(previa.timer);
  if (previa.onEnd) {
    panelEl.removeEventListener('animationend', previa.onEnd);
  }
  panelEl.classList.remove(previa.clase);
}

function _animarPanel(panelEl, clase, duracionMs) {
  _limpiarAnimacionPanel(panelEl);
  panelEl.classList.remove('panel-correcto', 'panel-error');
  void panelEl.offsetWidth;
  panelEl.classList.add(clase);

  if (_prefiereMovimientoReducido()) {
    const timer = setTimeout(() => _limpiarAnimacionPanel(panelEl), 600);
    animacionPanelActiva.set(panelEl, { clase, onEnd: null, timer });
    return;
  }

  const onEnd = (e) => {
    if (e.target !== panelEl) return;
    _limpiarAnimacionPanel(panelEl);
  };
  panelEl.addEventListener('animationend', onEnd);
  const timer = setTimeout(() => _limpiarAnimacionPanel(panelEl), duracionMs + 150);
  animacionPanelActiva.set(panelEl, { clase, onEnd, timer });
}

function _limpiarFeedbackIcono() {
  if (!feedbackIconoActivo) return;
  const { el, timer, onEnd } = feedbackIconoActivo;
  feedbackIconoActivo = null;
  clearTimeout(timer);
  if (onEnd) {
    el.removeEventListener('animationend', onEnd);
  }
  el.remove();
}

function _mostrarFeedbackIcono(panelEl, tipo) {
  _limpiarFeedbackIcono();

  const rect = panelEl.getBoundingClientRect();
  const el = document.createElement('div');
  el.className = `feedback-icono ${tipo}`;
  el.setAttribute('aria-hidden', 'true');
  el.innerHTML = tipo === 'acierto' ? SVG_ACIERTO : SVG_ERROR;
  el.style.left = (rect.left + rect.width / 2) + 'px';
  el.style.top = (rect.top + rect.height / 2) + 'px';
  document.body.appendChild(el);

  const reducido = _prefiereMovimientoReducido();
  const duracionMs = reducido ? 600 : (tipo === 'acierto' ? 1200 : 1000);
  const onEnd = reducido
    ? null
    : (e) => {
        if (e.target === el) _limpiarFeedbackIcono();
      };

  if (onEnd) {
    el.addEventListener('animationend', onEnd);
  }

  const timer = setTimeout(() => {
    if (feedbackIconoActivo && feedbackIconoActivo.el === el) {
      _limpiarFeedbackIcono();
    }
  }, reducido ? 650 : duracionMs + 150);

  feedbackIconoActivo = { el, timer, onEnd };
}

function _limpiarConfeti() {
  const activos = [...confetiActivo];
  confetiActivo = [];
  activos.forEach(({ el, onEnd, timer }) => {
    clearTimeout(timer);
    if (onEnd) {
      el.removeEventListener('animationend', onEnd);
    }
    el.remove();
  });
}

function _lanzarConfeti() {
  const colores = ['#3b82f6', '#60a5fa', '#93c5fd', '#facc15', '#34d399', '#f472b6'];
  for (let i = 0; i < CONFETI_CANTIDAD; i++) {
    const el = document.createElement('div');
    el.className = 'confeti-pieza';
    el.setAttribute('aria-hidden', 'true');

    const duracionMs = Math.round((1.4 + Math.random() * 1.2) * 1000);
    const retrasoMs = Math.round(Math.random() * 400);

    el.style.left = Math.random() * 100 + 'vw';
    el.style.backgroundColor = colores[Math.floor(Math.random() * colores.length)];
    el.style.width = (7 + Math.random() * 6) + 'px';
    el.style.height = (7 + Math.random() * 6) + 'px';
    el.style.borderRadius = Math.random() > 0.5 ? '50%' : '2px';
    el.style.animationDuration = duracionMs + 'ms';
    el.style.animationDelay = retrasoMs + 'ms';
    document.body.appendChild(el);

    const entrada = { el, onEnd: null, timer: null };
    const limpiarPieza = () => {
      clearTimeout(entrada.timer);
      if (entrada.onEnd) {
        el.removeEventListener('animationend', entrada.onEnd);
        entrada.onEnd = null;
      }
      el.remove();
      confetiActivo = confetiActivo.filter((item) => item !== entrada);
    };

    entrada.onEnd = (e) => {
      if (e.target === el) limpiarPieza();
    };
    el.addEventListener('animationend', entrada.onEnd);
    entrada.timer = setTimeout(limpiarPieza, duracionMs + retrasoMs + 200);
    confetiActivo.push(entrada);
  }
}

function celebrar(panelEl) {
  _limpiarAnimacionPanel(panelEl);
  _mostrarFeedbackIcono(panelEl, 'acierto');
  _animarPanel(panelEl, 'panel-correcto', 1200);
  _limpiarConfeti();
  if (!_prefiereMovimientoReducido()) {
    _lanzarConfeti();
  }
}

function errorAnim(panelEl) {
  _limpiarAnimacionPanel(panelEl);
  _mostrarFeedbackIcono(panelEl, 'error');
  _animarPanel(panelEl, 'panel-error', 450);
}
