// =========================
// ejemplos-drawer.js
// Cajón lateral de ejemplos precargados desde corpus.js.
// =========================

import { CORPUS } from './corpus.js';
import { elInput } from './dom.js';
import { estado } from './estado.js';
import { usarEjemplo } from './ui-controller.js';

export function iniciarDrawerEjemplos() {
  const toggle  = document.getElementById("ejToggle");
  const overlay = document.getElementById("ejOverlay");
  const drawer  = document.getElementById("ejDrawer");
  const lista   = document.getElementById("ejList");
  const cerrarB = document.getElementById("ejClose");

  // Paleta serena sin tonos rojos/terracota y con morado tenue para baja fatiga visual
  const paleta = [
    "#2563a8", // azul medio
    "#2d7d4f", // verde bosque
    "#1a7a7a", // teal
    "#7d6b99", // lavanda / morado tenue
    "#7a6830", // dorado oliva suave
    "#5a7086", // azul pizarra suave
    "#4a7c59", // verde salvia
  ];
  const normalizar = (s) => (s || "").trim().replace(/\s+/g, " ");

  function calcularNivel(numPalabras) {
    if (numPalabras <= 5) return 1;
    if (numPalabras === 6) return 2;
    return 3;
  }

  function marcarActiva() {
    const actual = normalizar(elInput.value || estado.textoEnCurso);
    lista.querySelectorAll(".ej-card").forEach((card) => {
      card.classList.toggle("activa", actual.length > 0 && card.dataset.frase === actual);
    });
  }

  function abrir() {
    marcarActiva();
    drawer.classList.add("abierto");
    overlay.classList.add("abierto");
    drawer.setAttribute("aria-hidden", "false");
    toggle.setAttribute("aria-expanded", "true");
  }

  function cerrar() {
    drawer.classList.remove("abierto");
    overlay.classList.remove("abierto");
    drawer.setAttribute("aria-hidden", "true");
    toggle.setAttribute("aria-expanded", "false");
  }

  function seleccionarEjemplo(frase) {
    cerrar();
    usarEjemplo(frase);
  }

  // Construir tarjetas con mini-fichas suaves e indicador gráfico de longitud
  CORPUS.forEach((frase) => {
    const palabras = normalizar(frase).split(" ");
    const nivel = calcularNivel(palabras.length);

    const card = document.createElement("button");
    card.type = "button";
    card.className = "ej-card";
    card.dataset.frase = normalizar(frase);

    const fichasWrap = document.createElement("div");
    fichasWrap.className = "ej-fichas";

    const mapaLocal = {};
    palabras.forEach((palabra, idx) => {
      const clave = palabra.toLowerCase();
      if (!mapaLocal[clave]) {
        mapaLocal[clave] = paleta[idx % paleta.length];
      }
      const f = document.createElement("span");
      f.className = "ej-ficha";
      f.textContent = palabra;
      f.style.setProperty("--chip-color", mapaLocal[clave]);
      fichasWrap.appendChild(f);
    });

    const nivelWrap = document.createElement("span");
    nivelWrap.className = "ej-nivel";
    nivelWrap.setAttribute("aria-hidden", "true");
    for (let i = 1; i <= 3; i++) {
      const punto = document.createElement("span");
      punto.className = i <= nivel ? "ej-punto lleno" : "ej-punto";
      nivelWrap.appendChild(punto);
    }

    card.appendChild(fichasWrap);
    card.appendChild(nivelWrap);
    card.addEventListener("click", () => seleccionarEjemplo(frase));
    lista.appendChild(card);
  });

  toggle.addEventListener("click", abrir);
  cerrarB.addEventListener("click", cerrar);
  overlay.addEventListener("click", cerrar);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") cerrar(); });
}
