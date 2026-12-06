#!/usr/bin/env python3
"""Ejecuta la línea base de comportamiento contra el servidor FastAPI."""

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import urllib.error
import urllib.request


BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
DEFAULT_ENTRADAS = BASE_DIR / "entradas.json"
DEFAULT_REQUIREMENTS = REPO_ROOT / "backend" / "requirements.txt"
RUTAS_ESTATICAS = ["/", "/js/api.js", "/css/styles.css"]


def obtener_commit_git(repo_root: Path) -> str:
    """Obtiene el hash del commit actual via git rev-parse HEAD."""
    try:
        salida = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            stderr=subprocess.STDOUT,
            text=True,
        )
        return salida.strip()
    except Exception as exc:
        return f"error: {exc}"


def leer_paquetes_requirements(req_path: Path) -> list[str]:
    """Extrae los nombres de paquetes desde requirements.txt."""
    if not req_path.is_file():
        return []
    paquetes: list[str] = []
    for linea in req_path.read_text(encoding="utf-8").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#"):
            continue
        nombre = re.split(r"[=<>!~;\s@]+", limpia, maxsplit=1)[0]
        if nombre:
            paquetes.append(nombre)
    return paquetes


def obtener_versiones_dependencias(req_path: Path) -> dict[str, str]:
    """Consulta importlib.metadata para cada librería de requirements.txt."""
    versiones: dict[str, str] = {}
    for paquete in leer_paquetes_requirements(req_path):
        try:
            versiones[paquete] = importlib.metadata.version(paquete)
        except importlib.metadata.PackageNotFoundError:
            versiones[paquete] = "no_instalado"
    return versiones


def recopilar_procedencia(url_base: str, entradas_path: Path) -> dict:
    """Construye la sección de procedencia de la ejecución."""
    entradas_bytes = entradas_path.read_bytes()
    return {
        "git_commit": obtener_commit_git(REPO_ROOT),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "dependencias": obtener_versiones_dependencias(DEFAULT_REQUIREMENTS),
        "entradas_sha256": hashlib.sha256(entradas_bytes).hexdigest(),
        "fecha": datetime.now(timezone.utc).isoformat(),
        "url_usada": url_base,
    }


def verificar_estatico(url_base: str, ruta: str, timeout: float) -> dict:
    """Realiza GET a una ruta estática y registra únicamente el código HTTP."""
    url = f"{url_base.rstrip('/')}{ruta}"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            codigo = resp.status
            return {"ruta": ruta, "http_status": codigo, "ok_200": codigo == 200}
    except urllib.error.HTTPError as exc:
        return {"ruta": ruta, "http_status": exc.code, "ok_200": exc.code == 200}
    except Exception as exc:
        return {"ruta": ruta, "http_status": None, "ok_200": False, "error": str(exc)}


def procesar_cuerpo_respuesta(codigo: int, cuerpo_bytes: bytes) -> dict:
    """Extrae texto_corregido/opciones si es JSON dict; si no, guarda cuerpo crudo."""
    cuerpo_crudo = cuerpo_bytes.decode("utf-8", errors="replace")
    try:
        datos = json.loads(cuerpo_crudo)
    except json.JSONDecodeError:
        return {
            "http_status": codigo,
            "es_json": False,
            "cuerpo_crudo": cuerpo_crudo,
        }

    if isinstance(datos, dict):
        resultado = {
            "http_status": codigo,
            "es_json": True,
            "texto_corregido": datos.get("texto_corregido"),
            "opciones": datos.get("opciones"),
        }
        if "texto_corregido" not in datos or "opciones" not in datos:
            resultado["cuerpo_crudo"] = cuerpo_crudo
        return resultado

    return {
        "http_status": codigo,
        "es_json": True,
        "cuerpo_crudo": cuerpo_crudo,
    }


def consultar_corregir(
    url_base: str, entrada: dict, timeout: float, endpoint: str = "/corregir"
) -> dict:
    """Envía POST al endpoint indicado con {"texto": ...} sin abortar ante errores."""
    ruta_endpoint = "/" + endpoint.lstrip("/")
    url = f"{url_base.rstrip('/')}{ruta_endpoint}"
    payload = json.dumps({"texto": entrada["texto"]}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    base_registro = {"id": entrada["id"], "entrada": entrada["texto"]}

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            cuerpo = resp.read()
            return {**base_registro, **procesar_cuerpo_respuesta(resp.status, cuerpo)}
    except urllib.error.HTTPError as exc:
        cuerpo = exc.read() if exc.fp is not None else b""
        return {**base_registro, **procesar_cuerpo_respuesta(exc.code, cuerpo)}
    except Exception as exc:
        return {
            **base_registro,
            "http_status": None,
            "es_json": False,
            "cuerpo_crudo": "",
            "error": str(exc),
        }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ejecuta la línea base contra /corregir y estáticos."
    )
    parser.add_argument(
        "--url",
        required=True,
        help="URL base del servidor (ej. http://127.0.0.1:8000)",
    )
    parser.add_argument(
        "--entradas",
        type=Path,
        default=DEFAULT_ENTRADAS,
        help="Ruta al JSON de entradas (por defecto baseline/entradas.json)",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        required=True,
        help="Ruta del archivo JSON de resultados",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="Timeout por petición en segundos (por defecto 60)",
    )
    parser.add_argument(
        "--endpoint",
        default="/corregir",
        help="Ruta del endpoint POST a consultar (por defecto /corregir)",
    )
    args = parser.parse_args()

    entradas = json.loads(args.entradas.read_text(encoding="utf-8"))
    procedencia = recopilar_procedencia(args.url, args.entradas)
    estaticos = [verificar_estatico(args.url, ruta, args.timeout) for ruta in RUTAS_ESTATICAS]
    resultados = [
        consultar_corregir(args.url, entrada, args.timeout, args.endpoint)
        for entrada in entradas
    ]

    documento = {
        "procedencia": procedencia,
        "estaticos": estaticos,
        "resultados": resultados,
    }

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(
        json.dumps(documento, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Línea base guardada en: {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
