import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import settings
from core.servicios.analizador import Analizador
from core.servicios.construir_chunks import ConstructorDeChunks
from core.servicios.evaluador_oraciones import EvaluadorNaturalidad
from core.servicios.generar_frases import GeneradorOraciones

from tests.corpus import CORPUS


# Recibe el analizador ya creado para no recargar spaCy (es_core_news_lg) en cada oración.
def analizar_oracion(analizador, texto):
    return analizador.analizar_oracion(texto)


def generar_chunks(tokens):
    constructor = ConstructorDeChunks()
    return constructor.generar_chunks(tokens)


def generar_frases(chunks):
    generador = GeneradorOraciones()
    return generador.generar_frases(chunks)


def evaluar_corpus():
    # Se carga spaCy una sola vez en memoria (evita agotar la RAM en las 56 iteraciones).
    analizador = Analizador()
    evaluador = EvaluadorNaturalidad(mostrar_logs=False)
    resultados_finales = []
    correctas_global = 0

    print("\n" + "=" * 60)
    print("PROCESANDO EVALUACIÓN Y GENERANDO CSV")
    print("=" * 60)

    for i, (estructura, gold, entrada) in enumerate(CORPUS, 1):
        # Proceso del sistema
        tokens = analizar_oracion(analizador, entrada)
        chunks = generar_chunks(tokens)
        candidatas = generar_frases(chunks)
        mejor = evaluador.elegir_mejor_frase(candidatas, chunks)

        salida = mejor.texto if mejor else "SIN SALIDA"
        es_correcto = salida.strip().lower() == gold.strip().lower()

        if es_correcto:
            correctas_global += 1

        # 1. Lógica de Error: Solo marcar E3 si falló habiendo múltiples opciones
        tipo_error = "Error" if (not es_correcto and len(candidatas) > 1) else ""

        # 2. Verificar si usó el corrector de POS (de settings.py)
        uso_corrector = "No"
        palabras_entrada = entrada.split()
        # Accedemos a settings.CORRECCIONES_POS que definiste en settings.py
        for p in palabras_entrada:
            if p.lower() in settings.CORRECCIONES_POS:
                uso_corrector = "Sí"
                break

        # Guardar datos para el archivo
        resultados_finales.append(
            {
                "ID": i,
                "Salida del sistema": salida,
                "Correcto (0/1)": 1 if es_correcto else 0,
                "Tipo de error": tipo_error,
                "Usó corrección": uso_corrector,
            }
        )

        print(f"[{i:02d}] {'OK' if es_correcto else 'FALLO'} - {estructura}")

    # ============================================================
    # EXPORTAR A CSV (Compatible con Excel)
    # ============================================================
    output_path = Path(__file__).parent / "prutest_DeepESP.csv"

    with open(output_path, mode="w", encoding="utf-8-sig", newline="") as f:
        # Usamos utf-8-sig para que Excel reconozca los tildes automáticamente
        campos = [
            "ID",
            "Salida del sistema",
            "Correcto (0/1)",
            "Tipo de error",
            "Usó corrección",
        ]
        writer = csv.DictWriter(
            f, fieldnames=campos, delimiter=";"
        )  # Delimitador ';' es mejor para Excel en español

        writer.writeheader()
        writer.writerows(resultados_finales)

    print("\n" + "=" * 60)
    print(
        f"EMR GLOBAL: {correctas_global}/{len(CORPUS)} ({round(correctas_global / len(CORPUS) * 100, 1)}%)"
    )
    print(f"Archivo generado: {output_path.name}")
    print("=" * 60)


if __name__ == "__main__":
    evaluar_corpus()
