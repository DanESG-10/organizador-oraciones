"""Configuración centralizada del proyecto."""


class Settings:
    """Configuración global de la aplicación."""

    SPACY_MODEL: str = "es_core_news_lg"
    GPT2_MODEL: str = "DeepESP/gpt2-spanish"
    APP_VERSION: str = "1.0.0"
    MAX_OPCIONES: int = 5


settings = Settings()
