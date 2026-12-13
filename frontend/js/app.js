// =========================
// app.js — Modo Animación
// Todas las referencias DOM viven en dom.js
// =========================

import {
  elBtnEnviar,
  elInputWrap,
  elFichasOrig,
  elFichasDest,
  elPanelRes,
  elBtnRevelar,
  elOpcionesWrap,
  elOpcionesLista,
} from './dom.js';
import { estado } from './estado.js';
import {
  solicitarCorreccion,
  cancelarVuelos,
  colapsarInput,
  resetColores,
  crearFicha,
  ajustarEscala,
  wait,
  agitarFichas,
  getColor,
  volarFicha,
} from './utils.js';

// ── ESTADO LOCAL ─────────────────────────────────────
let palabrasOrigActuales = [];

// ui-controller.js consulta/limpia estado.estadoPendiente mediante estas funciones.
export function hayResultadoPendiente() {
  return estado.estadoPendiente !== null;
}
export function limpiarPendiente() {
  estado.estadoPendiente = null;
}

function _setRevelarCargando(cargando) {
  elBtnRevelar.classList.toggle("cargando", cargando);
  elBtnRevelar.disabled = cargando;
  elBtnRevelar.setAttribute("aria-busy", cargando ? "true" : "false");
  if (cargando) elBtnRevelar.classList.add("visible");
}

// ── FLUJO PRINCIPAL ───────────────────────────────────

export async function mostrarYProcesar() {
  await solicitarCorreccion({
    preparar: async (texto, miEjecucion) => {
      elOpcionesWrap.open = false;
      elOpcionesWrap.style.display = "none";
      _setRevelarCargando(false);
      elBtnRevelar.classList.remove("visible");
      elPanelRes.classList.remove("listo");
      elFichasDest.innerHTML = '<span class="ph">Esperando resultado...</span>';
      estado.estadoPendiente = null;

      colapsarInput(elInputWrap);

      const palabrasOrig = texto.split(/\s+/);
      palabrasOrigActuales = palabrasOrig;
      await mostrarOriginales(palabrasOrig, miEjecucion);
    },
    setCargando: _setRevelarCargando,
    alExito: (data) => {
      estado.estadoPendiente = data;
      _setRevelarCargando(false);
      elBtnRevelar.classList.add("visible");
      elPanelRes.classList.add("listo");
    },
    alError: () => {
      _setRevelarCargando(false);
      elBtnRevelar.classList.remove("visible");
    },
  });
}

export function setOpcionesDeshabilitadas(deshabilitar) {
  elOpcionesLista
    .querySelectorAll(".opcion-btn")
    .forEach((b) => {
      b.disabled = deshabilitar;
    });
}

export async function revelarResultado() {
  if (!estado.estadoPendiente || estado.animandoVuelo) return;

  const miEjecucion = ++estado.ejecucion;
  cancelarVuelos();

  estado.animandoVuelo = true;
  estado.textoEnCurso = palabrasOrigActuales.join(" ");
  elBtnEnviar.disabled = true;
  setOpcionesDeshabilitadas(true);

  try {
    elBtnRevelar.classList.remove("visible");
    const data = estado.estadoPendiente;
    estado.estadoPendiente = null;

    const palabrasDest = data.texto_corregido.trim().split(/\s+/);
    await animarVuelo(palabrasOrigActuales, palabrasDest, miEjecucion);
    if (miEjecucion !== estado.ejecucion) return;

    const otras = (data.opciones || []).filter(
      (op) =>
        op.trim().toLowerCase() !== data.texto_corregido.trim().toLowerCase(),
    );

    if (otras.length > 0) {
      elOpcionesLista.innerHTML = "";
      otras.forEach((opcion) => {
        const boton = document.createElement("button");
        boton.className = "opcion-btn";
        boton.textContent = opcion;
        boton.onclick = () =>
          reanimar(palabrasOrigActuales, opcion.trim().split(/\s+/));
        elOpcionesLista.appendChild(boton);
      });
      elOpcionesWrap.open = false;
      elOpcionesWrap.style.display = "block";
    }
  } finally {
    if (miEjecucion === estado.ejecucion) {
      estado.animandoVuelo = false;
      estado.textoEnCurso = "";
      elBtnEnviar.disabled = false;
      setOpcionesDeshabilitadas(false);
    }
  }
}

// ── RENDERIZADO ───────────────────────────────────────

async function mostrarOriginales(palabras, miEjecucion) {
  resetColores();
  elFichasOrig.innerHTML = "";

  palabras.forEach((palabra, i) => {
    const ficha = crearFicha(palabra, i, false);
    elFichasOrig.appendChild(ficha);
  });

  ajustarEscala();

  await wait(palabras.length * 70 + 100);
  if (miEjecucion !== estado.ejecucion) return;
  await agitarFichas(elFichasOrig);
}

async function animarVuelo(palabrasOrig, palabrasDest, miEjecucion) {
  elFichasDest.innerHTML = "";

  const fantasmas = palabrasDest.map((palabra, i) => {
    const ghost = document.createElement("div");
    ghost.className = "ficha-ghost";
    ghost.textContent = palabra;
    ghost.style.background = getColor(palabra, i);
    elFichasDest.appendChild(ghost);
    return ghost;
  });

  await wait(60);
  if (miEjecucion !== estado.ejecucion) return;

  const fichasOriginales = Array.from(elFichasOrig.querySelectorAll(".ficha"));
  const usados = new Set();

  for (let i = 0; i < palabrasDest.length; i++) {
    const palabra = palabrasDest[i];
    const color = getColor(palabra, i);
    const ghost = fantasmas[i];

    if (miEjecucion !== estado.ejecucion || !ghost.isConnected) return;

    let fichaOrig = null;
    for (let j = 0; j < fichasOriginales.length; j++) {
      if (
        !usados.has(j) &&
        fichasOriginales[j].dataset.palabra.toLowerCase() ===
          palabra.toLowerCase()
      ) {
        fichaOrig = fichasOriginales[j];
        usados.add(j);
        break;
      }
    }

    const rectDest = ghost.getBoundingClientRect();

    if (fichaOrig && fichaOrig.isConnected) {
      const rectOrig = fichaOrig.getBoundingClientRect();
      fichaOrig.style.opacity = "0.2";
      await volarFicha(palabra, color, rectOrig, rectDest);
      if (miEjecucion !== estado.ejecucion) return;
    }

    if (!ghost.isConnected) return;
    ghost.classList.remove("ficha-ghost");
    ghost.classList.add("ficha", "anim-glow");
    ghost.style.opacity = "1";

    await wait(70);
    if (miEjecucion !== estado.ejecucion) return;
  }
}

async function reanimar(orig, dest) {
  if (estado.animandoVuelo) return;

  const miEjecucion = ++estado.ejecucion;
  cancelarVuelos();

  estado.animandoVuelo = true;
  estado.textoEnCurso = orig.join(" ");
  elBtnEnviar.disabled = true;
  setOpcionesDeshabilitadas(true);

  try {
    elFichasDest.innerHTML = '<span class="ph">Reordenando...</span>';
    elFichasOrig
      .querySelectorAll(".ficha")
      .forEach((f) => (f.style.opacity = "1"));
    await wait(160);
    if (miEjecucion !== estado.ejecucion) return;
    await animarVuelo(orig, dest, miEjecucion);
  } finally {
    if (miEjecucion === estado.ejecucion) {
      estado.animandoVuelo = false;
      estado.textoEnCurso = "";
      elBtnEnviar.disabled = false;
      setOpcionesDeshabilitadas(false);
    }
  }
}
