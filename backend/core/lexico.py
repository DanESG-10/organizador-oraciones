"""Conocimiento léxico compartido por el analizador y el procesamiento de chunks."""

from types import MappingProxyType

# Los conjuntos sirven para pertenencias rápidas y no afectan al orden de salida.
SUSTANTIVOS_VERBALES = frozenset({
    "afloja", "agarra", "ama", "ata", "atornilla", "baila", "baja", "barniza",
    "bebe", "borda", "brinca", "bucea", "calma", "canto", "caza", "combate",
    "compra", "copia", "copio", "corta", "cosecha", "cura", "custodia", "debate",
    "empuja", "empuña", "entrevista", "eres", "es", "escala", "gira", "guarda",
    "ladra", "lanza", "manda", "martilla", "mira", "muerde", "nada", "odia",
    "para", "patina", "pega", "pelea", "pesca", "pilota", "rema", "resbala",
    "rota", "siembra", "suelta", "surfea", "tira", "trepa", "trota", "uso", "vino",
})

PREPOSICIONES_ESPECIALES = frozenset({
    "a", "contra", "desde", "entre", "hacia", "hasta", "según", "sin",
})

ADVERBIOS_NEGACION = frozenset({"no", "nunca", "jamás", "tampoco", "ni"})
VERBOS_COPULATIVOS = frozenset({"es", "parece"})

# Las tuplas se usan como argumentos de endswith y conservan el orden definido.
TERMINACIONES_INFINITIVO = ("ar", "er", "ir")
TERMINACIONES_GERUNDIO = ("ando", "iendo", "yendo")
TERMINACIONES_NO_PERSONALES = TERMINACIONES_INFINITIVO + TERMINACIONES_GERUNDIO
TERMINACIONES_PARTICIPIO = (
    "oto", "lto", "ado", "ido", "sto", "cho", "rto", "sta", "das", "dos",
    "ada", "do", "ito", "cha", "rita",
)

# El orden fija qué clítico se selecciona primero.
JERARQUIA_CLITICOS = (
    "se", "te", "me", "le", "lo", "la", "nos", "os", "les", "las", "los",
)
# Máximo de clíticos que se reservan por oración.
MAX_PRON_IMP = 3

# Palabras que spaCy etiqueta mal; se fuerza su categoría y rasgos. Es solo lectura.
# 'baila' no se corrige: puede ser verbo o el nombre de un pez.
CORRECCIONES_POS = MappingProxyType({
    "perro": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "carpintero": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "acertijo": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "mar": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "celular": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "tejado": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "universidad": {"pos": "NOUN", "gen": "Fem", "num": "Sing"},
    "ave": {"pos": "NOUN", "num": "Sing"},
    "bebé": {"pos": "NOUN", "num": "Sing"},
    "pájaro": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "clóset": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "techo": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "cuarto": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "horno": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "armario": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "agua": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},  # convención del proyecto
    "médico": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "paciente": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "anciano": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "delincuente": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "español": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "autobus": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "bus": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "vida": {"pos": "NOUN", "gen": "Fem", "num": "Sing"},
    "mi": {"pos": "DET", "num": "Sing"},
    "tu": {"pos": "DET", "num": "Sing"},
    "tú": {"pos": "PROPN"},  # convención del proyecto
    "mío": {"pos": "PRON", "gen": "Masc", "num": "Sing"},
    "este": {"pos": "DET", "gen": "Masc", "num": "Sing"},
    "ese": {"pos": "DET", "gen": "Masc", "num": "Sing"},
    "esa": {"pos": "DET", "gen": "Fem", "num": "Sing"},
    "puede": {"pos": "VERB", "num": "Sing"},
    "marchitan": {"pos": "VERB", "num": "Plur"},
    "fuiste": {"pos": "VERB", "num": "Sing"},
    "fría": {"pos": "ADJ", "num": "Sing"},
    "rojo": {"pos": "ADJ", "gen": "Masc", "num": "Sing"},
    "vestido": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "negro": {"pos": "ADJ", "gen": "Masc", "num": "Sing"},
    "mecánico": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "tus": {"pos": "DET", "num": "Plur"},
    "primos": {"pos": "NOUN", "gen": "Masc", "num": "Plur"},
    "joven": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
    "puerta": {"pos": "NOUN", "gen": "Fem", "num": "Sing"},
    "teléfono": {"pos": "NOUN", "gen": "Masc", "num": "Sing"},
})


def es_participio(palabra: str) -> bool:
    """Indica si una palabra termina con una terminación de participio registrada.

    Compara la palabra tal cual, sin pasarla a minúsculas.
    """
    return any(palabra.endswith(sufijo) for sufijo in TERMINACIONES_PARTICIPIO)
