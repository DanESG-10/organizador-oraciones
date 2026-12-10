#!/usr/bin/env python3
"""Snapshot determinista sin GPT-2 para el Paso 0.2 (línea base de refactorización).

Congela la salida completa del pipeline determinista:
    Analizador -> ConstructorDeChunks -> GeneradorOraciones
sobre las 56 oraciones de ``tests.corpus.CORPUS``, omitiendo ``EvaluadorNaturalidad``
(GPT-2) para validar refactors estructurales sin costo de inferencia ni variaciones
de modelo generativo.

Modos de uso (desde la raíz del repositorio o desde backend/):
    ./venv/bin/python backend/tests/snapshot.py --generar
    ./venv/bin/python backend/tests/snapshot.py --comparar
"""

import argparse
import difflib
import json
import sys
from pathlib import Path
from typing import Any

# Asegura que el paquete raíz de `backend/` esté en sys.path sin importar desde
# qué directorio se invoque el script (raíz del repo o backend/).
BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from core.servicios.analizador import Analizador
from core.servicios.construir_chunks import ConstructorDeChunks
from core.servicios.generar_frases import GeneradorOraciones

from tests.corpus import CORPUS

RUTA_SNAPSHOT_DEFAULT = REPO_ROOT / "baseline" / "snapshot_referencia.json"


def capturar_snapshot() -> list[dict[str, Any]]:
    """Ejecuta el pipeline determinista (sin GPT-2) sobre todo CORPUS.

    Se instancia ``Analizador`` una sola vez fuera del bucle para no recargar
    el modelo de spaCy (``es_core_news_lg``) 56 veces en memoria.
    """
    analizador = Analizador()
    constructor = ConstructorDeChunks()
    generador = GeneradorOraciones()

    registros: list[dict[str, Any]] = []

    for _estructura, _gold, entrada in CORPUS:
        # 1. Análisis morfosintáctico token a token (incluye CORRECCIONES_POS).
        tokens = analizador.analizar_oracion(entrada)

        # 2. Construcción de chunks sintácticos (frases nominales, verbo, etc.).
        chunks = constructor.generar_chunks(tokens)

        # 3. Generación de candidatas en el orden exacto de emisión.
        # El orden importa porque la API devuelve las primeras opciones en ese orden
        # y los desempates posteriores de selección dependen de la secuencia.
        candidatas = generador.generar_frases(chunks)

        # Se leen los atributos directamente (sin usar *.to_dict()) porque:
        # - La serialización legacy de Actantes omitía `es_propio` y convertía None en "".
        # - La serialización legacy de Token convertía None en ""; los métodos *_dict
        #   restantes son código legacy.
        # - Se excluyen campos muertos del modelo (chunks.adv, es_ambigua, tiempo_evaluacion).
        # - `verbo_num or None` y `verbo_gen or None` unifican "" y None, ya que
        #   ambos representan ausencia de rasgo morfológico en las comparaciones actuales.
        registro = {
            "tokens": [
                {
                    "texto": token.texto,
                    "pos": token.pos,
                    "gen": token.gen,
                    "num": token.num,
                }
                for token in tokens
            ],
            "fn": [
                {
                    "texto": fn.texto,
                    "genero": fn.genero,
                    "numero": fn.numero,
                    "es_propio": fn.es_propio,
                }
                for fn in chunks.fn
            ],
            "verbo_pre": list(chunks.verbo_pre),
            "verbo_num": chunks.verbo_num or None,
            "verbo_gen": chunks.verbo_gen or None,
            "adj": list(chunks.adj),
            "pron_imp": list(chunks.pron_imp),
            "adv_negacion": chunks.adv_negacion,
            "combinaciones_ambiguas": [
                {"sujeto": combo["sujeto"], "objeto": combo["objeto"]}
                for combo in chunks.combinaciones_ambiguas
            ],
            "candidatas": [frase.texto for frase in candidatas],
        }
        registros.append(registro)

    return registros


def serializar_snapshot(registros: list[dict[str, Any]]) -> bytes:
    """Serializa el snapshot de forma canónica a bytes UTF-8 deterministas.

    No ordena las claves (`sort_keys=False`) para preservar el orden explícito de
    campos y listas (como `candidatas`), y añade salto de línea final estándar.
    """
    texto_json = json.dumps(registros, ensure_ascii=False, indent=2) + "\n"
    return texto_json.encode("utf-8")


