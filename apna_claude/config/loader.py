"""Configuration loader for environment variables and config.yaml."""

from pathlib import Path
import os
from typing import Any

from dotenv import load_dotenv
import yaml

CONFIG_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CONFIG_DIR.parent.parent
DEFAULT_CONFIG_PATH = CONFIG_DIR / "config.yaml"

PROVIDER_ENV_MAP: dict[str, tuple[str, str, str | None]] = {
    "openai": ("OPENAI_API_KEY", "OPENAI_MODEL", None),
    "groq": ("GROQ_API_KEY", "GROQ_MODEL", "https://api.groq.com/openai/v1"),
}


def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load .env variables and merge them with settings from config.yaml."""
    load_dotenv(PROJECT_ROOT / ".env")

    path = Path(config_path) if config_path is not None else DEFAULT_CONFIG_PATH
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        config: dict[str, Any] = yaml.safe_load(file) or {}

    llm_cfg = config.setdefault("llm", {})
    if env_provider := os.getenv("LLM_PROVIDER"):
        llm_cfg["provider"] = env_provider

    provider = str(llm_cfg.get("provider", "openai")).lower()
    api_key_env, model_env, default_base_url = PROVIDER_ENV_MAP.get(
        provider, ("OPENAI_API_KEY", "OPENAI_MODEL", None)
    )

    if env_model := os.getenv(model_env):
        llm_cfg["model"] = env_model
    llm_cfg["api_key"] = os.getenv(api_key_env, "")
    llm_cfg["api_key_env"] = api_key_env
    if default_base_url and not llm_cfg.get("base_url"):
        llm_cfg["base_url"] = default_base_url

    logging_cfg = config.setdefault("logging", {})
    if env_log_level := os.getenv("LOG_LEVEL"):
        logging_cfg["level"] = env_log_level

    tracing_cfg = config.setdefault("tracing", {})
    if (env_tracing := os.getenv("LANGSMITH_TRACING")) is not None:
        tracing_cfg["enabled"] = env_tracing.strip().lower() in {"1", "true", "yes"}
    if env_project := os.getenv("LANGSMITH_PROJECT") or os.getenv("LANGSMITH_AGENT_ID"):
        tracing_cfg["project"] = env_project
    if tracing_cfg.get("project") and not os.getenv("LANGSMITH_PROJECT"):
        os.environ["LANGSMITH_PROJECT"] = str(tracing_cfg["project"])

    return config
