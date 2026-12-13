// =========================
// utils.js
// Control de ejecución, paleta de fichas, escalado, animaciones y feedback visual.
// =========================

// ── CONTROL DE EJECUCIÓN Y VUELOS ACTIVOS ──────────────────────────────────
// Token incremental compartido: invalida peticiones y animaciones al cambiar de modo o reenviar.
let ejecucion = 0;
let enviando = false;
let animandoVuelo = false;
let textoEnCurso = '';
let ultimoTextoEnviado = '';
const vuelosActivos = new Set();

function cancelarVuelos() {
  const activos = [...vuelosActivos];
  vuelosActivos.clear();
  activos.forEach(({ anim, finalizar }) => {
    anim.cancel();
    finalizar();
  });
}

// Flujo común de envío de oración para los 3 modos (Animación, Retroalimentación, Evaluación).
// Encapsula validaciones, token de ejecución, cancelaciones, consulta a la API, error con Reintentar y limpieza.
async function solicitarCorreccion({ preparar, setCargando, alExito, alError }) {
  if (!puedeEnviar()) return;
  const texto = elInput.value.trim();
  if (!texto) return;

  const miEjecucion = ++ejecucion;
  cancelarVuelos();
  if (typeof cancelarTimeoutsDrag === 'function') cancelarTimeoutsDrag();

  enviando = true;
  textoEnCurso = texto;
  ultimoTextoEnviado = texto;
  elBtnEnviar.disabled = true;

  try {
    ocultarError(elErrorMsg);
    await preparar(texto, miEjecucion);
    if (miEjecucion !== ejecucion) return;

    if (setCargando) setCargando(true);
    const data = await consultarAPI(texto); // api.js
    if (miEjecucion !== ejecucion) return;

    alExito(data);
    marcarEnvio(); // ui-controller.js
  } catch (error) {
    if (miEjecucion !== ejecucion) return;
    if (alError) alError(error);
    mostrarError(elErrorMsg, obtenerMensajeError(error), true);
    expandirInput(elInputWrap, elInput);
  } finally {
    if (miEjecucion === ejecucion) {
      if (setCargando) setCargando(false);
      ocultarEstado(elEstadoMsg);
      enviando = false;
      textoEnCurso = '';
      elBtnEnviar.disabled = false;
    }
  }
}

// ── COLORES ──────────────────────────────────────────────────────────────────
//
// Paleta única de las fichas del tablero (sin rojo — evita fatiga visual).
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
  if (typeof elEstadoTexto !== 'undefined' && elEstadoTexto) {
    elEstadoTexto.textContent = '';
  }
}

function mostrarError(elErrorMsg, msg, conReintentar = false) {
  elErrorTexto.textContent = msg;
  elBtnReintentar.hidden = !conReintentar;
  elErrorMsg.style.display = 'flex';
}

function ocultarError(elErrorMsg) {
  elErrorMsg.style.display = 'none';
  elErrorTexto.textContent = '';
  elBtnReintentar.hidden = true;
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

const CONFETI_CANTIDAD = 32;

const SVG_PULGAR_CENTRO =
  '<g transform="translate(50 50)">' +
  '<g class="pulgar-pop">' +
  '<g transform="scale(1.9) translate(-12 -12)" fill="rgba(45, 106, 48, 0.10)" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">' +
  '<path d="M7 10v12"/>' +
  '<path d="M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z"/>' +
  '</g>' +
  '</g>' +
  '</g>';

function _crearSvgAnillo(proporcion, colorTrazo, colorFondo, contenidoCentro = '') {
  const circ = 2 * Math.PI * 41;
  const circTxt = circ.toFixed(2);
  const offsetTxt = (circ * (1 - proporcion)).toFixed(2);
  return (
    '<svg viewBox="0 0 100 100" aria-hidden="true">' +
    `<circle class="anillo-fondo" cx="50" cy="50" r="41" fill="none" stroke="${colorFondo}" stroke-width="6.5"/>` +
    `<circle class="anillo-progreso" cx="50" cy="50" r="41" fill="none" stroke="${colorTrazo}" stroke-width="6.5" stroke-linecap="round" stroke-dasharray="${circTxt}" stroke-dashoffset="${offsetTxt}" transform="rotate(-90 50 50)" style="--anillo-circ:${circTxt};--anillo-offset:${offsetTxt};"/>` +
    contenidoCentro +
    '</svg>'
  );
}

function _crearSvgAcierto() {
  return _crearSvgAnillo(1, 'var(--accent)', 'rgba(45, 106, 48, 0.16)', SVG_PULGAR_CENTRO);
}

function _crearSvgParcial(proporcion) {
  const p = Math.max(0.08, Math.min(0.95, Number(proporcion) || 0.5));
  return _crearSvgAnillo(p, '#d49a3a', 'rgba(212, 154, 58, 0.20)');
}

const SVG_REINTENTAR =
  '<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
  '<g class="flecha-der"><line x1="13" y1="20" x2="50" y2="20"/><polyline points="41 12 51 20 41 28"/></g>' +
  '<g class="flecha-izq"><line x1="51" y1="44" x2="14" y2="44"/><polyline points="23 36 13 44 23 52"/></g>' +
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
  panelEl.classList.remove('panel-correcto', 'panel-parcial', 'panel-error');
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

function _mostrarFeedbackIcono(tipo, proporcion) {
  _limpiarFeedbackIcono();

  const el = document.createElement('div');
  el.className = `feedback-icono ${tipo}`;
  el.setAttribute('aria-hidden', 'true');
  if (tipo === 'acierto') {
    el.innerHTML = _crearSvgAcierto();
  } else if (tipo === 'parcial') {
    el.innerHTML = _crearSvgParcial(proporcion);
  } else {
    el.innerHTML = SVG_REINTENTAR;
  }
  document.body.appendChild(el);

  const reducido = _prefiereMovimientoReducido();
  const duraciones = { acierto: 1850, parcial: 1350, reintentar: 1200 };
  const duracionMs = reducido ? 600 : (duraciones[tipo] || 1200);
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
  const colores = ['#2d6a30', '#34d399', '#60a5fa', '#2563a8', '#facc15', '#1a7a7a'];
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
  _mostrarFeedbackIcono('acierto');
  _animarPanel(panelEl, 'panel-correcto', 1200);
  _limpiarConfeti();
  if (!_prefiereMovimientoReducido()) {
    _lanzarConfeti();
  }
}

function parcialAnim(panelEl, proporcion) {
  _limpiarAnimacionPanel(panelEl);
  _mostrarFeedbackIcono('parcial', proporcion);
  _animarPanel(panelEl, 'panel-parcial', 900);
}

function errorAnim(panelEl) {
  _limpiarAnimacionPanel(panelEl);
  _mostrarFeedbackIcono('reintentar');
  _animarPanel(panelEl, 'panel-error', 420);
}
