from dataclasses import dataclass, field

from config.settings import settings

from core.modelos.token_datos import Token

"""se crean las frases nominales
apartir de las palabras o tokens
"""
@dataclass      #se usa para modelos, contenedores, ahora el __init__
class Actantes:
    """
    Representa una Actantes, eje:"los estudiantes"
    """
    texto: str
    genero: str | None = None
    numero: str | None = None
    es_propio: bool = False

    def to_token(self) -> Token:
        """
        Convierte Actantes a Token para poder usar ValidarConcordancia.
        """
        return Token(
            texto=self.texto,
            pos="NOUN",
            gen=self.genero,
            num=self.numero
        )


@dataclass
class Chunks:
    """
    Contenedor de fragmentos y de palabras clasificadas por categoría
        fn: Lista de frases nominales
        ...
        combinaciones_ambiguas: Lista de combinaciones posibles en casos ambiguos
    """
    fn: list[Actantes] = field(default_factory=list)
    verbo_pre: list[str] = field(default_factory=list)
    adj: list[str] = field(default_factory=list)
    adv: list[str] = field(default_factory=list)
    #nombres: List[str] = field(default_factory=list)
    pron_imp: list[str] = field(default_factory=list) # "se" no siempre es un pronomobre imp, pero no varía
    verbo_num: str | None = None
    verbo_gen: str | None = None
    adv_negacion: str | None = None
    combinaciones_ambiguas: list[dict] = field(default_factory=list)
    
    def agregar_frase_nominal(self, texto: str, genero: str | None = None, 
                              numero: str | None = None, es_propio: bool = False):
        """Agrega una Actantes al chunk"""
        fn = Actantes(texto=texto, genero=genero, numero=numero, es_propio=es_propio)
        self.fn.append(fn)
    
    def agregar_verbo(self, verbo: str):
        """Agrega una palabra al sintagma verbal"""
        self.verbo_pre.append(verbo)
    
    def tiene_verbo(self) -> bool:
        """Verifica si hay al menos un verbo"""
        return len(self.verbo_pre) > 0
    
    def tiene_frases_nominales(self) -> bool:
        """Verifica si hay frases nominales"""
        return len(self.fn) > 0
    
    def tiene_ambiguedad(self) -> bool:
        """Verifica si hay ambigüedad sintáctica"""
        return len(self.combinaciones_ambiguas) > 0
    
    def tiene_participio(self) -> bool:
        if len(self.verbo_pre) < 2:
            return False
        for v in self.verbo_pre:
            if any(v.endswith(t) for t in settings.TERMINACIONES_PARTICIPIO):
                return True
        
        return False
    
    def __str__(self) -> str:
        return f"Chunks(fn={len(self.fn)}, verbo_pre={len(self.verbo_pre)}, ADJ={len(self.adj)})"