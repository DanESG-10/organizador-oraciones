"""Estado que cambia mientras se construyen los chunks de una oración.
- Guarda qué tokens ya fueron consumidos y cuántos determinantes había al empezar.
Solo almacena datos: no clasifica ni decide nada.
"""
from dataclasses import dataclass, field


@dataclass
class EstadoOracion:
    indices_usados: set[int] = field(default_factory=set)
    total_dets: int = 0
