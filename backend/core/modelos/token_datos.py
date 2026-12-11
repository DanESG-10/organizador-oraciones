from dataclasses import dataclass

"""Aquí se representa todo lo que tiene que ver con un token"""

@dataclass(frozen=True, slots=True)
class Token:
    # Impide que un consumidor cambie los rasgos que usan los demás componentes.
    texto: str
    pos: str  # categoría gramatical
    gen: str | None = None  # género
    num: str | None = None  # número

    def __post_init__(self):
        """Rechaza tokens sin texto o sin categoría gramatical."""
        if not self.texto:
            raise ValueError("El texto del token no puede estar vacío")
        if not self.pos:
            raise ValueError("El POS tag es obligatorio")

    def tiene_gen(self) -> bool:
        """Indica si el token contiene un género no vacío."""
        return self.gen is not None and self.gen != ""

    def tiene_num(self) -> bool:
        """Indica si el token contiene un número no vacío."""
        return self.num is not None and self.num != ""

    def __str__(self) -> str:
        return f"{self.texto} ({self.pos})"

    def __repr__(self) -> str:
        return f"Token(texto='{self.texto}', pos='{self.pos}', gen={self.gen}, num={self.num})"