from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    upstage_api_key: str
    upstage_api_keys: str = ""
    upstage_key_cooldown_sec: float = 30.0
    upstage_key_auth_cooldown_sec: float = 3600.0
    admin_token: str
    lawsearch_api_key: str
    libreoffice_path: str

    database_url: str = "sqlite:///../data/contract.db"
    chroma_path: str = "../data/chroma"
    seeds_dir: str = "seed"
    cors_allowed_origins: str = "http://localhost:5173"
    cors_allowed_origin_regex: str = ""
    app_env: Literal["development", "production"] = "development"
    api_base_prefix: str = "/api/v1"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    max_upload_mb: int = 30
    max_pages: int = 100
    allowed_extensions: list[str] = [".pdf", ".png", ".jpg", ".jpeg", ".tiff"]

    libreoffice_concurrency: int = 2
    libreoffice_timeout_sec: int = 60
    libreoffice_warmup: bool = True
    hwp_size_threshold_mb: int = 5
    hwpx_size_threshold_mb: int = 10

    retrieval_concurrency: int = 5
    upstage_parse_cap: int = 1
    upstage_extract_cap: int = 2
    upstage_classify_cap: int = 2
    upstage_chat_cap: int = 8
    upstage_embed_cap: int = 1

    # multi-agent harness
    multi_agent_cell_inflight: int = 3
    multi_agent_law_articles_path: str = "seed/law_articles.json"
    multi_agent_agent_timeout_sec: float = 60.0

    rrf_k: int = 60
    rrf_min_score: float = 0.01
    compare_seed: int = 42
    solar_seed_supported: bool = False

    job_retention_days: int = 7
    seed_on_boot: bool = False
    prebake_on_boot: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()


def resolved_upstage_keys() -> list[str]:
    settings = get_settings()
    raw = settings.upstage_api_keys.strip()
    keys = [k.strip() for k in raw.split(",") if k.strip()] if raw else []
    if not keys and settings.upstage_api_key:
        keys = [settings.upstage_api_key]
    return keys
