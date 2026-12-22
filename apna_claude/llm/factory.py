"""Factory functions for creating OpenAI-compatible LLM clients."""

import os
from typing import Any

from openai import OpenAI

from apna_claude.config import load_config
from apna_claude.observability import get_logger

logger = get_logger(__name__)


def get_llm(config: dict[str, Any] | None = None) -> OpenAI:
    """Return an OpenAI-compatible client configured for the active LLM provider."""
    cfg = config or load_config()
    llm_cfg = cfg["llm"]
    provider = llm_cfg["provider"]
    model = llm_cfg["model"]
    api_key = llm_cfg.get("api_key", "")
    base_url = llm_cfg.get("base_url")

    if not api_key:
        env_var = llm_cfg.get("api_key_env", "OPENAI_API_KEY")
        raise ValueError(f"Missing API key for provider '{provider}'. Set {env_var} in .env.")

    logger.info(f"Using LLM provider: {provider}, model: {model}")
    client = OpenAI(api_key=api_key, base_url=base_url)

    tracing_enabled = cfg.get("tracing", {}).get("enabled", False) and bool(
        os.getenv("LANGSMITH_API_KEY")
    )
    if tracing_enabled:
        from langsmith.wrappers import wrap_openai

        client = wrap_openai(client)
        logger.info("LangSmith tracing enabled")

    return client


def get_embedder(config: dict[str, Any] | None = None) -> OpenAI:
    """Return an OpenAI client configured for embeddings."""
    cfg = config or load_config()
    emb_cfg = cfg["embeddings"]
    provider = emb_cfg["provider"]
    model = emb_cfg["model"]
    logger.info(f"Using embeddings provider: {provider}, model: {model}")
    return OpenAI()
