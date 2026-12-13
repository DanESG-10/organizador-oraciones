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
cd Organizador
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
python backend/app/main.py
```

Once GPT-2 preloading finishes in the console, open `http://127.0.0.1:8000` in your browser.

## Project Structure

- `backend/`: FastAPI API (`app/main.py`), configuration (`config/settings.py`), linguistic pipeline (`core/`), and tests (`tests/`).
- `frontend/`: web interface in HTML, CSS, and vanilla JavaScript with ES modules, with no frameworks or build step.
- `prototipos/`: historical scripts prior to the split into `backend/` and `frontend/`.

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

- **Backend**: `OrquestadorOraciones` analyzes the sentence with spaCy (`es_core_news_lg`), groups phrases (verb, actants, modifiers, and ambiguity), generates grammatically concordant candidates, and ranks them with `DeepESP/gpt2-spanish`. FastAPI preloads the model on startup, serializes inference with a lock, and serves both `POST /api/corregir` and the static files from `frontend/`.
- **Frontend**: static ES-module application served by FastAPI. In Animation mode it queries the API and flies the chips; in Feedback and Evaluation modes it queries once when loading the sentence and validates drag-and-drop attempts locally.

## Backend Tests

With the virtual environment activated, run the quick orchestrator tests from the project root:

```bash
python backend/tests/test.py
```

## Known Limitations

- **Punctuation attached to a word**: the frontend splits by whitespace (`"casa."`), whereas the backend separates trailing punctuation (`"casa"`), so attached punctuation can prevent that chip from matching or flying.
- **Sentences without a verb**: when the text contains no verb, the backend returns the message `"No se pudo construir oración (falta verbo)"` ("Could not construct sentence (missing verb)"), and the frontend currently displays it as word chips.
- **Desktop mouse only**: drag-and-drop modes use the HTML5 Drag & Drop API, aimed at desktop/projector use with a mouse; touch input on phones or tablets is not supported.

## Design Decisions

- **Mandatory accent marks (tildes)**: word comparison intentionally requires exact accent marks to reinforce proper Spanish spelling, rather than normalizing or ignoring them.

## More Information

- License: [GNU General Public License v3.0](LICENSE)
