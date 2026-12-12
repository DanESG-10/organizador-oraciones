"""Construcción de chunks a partir de los tokens de una oración.

Expone solo ConstructorDeChunks; los demás módulos son internos.
No analiza texto: recibe tokens ya etiquetados.
"""

from core.servicios.chunking.constructor import ConstructorDeChunks

__all__ = ["ConstructorDeChunks"]
