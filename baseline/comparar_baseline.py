#!/usr/bin/env python3
"""Compara dos archivos de resultados de línea base ignorando la procedencia."""

import argparse
import json
from pathlib import Path
import sys


CAMPOS_ENTRADA = (
    "entrada",
    "http_status",
    "texto_corregido",
    "opciones",
    "cuerpo_crudo",
    "error",
)


def comparar_estaticos(est_a: list[dict], est_b: list[dict]) -> list[str]:
    """Compara los códigos HTTP de las rutas estáticas."""
    diferencias: list[str] = []
    mapa_a = {item.get("ruta"): item for item in est_a}
    mapa_b = {item.get("ruta"): item for item in est_b}
    rutas = sorted(set(mapa_a) | set(mapa_b))

    for ruta in rutas:
        a = mapa_a.get(ruta)
        b = mapa_b.get(ruta)
        if a is None or b is None:
            diferencias.append(f"[estatico {ruta}] presente solo en uno de los archivos")
            continue
        if a.get("http_status") != b.get("http_status") or a.get("error") != b.get("error"):
            diferencias.append(
                f"[estatico {ruta}] A=(status={a.get('http_status')}, error={a.get('error')}) "
                f"vs B=(status={b.get('http_status')}, error={b.get('error')})"
            )
    return diferencias


def comparar_resultados(res_a: list[dict], res_b: list[dict]) -> list[str]:
    """Compara las entradas de /corregir por id reportando código, texto_corregido y opciones."""
    diferencias: list[str] = []
    mapa_a = {item.get("id", idx + 1): item for idx, item in enumerate(res_a)}
    mapa_b = {item.get("id", idx + 1): item for idx, item in enumerate(res_b)}
    ids = sorted(set(mapa_a) | set(mapa_b))

    for item_id in ids:
        a = mapa_a.get(item_id)
        b = mapa_b.get(item_id)
        if a is None or b is None:
            diferencias.append(f"[entrada {item_id}] presente solo en uno de los archivos")
            continue

        diffs_campos: list[str] = []
        for campo in CAMPOS_ENTRADA:
            val_a = a.get(campo)
            val_b = b.get(campo)
            if val_a != val_b:
                diffs_campos.append(f"  - {campo}: A={val_a!r} | B={val_b!r}")

        if diffs_campos:
            diferencias.append(
                f"[entrada {item_id}] ({a.get('entrada', '')!r}):\n" + "\n".join(diffs_campos)
            )
    return diferencias


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compara dos resultados de línea base ignorando procedencia."
    )
    parser.add_argument("archivo_a", type=Path, help="Primer archivo JSON de resultados")
    parser.add_argument("archivo_b", type=Path, help="Segundo archivo JSON de resultados")
    args = parser.parse_args()

    datos_a = json.loads(args.archivo_a.read_text(encoding="utf-8"))
    datos_b = json.loads(args.archivo_b.read_text(encoding="utf-8"))

    # Se ignora explícitamente datos_a["procedencia"] y datos_b["procedencia"].
    diffs_estaticos = comparar_estaticos(
        datos_a.get("estaticos", []), datos_b.get("estaticos", [])
    )
    diffs_resultados = comparar_resultados(
        datos_a.get("resultados", []), datos_b.get("resultados", [])
    )
    todas = diffs_estaticos + diffs_resultados

    if not todas:
        print("IDÉNTICOS: sin diferencias en estáticos ni en resultados (procedencia ignorada).")
        return 0

    print(f"DIFERENCIAS ENCONTRADAS ({len(todas)}):")
    for diff in todas:
        print(diff)
    return 1


if __name__ == "__main__":
    sys.exit(main())
