#!/usr/bin/env python3
"""Verifica concurrencia real contra POST /api/corregir comparando con resultado_1.json."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import threading
import urllib.error
import urllib.request


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENTRADAS = REPO_ROOT / "baseline" / "entradas.json"
DEFAULT_REFERENCIA = REPO_ROOT / "baseline" / "resultado_1.json"


def enviar_peticion(
    url_completa: str,
    ronda: int,
    entrada: dict,
    timeout: float,
    evento_inicio: threading.Event,
) -> dict:
    """Espera la señal común de arranque y envía POST JSON a /api/corregir."""
    evento_inicio.wait()
    payload = json.dumps({"texto": entrada["texto"]}).encode("utf-8")
    req = urllib.request.Request(
        url_completa,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            datos = json.loads(resp.read().decode("utf-8"))
            return {
                "ronda": ronda,
                "id": entrada["id"],
                "http_status": resp.status,
                "texto_corregido": datos.get("texto_corregido"),
                "opciones": datos.get("opciones"),
                "error": None,
            }
    except urllib.error.HTTPError as exc:
        cuerpo = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        return {
            "ronda": ronda,
            "id": entrada["id"],
            "http_status": exc.code,
            "texto_corregido": None,
            "opciones": None,
            "error": f"HTTPError {exc.code}: {cuerpo}",
        }
    except Exception as exc:
        return {
            "ronda": ronda,
            "id": entrada["id"],
            "http_status": None,
            "texto_corregido": None,
            "opciones": None,
            "error": str(exc),
        }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Lanza peticiones concurrentes a /api/corregir y compara con la línea base."
    )
    parser.add_argument("--url", required=True, help="URL base (ej. http://127.0.0.1:8000)")
    parser.add_argument("--endpoint", default="/api/corregir", help="Ruta POST (default /api/corregir)")
    parser.add_argument("--entradas", type=Path, default=DEFAULT_ENTRADAS)
    parser.add_argument("--referencia", type=Path, default=DEFAULT_REFERENCIA)
    parser.add_argument("--workers", type=int, default=4, help="Hilos simultáneos (default 4)")
    parser.add_argument("--rondas", type=int, default=3, help="Repeticiones de las 15 entradas (default 3)")
    parser.add_argument("--timeout", type=float, default=60.0)
    args = parser.parse_args()

    entradas = json.loads(args.entradas.read_text(encoding="utf-8"))
    ref_doc = json.loads(args.referencia.read_text(encoding="utf-8"))
    esperados = {item["id"]: item for item in ref_doc["resultados"]}
    url_completa = f"{args.url.rstrip('/')}/" + args.endpoint.lstrip("/")

    tareas = [
        (ronda, entrada)
        for ronda in range(1, args.rondas + 1)
        for entrada in entradas
    ]
    evento_inicio = threading.Event()
    fallos: list[str] = []

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futuros = [
            pool.submit(enviar_peticion, url_completa, ronda, entrada, args.timeout, evento_inicio)
            for ronda, entrada in tareas
        ]
        evento_inicio.set()
        for fut in as_completed(futuros):
            res = fut.result()
            ref = esperados[res["id"]]
            if (
                res["error"] is not None
                or res["http_status"] != ref["http_status"]
                or res["texto_corregido"] != ref["texto_corregido"]
                or res["opciones"] != ref["opciones"]
            ):
                fallos.append(
                    f"[ronda {res['ronda']}, id {res['id']}] "
                    f"obtenido=(status={res['http_status']}, texto={res['texto_corregido']!r}, "
                    f"opciones={res['opciones']!r}, error={res['error']!r}) != "
                    f"esperado=(status={ref['http_status']}, texto={ref['texto_corregido']!r}, "
                    f"opciones={ref['opciones']!r})"
                )

    total = len(tareas)
    if fallos:
        print(f"FALLO CONCURRENCIA: {len(fallos)}/{total} respuestas con diferencias o error:")
        for f in fallos:
            print(" ", f)
        return 1

    print(f"OK CONCURRENCIA: {total}/{total} peticiones ({args.workers} hilos) idénticas a {args.referencia.name}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
