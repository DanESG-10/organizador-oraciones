# Changelog

Registro de cambios de **Corrector de Oraciones**.

## [1.1.0]

### Añadido
- Retroalimentación visual accesible de tres estados centrada en pantalla: anillo verde completo con pulgar arriba y confeti al acertar, anillo ámbar proporcional ante avance parcial y flechas azules de intercambio al volver a intentar, con soporte para movimiento reducido (`prefers-reduced-motion`).
- Ajuste automático de tamaño para oraciones largas en los tres modos, sin desbordes ni desplazamiento vertical.
- Aviso al enviar un texto vacío y botón «Reintentar» ante errores de conexión o tiempo de espera.
- Etiquetas de accesibilidad (`aria-live`, `aria-label`) y foco visible por teclado.
- Prueba de regresión por snapshot en el backend para verificar la estabilidad del motor lingüístico.

### Cambiado
- Panel lateral de ejemplos rediseñado con mini-fichas suaves, indicador de longitud, marcado de la oración activa y cambio inmediato de ejemplo sin esperar a que termine la consulta anterior.
- «Otras posibilidades» en modo Animación ahora aparece como desplegable cerrado por defecto.
- Indicador de carga integrado directamente en el botón central de acción en los tres modos.
- Interfaz de fichas sin selección accidental de texto y zona para soltar ampliada a todo el panel con inserción por cercanía.
- Proyecto reorganizado en `backend/` (con orquestador, precarga de GPT-2 al iniciar y control de concurrencia) y `frontend/` (módulos ES sin manejadores inline).

### Corregido
- Cambiar de modo o reiniciar durante una consulta o animación ya no deja fichas volando a la esquina ni muestra resultados del modo anterior.
- Bloqueo contra envíos duplicados con `Enter` o clics repetidos en botones y alternativas.
- Cancelación de animaciones y temporizadores pendientes al limpiar, reiniciar o reenviar en los modos de arrastrar y soltar.
- Activación automática de «Verificar» si todas las fichas ya bajaron mientras terminaba la respuesta del servidor.
- Corrección de la previsualización al arrastrar una ficha y del recálculo de escala al reenviar oraciones en modos de arrastre.
