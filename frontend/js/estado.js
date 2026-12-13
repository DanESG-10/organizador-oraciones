// =========================
// estado.js
// Estado mutable compartido entre los módulos del frontend.
// =========================

export const estado = {
  ejecucion: 0,
  enviando: false,
  animandoVuelo: false,
  textoEnCurso: '',
  ultimoTextoEnviado: '',
  oracionCorrecta: [],
  modoActivo: 'animacion',
  yaSeEnvio: false,
  estadoPendiente: null,
};
