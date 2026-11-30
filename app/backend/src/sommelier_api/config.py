"""Configuración por variables de entorno (pydantic-settings).

No hay variables de claves de AWS: boto3 usa la cadena de credenciales por
defecto (AWS_PROFILE -> ~/.aws montado en solo lectura -> rol app-runtime).
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    aws_region: str = "eu-west-1"
    knowledge_base_id: str | None = None
    generation_model_arn: str | None = None
    kb_number_of_results: int = 6

    chat_max_message_chars: int = 500
    chat_rate_limit_per_minute: int = 10

    kb_dir: Path = Path("/app/knowledge-base")
    log_level: str = "INFO"
    enable_docs: bool = False

    @property
    def assistant_configured(self) -> bool:
        return bool(self.knowledge_base_id and self.generation_model_arn)


@lru_cache
def get_settings() -> Settings:
    return Settings()