def generar_archivo_snapshot(ruta_salida: Path) -> None:
    """Genera y escribe el archivo de referencia en disco."""
    registros = capturar_snapshot()
    contenido_bytes = serializar_snapshot(registros)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_bytes(contenido_bytes)
    print(
        f"Snapshot generado correctamente en {ruta_salida} "
        f"({len(registros)} oraciones, {len(contenido_bytes)} bytes)."
    )


def _formatear_diferencias(referencia_bytes: bytes, actual_bytes: bytes) -> list[str]:
    """Construye un reporte legible de diferencias entre referencia y ejecución actual."""
    reporte: list[str] = []

    try:
        ref_data = json.loads(referencia_bytes.decode("utf-8"))
        act_data = json.loads(actual_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        reporte.append(f"Error al decodificar JSON para inspección de diferencias: {exc}")
        return reporte

    if isinstance(ref_data, list) and isinstance(act_data, list):
        if len(ref_data) != len(act_data):
            reporte.append(
                f"Cantidad de registros distinta: referencia={len(ref_data)} vs actual={len(act_data)}"
            )

        for idx, (ref_item, act_item) in enumerate(zip(ref_data, act_data)):
            if ref_item == act_item:
                continue

            if idx < len(CORPUS):
                estructura, _gold, entrada = CORPUS[idx]
                encabezado = f"Oración #{idx + 1} [{estructura}] {entrada!r}:"
            else:
                encabezado = f"Oración #{idx + 1}:"

            diffs_campo: list[str] = []
            claves = list(dict.fromkeys(list(ref_item.keys()) + list(act_item.keys())))
            for clave in claves:
                val_ref = ref_item.get(clave, "<AUSENTE>")
                val_act = act_item.get(clave, "<AUSENTE>")
                if val_ref != val_act:
                    diffs_campo.append(
                        f"  - {clave}:\n"
                        f"      referencia: {val_ref!r}\n"
                        f"      actual:     {val_act!r}"
                    )

            reporte.append(encabezado + "\n" + "\n".join(diffs_campo))

    # Si las estructuras deserializadas son iguales pero difieren los bytes
    # (p. ej., formato, espacios o salto de línea), mostramos diff unificado de texto.
    if not reporte:
        ref_lineas = referencia_bytes.decode("utf-8", errors="replace").splitlines(keepends=True)
        act_lineas = actual_bytes.decode("utf-8", errors="replace").splitlines(keepends=True)
        diff = "".join(
            difflib.unified_diff(
                ref_lineas,
                act_lineas,
                fromfile="referencia",
                tofile="actual",
            )
        )
        if diff:
            reporte.append("Diferencia de formato/bytes:\n" + diff)
        else:
            reporte.append(
                f"Los archivos difieren en bytes ({len(referencia_bytes)} vs {len(actual_bytes)})."
            )

    return reporte


def comparar_con_referencia(ruta_referencia: Path) -> int:
    """Compara byte a byte la ejecución actual en memoria contra el JSON guardado."""
    if not ruta_referencia.is_file():
        print(
            f"ERROR: No existe el archivo de referencia en {ruta_referencia}. "
            "Ejecuta primero con --generar.",
            file=sys.stderr,
        )
        return 1

    referencia_bytes = ruta_referencia.read_bytes()
    actual_bytes = serializar_snapshot(capturar_snapshot())

    if referencia_bytes == actual_bytes:
        print(
            f"OK: Snapshot idéntico byte a byte con {ruta_referencia} "
            f"({len(actual_bytes)} bytes)."
        )
        return 0

    print(f"ERROR: El snapshot actual difiere de {ruta_referencia}:")
    for bloque in _formatear_diferencias(referencia_bytes, actual_bytes):
        print(bloque)
    return 1


def main() -> int:
    """Punto de entrada CLI para generar o comparar el snapshot de referencia."""
    parser = argparse.ArgumentParser(
        description="Genera o compara el snapshot determinista sin GPT-2 sobre CORPUS."
    )
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument(
        "--generar",
        action="store_true",
        help="Genera baseline/snapshot_referencia.json con la salida actual del pipeline.",
    )
    modo.add_argument(
        "--comparar",
        action="store_true",
        help="Genera un snapshot en memoria y verifica identidad byte a byte contra la referencia.",
    )
    parser.add_argument(
        "--archivo",
        type=Path,
        default=RUTA_SNAPSHOT_DEFAULT,
        help=f"Ruta del JSON de snapshot (por defecto: {RUTA_SNAPSHOT_DEFAULT}).",
    )

    args = parser.parse_args()

    if args.generar:
        generar_archivo_snapshot(args.archivo)
        return 0

    return comparar_con_referencia(args.archivo)


if __name__ == "__main__":
    sys.exit(main())
