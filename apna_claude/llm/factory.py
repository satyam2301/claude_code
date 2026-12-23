"""Factory functions for creating OpenAI-compatible LLM clients and embedders."""

import os
from typing import Any

from openai import OpenAI
import requests

from apna_claude.config import load_config
from apna_claude.observability import get_logger

logger = get_logger(__name__)

PINECONE_EMBED_URL = "https://api.pinecone.io/embed"


class PineconeEmbedder:
    """Lightweight HTTP embedder using Pinecone's built-in Inference API."""

    def __init__(self, model: str, api_key: str, timeout: int = 30) -> None:
        self.model = model
        self.api_key = api_key
        self.timeout = timeout

    def embed(self, texts: list[str], input_type: str = "passage") -> list[list[float]]:
        """Return embedding vectors for a list of texts."""
        if not self.api_key:
            raise ValueError("Missing PINECONE_API_KEY in .env for Pinecone embeddings.")
        if not texts:
            return []

        response = requests.post(
            PINECONE_EMBED_URL,
            headers={
                "Api-Key": self.api_key,
                "Content-Type": "application/json",
                "X-Pinecone-API-Version": "2025-04",
            },
            json={
                "model": self.model,
                "parameters": {"input_type": input_type, "truncate": "END"},
                "inputs": [{"text": text} for text in texts],
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json().get("data", [])
        return [[float(x) for x in item["values"]] for item in data]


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


def get_embedder(
    config: dict[str, Any] | None = None,
) -> PineconeEmbedder | OpenAI:
    """Return an embedder client configured for the active embeddings provider."""
    cfg = config or load_config()
    emb_cfg = cfg["embeddings"]
    provider = emb_cfg["provider"]
    model = emb_cfg["model"]
    logger.info(f"Using embeddings provider: {provider}, model: {model}")

    if provider == "pinecone":
        return PineconeEmbedder(
            model=model,
            api_key=emb_cfg.get("api_key", ""),
        )
    return OpenAI()
