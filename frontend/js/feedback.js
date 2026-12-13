// =========================
// feedback.js
// Feedback visual accesible (acierto total, avance parcial, reintentar),
// animaciones de panel y confeti.
// =========================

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

export function celebrar(panelEl) {
  _limpiarAnimacionPanel(panelEl);
  _mostrarFeedbackIcono('acierto');
  _animarPanel(panelEl, 'panel-correcto', 1200);
  _limpiarConfeti();
  if (!_prefiereMovimientoReducido()) {
    _lanzarConfeti();
  }
}

export function parcialAnim(panelEl, proporcion) {
  _limpiarAnimacionPanel(panelEl);
  _mostrarFeedbackIcono('parcial', proporcion);
  _animarPanel(panelEl, 'panel-parcial', 900);
}

export function errorAnim(panelEl) {
  _limpiarAnimacionPanel(panelEl);
  _mostrarFeedbackIcono('reintentar');
  _animarPanel(panelEl, 'panel-error', 420);
}
