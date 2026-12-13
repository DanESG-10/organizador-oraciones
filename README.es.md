🇬🇧 [Read in English](README.md)

# Corrector de Oraciones

## Propósito y contexto

**Corrector de Oraciones** es una herramienta de apoyo diseñada para que el docente trabaje el orden sintáctico del español junto con sus estudiantes y supervise el proceso; no está pensada como una aplicación de uso autónomo.

Está diseñada para apoyar a **estudiantes sordos**, personas que aprenden **español como segunda lengua (L2)** y personas con dificultades para aprender sintaxis. Toda la interacción y la retroalimentación son visuales, sin depender del sonido ni del audio.

El proyecto surge de la monografía *Propuesta de un aplicativo web para la reorganización sintáctica de oraciones simples*, presentada para optar al título en la Licenciatura en Humanidades y Lengua Castellana.

### Herramientas utilizadas

- **Análisis lingüístico**: Python (`3.14`), **spaCy** (`3.8.16`) y el modelo en español `es_core_news_lg`.
- **Modelo de lenguaje**: **Transformers** (`5.17.0`) y **PyTorch** (`2.14.0`) con el modelo `DeepESP/gpt2-spanish`.
- **Servidor y API**: **FastAPI** (`0.141.1`), **Uvicorn** (`0.53.0`) y **Pydantic** (`2.13.5`).
- **Frontend**: **HTML, CSS y JavaScript vanilla** con módulos ES nativos, sin frameworks ni herramientas de compilación.

## Modos de uso

### Animación

Muestra la oración desordenada y anima el vuelo de cada ficha hasta su posición corregida, con un desplegable opcional de otras posibilidades.

![Demostración del modo Animación con fichas volando a su posición corregida](assets/animacion.gif)

### Retroalimentación

Permite arrastrar las fichas para armar la oración; al verificar mantiene fijas las palabras correctas y devuelve al banco solo las pendientes con un anillo proporcional de avance.

![Demostración del modo Retroalimentación arrastrando fichas y verificando con anillo de avance parcial y acierto](assets/retroalimentacion.gif)

### Evaluación

Permite arrastrar las fichas sin pistas parciales; al verificar celebra si toda la oración es correcta o devuelve todas las fichas para volver a intentar.

![Demostración del modo Evaluación arrastrando fichas y verificando la oración completa](assets/evaluacion.gif)

## Cómo ejecutarlo

### Requisitos

- **Python 3.14** (versión recomendada y fijada en `backend/requirements.txt`; también funciona con otras versiones recientes de Python 3).
- Conexión a internet la primera vez para descargar las dependencias y los modelos de lenguaje:
  - Al ejecutar `pip install`, se descarga el modelo de spaCy **`es_core_news_lg`** (rueda desde GitHub Releases), junto con PyTorch y Transformers.
  - Al iniciar el servidor por primera vez, Hugging Face descarga y guarda en caché el modelo **`DeepESP/gpt2-spanish`**.

### Instalación y arranque desde un clon limpio

```bash
git clone https://github.com/DanESG-10/organizador-oraciones
cd organizador-oraciones
python -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
python backend/app/main.py
```

Al terminar la precarga de GPT-2 en consola, abre `http://127.0.0.1:8000` en el navegador.

## Estructura del proyecto

- `backend/`: servidor FastAPI, motor lingüístico y pruebas.
- `frontend/`: interfaz web estática.
- `prototipos/`: scripts históricos previos a la separación en `backend/` y `frontend/`.

### Módulos del backend (`backend/`)

- `app/main.py`: punto de entrada del servidor FastAPI; precarga los modelos al iniciar, expone `POST /api/corregir` y sirve `frontend/`.
- `config/settings.py`: configuración general (nombres de modelos spaCy/GPT-2, versión y límite de opciones devueltas).
- `core/lexico.py`: diccionarios y reglas del español (correcciones de etiquetas POS para spaCy, verbos copulativos, sustantivos verbales, terminaciones, preposiciones, negación y prioridad de clíticos).
- `core/modelos/`: estructuras de datos que viajan por el pipeline (`Token` para cada palabra, `Actante`/`Chunks` para grupos sintácticos y `FraseGenerada` para cada candidata con su puntaje).
- `core/servicios/orquestador.py`: coordinador único (`OrquestadorOraciones`) que ejecuta en orden los cuatro pasos del motor y devuelve el resultado completo.
- `core/servicios/analizador.py`: etiqueta cada palabra con spaCy (`es_core_news_lg`) y aplica las correcciones de `lexico.py`.
- `core/servicios/validar_concor.py`: comprueba la concordancia de género y número entre palabras.
- `core/servicios/chunking/`: agrupa los tokens en piezas sintácticas (verbo, frases nominales, adjetivos, negación y casos ambiguos) manteniendo aislado el estado de cada oración.
- `core/servicios/generar_frases.py`: arma las oraciones candidatas en orden sintáctico válido del español.
- `core/servicios/evaluador_oraciones.py`: cuando hay varias candidatas, las puntúa con `DeepESP/gpt2-spanish` y aplica bonificaciones sintácticas para elegir la más natural.
- `tests/`: pruebas del motor sin levantar el servidor (análisis detallado de oraciones puntuales y evaluación del corpus de 56 oraciones).

### Módulos del frontend (`frontend/js/`)

- `main.js`: punto de entrada único (`<script type="module">`), enlaza los eventos del HTML e inicializa los módulos.
- `estado.js`: estado mutable compartido entre módulos (ejecución activa, modo, texto en curso, respuesta esperada).
- `dom.js`: referencias a los elementos principales del DOM.
- `api.js`: comunicación HTTP con `POST /api/corregir` y control de timeout.
- `corpus.js`: listado de oraciones de ejemplo precargadas y selección aleatoria.
- `utils.js`: flujo común de envío (`solicitarCorreccion`), paleta y creación de fichas, escala automática y animaciones de vuelo.
- `feedback.js`: retroalimentación visual de 3 estados (anillo verde + pulgar arriba + confeti, anillo ámbar proporcional, flechas de intercambio) con soporte para `prefers-reduced-motion`.
- `app.js`: lógica del modo Animación (vuelo de fichas y alternativas desplegables).
- `drag-mode.js`: lógica de arrastrar y soltar, huecos con imán y verificación de Retroalimentación y Evaluación.
- `ui-controller.js`: cambio de modo, cancelación de operaciones en curso y acciones principales de la interfaz.
- `ejemplos-drawer.js`: cajón lateral visual de ejemplos con mini-fichas e indicador de longitud.

## Cómo funciona

- **Backend**: `POST /api/corregir` ejecuta `OrquestadorOraciones` (etiquetar → agrupar → generar → puntuar con GPT-2 si hay varias candidatas), y FastAPI sirve además `frontend/`.
- **Frontend**: en Animación consulta la API y anima las fichas; en Retroalimentación y Evaluación consulta una sola vez por oración y valida localmente los intentos de arrastrar y soltar.

## Pruebas del backend

```bash
python backend/tests/test.py   # Análisis detallado de una o varias oraciones en consola
python backend/tests/pru.py    # Evalúa el corpus de 56 oraciones y genera prutest_DeepESP.csv
```

## Limitaciones conocidas

- **Sin puntuación**: esta versión no admite signos de puntuación (`.`, `,`, `;`, etc.).
- **Solo ratón en escritorio**: los modos de arrastrar y soltar usan la API HTML5 de Drag & Drop, orientada a escritorio/proyector con ratón; no cuentan con soporte táctil en móviles ni tabletas.

## Más información

- Licencia: [GNU General Public License v3.0](LICENSE)
