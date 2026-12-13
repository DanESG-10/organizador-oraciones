import logging
import os
import sys
import threading
from contextlib import asynccontextmanager, nullcontext
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Configuración de rutas
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from config.settings import settings

# Servicios que procesan la oración y generan sus alternativas.
from core.servicios.analizador import Analizador
from core.servicios.chunking import ConstructorDeChunks
from core.servicios.evaluador_oraciones import EvaluadorNaturalidad
from core.servicios.generar_frases import GeneradorOraciones

logging.basicConfig(level=logging.INFO)
# Evita que httpx llene la consola registrando cada petición a HuggingFace.
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


# ============ MODELOS DE DATOS ============
class CorreccionRequest(BaseModel):  # lo que envía el usuario
    texto: str


class TokenResponse(BaseModel):  # token serializado para el frontend
    texto: str
    pos: str
    gen: str | None = ""
    num: str | None = ""


class CorreccionResponse(BaseModel):  # lo que responde la api
    texto_original: str
    texto_corregido: str
    opciones: list[str]
    tokens: list[TokenResponse]


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Cargando modelos y servicios... (esto solo ocurre una vez)")
    # El lock serializa la inferencia; la variable permite desactivarlo explícitamente.
    usar_lock = os.getenv("USAR_LOCK_INFERENCIA", "1") != "0"
    app.state.lock_inferencia = threading.Lock() if usar_lock else nullcontext()
    app.state.analizador = Analizador()
    app.state.constructor_chunks = ConstructorDeChunks()
    app.state.generador = GeneradorOraciones()
    evaluador = EvaluadorNaturalidad(mostrar_logs=True)

    # Precarga GPT-2 para que la primera petición no espere a cargar el modelo.
    logger.info("🔄 Forzando carga de GPT-2 en memoria...")
    evaluador.precargar_modelo()
    app.state.evaluador = evaluador
    logger.info("✅ GPT-2 cargado y listo en memoria")

    logger.info("✅ Todo listo. Servidor esperando peticiones.")
    yield


# ============ CONFIGURACIÓN FASTAPI ============
app = FastAPI(title="Corrector Gramatical", lifespan=lifespan)

cors_origins = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
]
if cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=False,
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )

# Servir archivos estáticos
# Monta los archivos al final para que las rutas de la API tengan prioridad.
static_path = root_path.parent / "frontend"


@app.get("/")
async def read_index():
    return FileResponse(static_path / "index.html")


# ============ ENDPOINT ============
@app.post("/api/corregir", response_model=CorreccionResponse)
def corregir(request: CorreccionRequest, http_request: Request):
    state = http_request.app.state
    with state.lock_inferencia:
        tokens_obj = state.analizador.analizar_oracion(request.texto)

        chunks = state.constructor_chunks.generar_chunks(tokens_obj)
        frases = state.generador.generar_frases(chunks)

        texto_corregido = request.texto
        if len(frases) > 0:
            if len(frases) > 1:
                # El modelo se precarga al iniciar y aquí compara varias candidatas.
                mejor = state.evaluador.elegir_mejor_frase(frases, chunks)
                texto_corregido = mejor.texto if mejor else frases[0].texto
            else:
                texto_corregido = frases[0].texto

    return CorreccionResponse(
        texto_original=request.texto,
        texto_corregido=texto_corregido,
        opciones=[f.texto for f in frases[: settings.MAX_OPCIONES]],
        # Se conserva el campo del esquema aunque esta respuesta todavía lo deja vacío.
        tokens=[],
    )


# El montaje final sirve de fallback sin ocultar las rutas declaradas antes.
app.mount("/", StaticFiles(directory=static_path), name="static")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
