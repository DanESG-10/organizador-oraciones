🇪🇸 [Leer en español](README.es.md)

# Sentence Corrector (Corrector de Oraciones)

## Purpose and Context

**Corrector de Oraciones** is a support tool designed for teachers to work on Spanish syntactic word order alongside their students and supervise the process; it is not intended as a standalone autonomous application.

It is designed to support **deaf students**, learners of **Spanish as a second language (L2)**, and people with difficulties learning syntax. All interaction and feedback are visual, without relying on sound or audio.

The project stems from an undergraduate thesis for the degree in Humanities and Spanish Language (*Licenciatura en Humanidades y Lengua Castellana*), titled *Propuesta de un aplicativo web para la reorganización sintáctica de oraciones simples* ("Proposal for a web application for the syntactic reorganization of simple sentences").

### Tools Used

- **Linguistic analysis**: Python (`3.14`), **spaCy** (`3.8.16`), and the Spanish model `es_core_news_lg`.
- **Language model**: **Transformers** (`5.17.0`) and **PyTorch** (`2.14.0`) with the `DeepESP/gpt2-spanish` model.
- **Server and API**: **FastAPI** (`0.141.1`), **Uvicorn** (`0.53.0`), and **Pydantic** (`2.13.5`).
- **Frontend**: **HTML, CSS, and vanilla JavaScript** with native ES modules, with no frameworks or build tools.

## Usage Modes

### Animation (*Animación*)

Displays the scrambled sentence and animates each word chip flying to its corrected position, with an optional dropdown for other possibilities.

![Demonstration of Animation mode with word chips flying into their corrected positions](assets/animacion.gif)

### Feedback (*Retroalimentación*)

Lets the user drag word chips to build the sentence; upon verification, it keeps correct words locked in place and returns only the remaining ones to the bank with a proportional progress ring.

![Demonstration of Feedback mode dragging word chips and verifying with a proportional progress ring and success feedback](assets/retroalimentacion.gif)

### Evaluation (*Evaluación*)

Lets the user drag word chips without partial hints; upon verification, it celebrates if the entire sentence is correct or returns all chips to try again.

![Demonstration of Evaluation mode dragging word chips and verifying the full sentence](assets/evaluacion.gif)

## How to Run

### Requirements

- **Python 3.14** (recommended version, pinned in `backend/requirements.txt`; it also works with other recent Python 3 versions).
- Internet connection on first run to download dependencies and language models:
  - Running `pip install` downloads the spaCy **`es_core_news_lg`** model (wheel from GitHub Releases), along with PyTorch and Transformers.
  - Starting the server for the first time downloads and caches the **`DeepESP/gpt2-spanish`** model from Hugging Face.

### Installation and Startup from a Clean Clone

```bash
git clone https://github.com/DanESG-10/organizador-oraciones
cd organizador-oraciones
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
python backend/app/main.py
```

Once GPT-2 preloading finishes in the console, open `http://127.0.0.1:8000` in your browser.

## Project Structure

- `backend/`: FastAPI server, linguistic engine, and tests.
- `frontend/`: static web interface.
- `prototipos/`: historical scripts prior to the split into `backend/` and `frontend/`.

### Backend Modules (`backend/`)

- `app/main.py`: FastAPI server entry point; preloads the models on startup, exposes `POST /api/corregir`, and serves `frontend/`.
- `config/settings.py`: general configuration (spaCy/GPT-2 model names, app version, and max returned options).
- `core/lexico.py`: Spanish lexical tables and rules (POS corrections for spaCy, copulative verbs, verbal nouns, verb endings, prepositions, negation, and clitic priority).
- `core/modelos/`: data structures passed through the pipeline (`Token` for each word, `Actante`/`Chunks` for syntactic groups, and `FraseGenerada` for each candidate sentence and its score).
- `core/servicios/orquestador.py`: single coordinator (`OrquestadorOraciones`) that runs the four engine stages in order and returns the full result.
- `core/servicios/analizador.py`: tags each word with spaCy (`es_core_news_lg`) and applies the POS corrections from `lexico.py`.
- `core/servicios/validar_concor.py`: checks gender and number agreement between words.
- `core/servicios/chunking/`: groups tokens into syntactic units (verb, noun phrases, adjectives, negation, and ambiguous cases) while keeping each sentence's state isolated.
- `core/servicios/generar_frases.py`: builds candidate sentences in valid Spanish syntactic order.
- `core/servicios/evaluador_oraciones.py`: when multiple candidates exist, scores them with `DeepESP/gpt2-spanish` and applies syntactic bonuses to pick the most natural one.
- `tests/`: engine testing without starting the server (detailed analysis of individual sentences and evaluation over the 56-sentence corpus).

### Frontend Modules (`frontend/js/`)

- `main.js`: single entry point (`<script type="module">`), binds HTML event listeners and initializes the modules.
- `estado.js`: shared mutable state across modules (active run token, mode, in-progress text, expected answer).
- `dom.js`: references to the main DOM elements.
- `api.js`: HTTP communication with `POST /api/corregir` and timeout handling.
- `corpus.js`: list of preloaded example sentences and random selection.
- `utils.js`: shared submission flow (`solicitarCorreccion`), chip color palette and creation, automatic scaling, and flight animations.
- `feedback.js`: 3-state visual feedback (green ring + thumbs up + confetti, proportional amber ring, swap arrows) with `prefers-reduced-motion` support.
- `app.js`: Animation mode logic (chip flight and collapsible alternatives).
- `drag-mode.js`: drag-and-drop logic, magnetic placeholders, and verification for Feedback and Evaluation modes.
- `ui-controller.js`: mode switching, cancellation of in-progress operations, and main interface actions.
- `ejemplos-drawer.js`: visual side drawer of examples with mini-chips and length indicator.

## How It Works

- **Backend**: `POST /api/corregir` runs `OrquestadorOraciones` (tag → group → generate → rank with GPT-2 when multiple candidates exist), and FastAPI also serves `frontend/`.
- **Frontend**: in Animation mode it queries the API and animates the chips; in Feedback and Evaluation modes it queries once per sentence and validates drag-and-drop locally.

## Backend Tests

```bash
python backend/tests/test.py   # Detailed analysis of one or several sentences in the console
python backend/tests/pru.py    # Evaluates the 56-sentence corpus and exports prutest_DeepESP.csv
```

## Known Limitations

- **No punctuation**: this version does not support punctuation marks (`.`, `,`, `;`, etc.).
- **Desktop mouse only**: drag-and-drop modes use the HTML5 Drag & Drop API, aimed at desktop/projector use with a mouse; touch input on phones or tablets is not supported.

## More Information

- License: [GNU General Public License v3.0](LICENSE)
