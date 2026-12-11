from dataclasses import dataclass


@dataclass
class FraseGenerada:
    """
    Representa una oración generada por el sistema.
    Attributes:
        texto: El texto de la oración
        puntaje_naturalidad: Puntaje de naturalidad (GPT-2)
    """
    texto: str
    puntaje_naturalidad: float | None = None
    
    def __post_init__(self):
        """Rechaza frases cuyo texto esté vacío o contenga solo espacios."""
        if not self.texto or self.texto.strip() == "":
            raise ValueError("El texto de la oración no puede estar vacío")
    
    def fue_evaluada(self) -> bool:
        """Indica si la frase tiene asignado un puntaje de naturalidad."""
        return self.puntaje_naturalidad is not None
    
    def __str__(self) -> str:
        if self.fue_evaluada():
            return f"{self.texto} (puntaje: {self.puntaje_naturalidad:.4f})"
        return self.texto
    
    def __repr__(self) -> str:
        return f"FraseGenerada(texto='{self.texto}', puntaje={self.puntaje_naturalidad})"