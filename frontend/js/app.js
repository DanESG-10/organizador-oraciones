// =========================
// app.js — Modo Animación
// Depende de: dom.js, utils.js (deben cargarse antes en el HTML)
// Todas las referencias DOM viven en dom.js
// Sería conveniente separar el modo animación de aquí
// =========================

// ── ESTADO ───────────────────────────────────────────
let estadoPendiente = null;
let palabrasOrigActuales = [];

// ui-controller.js necesita saber si hay un resultado pendiente y poder limpiarlo,
// pero no debe tocar estadoPendiente directamente — estas funciones son la interfaz.
function hayResultadoPendiente() {
  return estadoPendiente !== null;
}
function limpiarPendiente() {
  estadoPendiente = null;
}

function _setRevelarCargando(cargando) {
  elBtnRevelar.classList.toggle("cargando", cargando);
  elBtnRevelar.disabled = cargando;
  elBtnRevelar.setAttribute("aria-busy", cargando ? "true" : "false");
  if (cargando) elBtnRevelar.classList.add("visible");
}

// ── FLUJO PRINCIPAL ───────────────────────────────────

async function mostrarYProcesar() {
  if (!puedeEnviar()) return;
  const texto = elInput.value.trim();

  const miEjecucion = ++ejecucion;
  cancelarVuelos();

  enviando = true;
  textoEnCurso = texto;
  ultimoTextoEnviado = texto;
  elBtnEnviar.disabled = true;

  try {
    ocultarError(elErrorMsg);
    elOpcionesWrap.open = false;
    elOpcionesWrap.style.display = "none";
    _setRevelarCargando(false);
    elBtnRevelar.classList.remove("visible");
    elPanelRes.classList.remove("listo");
    elFichasDest.innerHTML = '<span class="ph">Esperando resultado...</span>';
    estadoPendiente = null;

    colapsarInput(elInputWrap);

    const palabrasOrig = texto.split(/\s+/);
    palabrasOrigActuales = palabrasOrig;

    await mostrarOriginales(palabrasOrig, miEjecucion);
    if (miEjecucion !== ejecucion) return;
    _setRevelarCargando(true);

    const data = await consultarAPI(texto); // utils.js
    if (miEjecucion !== ejecucion) return;

    estadoPendiente = data;
    _setRevelarCargando(false);
    elBtnRevelar.classList.add("visible");
    elPanelRes.classList.add("listo");
    marcarEnvio(); // ui-controller.js
  } catch (error) {
    if (miEjecucion !== ejecucion) return;
    _setRevelarCargando(false);
    elBtnRevelar.classList.remove("visible");
    mostrarError(elErrorMsg, obtenerMensajeError(error), true);
    expandirInput(elInputWrap, elInput);
  } finally {
    if (miEjecucion === ejecucion) {
      if (elBtnRevelar.classList.contains("cargando")) {
        _setRevelarCargando(false);
        elBtnRevelar.classList.remove("visible");
      }
      ocultarEstado(elEstadoMsg);
      enviando = false;
      textoEnCurso = "";
      elBtnEnviar.disabled = false;
    }
  }
}

function _setOpcionesDeshabilitadas(deshabilitar) {
  elOpcionesLista
    .querySelectorAll(".opcion-btn")
    .forEach((b) => {
      b.disabled = deshabilitar;
    });
}

async function revelarResultado() {
  if (!estadoPendiente || animandoVuelo) return;

  const miEjecucion = ++ejecucion;
  cancelarVuelos();

  animandoVuelo = true;
  textoEnCurso = palabrasOrigActuales.join(" ");
  elBtnEnviar.disabled = true;
  _setOpcionesDeshabilitadas(true);

  try {
    elBtnRevelar.classList.remove("visible");
    const data = estadoPendiente;
    estadoPendiente = null;

    const palabrasDest = data.texto_corregido.trim().split(/\s+/);
    await animarVuelo(palabrasOrigActuales, palabrasDest, miEjecucion);
    if (miEjecucion !== ejecucion) return;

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
    if (miEjecucion === ejecucion) {
      animandoVuelo = false;
      textoEnCurso = "";
      elBtnEnviar.disabled = false;
      _setOpcionesDeshabilitadas(false);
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
  if (miEjecucion !== ejecucion) return;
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
  if (miEjecucion !== ejecucion) return;

  const fichasOriginales = Array.from(elFichasOrig.querySelectorAll(".ficha"));
  const usados = new Set();

  for (let i = 0; i < palabrasDest.length; i++) {
    const palabra = palabrasDest[i];
    const color = getColor(palabra, i);
    const ghost = fantasmas[i];

    if (miEjecucion !== ejecucion || !ghost.isConnected) return;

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
      if (miEjecucion !== ejecucion) return;
    }

    if (!ghost.isConnected) return;
    ghost.classList.remove("ficha-ghost");
    ghost.classList.add("ficha", "anim-glow");
    ghost.style.opacity = "1";

    await wait(70);
    if (miEjecucion !== ejecucion) return;
  }
}

async function reanimar(orig, dest) {
  if (animandoVuelo) return;

  const miEjecucion = ++ejecucion;
  cancelarVuelos();

  animandoVuelo = true;
  textoEnCurso = orig.join(" ");
  elBtnEnviar.disabled = true;
  _setOpcionesDeshabilitadas(true);

  try {
    elFichasDest.innerHTML = '<span class="ph">Reordenando...</span>';
    elFichasOrig
      .querySelectorAll(".ficha")
      .forEach((f) => (f.style.opacity = "1"));
    await wait(160);
    if (miEjecucion !== ejecucion) return;
    await animarVuelo(orig, dest, miEjecucion);
  } finally {
    if (miEjecucion === ejecucion) {
      animandoVuelo = false;
      textoEnCurso = "";
      elBtnEnviar.disabled = false;
      _setOpcionesDeshabilitadas(false);
    }
  }
}

// ── EVENTOS ───────────────────────────────────────────
elInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") enviar(); // ui-controller.js — respeta guardas y muestra aviso si está vacío
});
