"""Lightweight HTTP client for storing and querying code chunk vectors in Pinecone."""

from typing import Any

import requests

from apna_claude.context.indexers.code_indexer import CodeChunk

PINECONE_CONTROL_URL = "https://api.pinecone.io/indexes"


class PineconeStore:
    """Upserts and queries CodeChunk vectors using Pinecone's REST API."""

    def __init__(
        self,
        api_key: str,
        index_name: str = "apna-claude",
        host: str | None = None,
        namespace: str = "default",
        timeout: int = 30,
    ) -> None:
        if not api_key:
            raise ValueError("Missing PINECONE_API_KEY in .env.")
        self.api_key = api_key
        self.index_name = index_name
        self.host = host.removeprefix("https://") if host else None
        self.namespace = namespace
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {
            "Api-Key": self.api_key,
            "Content-Type": "application/json",
        }

    def _ensure_host(self, dimension: int | None = None) -> str:
        """Resolve the Pinecone index host, creating a serverless index if needed."""
        if self.host:
            return self.host

        url = f"{PINECONE_CONTROL_URL}/{self.index_name}"
        resp = requests.get(url, headers=self._headers(), timeout=self.timeout)
        if resp.status_code == 404 and dimension is not None:
            create_payload = {
                "name": self.index_name,
                "dimension": dimension,
                "metric": "cosine",
                "spec": {"serverless": {"cloud": "aws", "region": "us-east-1"}},
            }
            create_resp = requests.post(
                PINECONE_CONTROL_URL,
                headers=self._headers(),
                json=create_payload,
                timeout=self.timeout,
            )
            create_resp.raise_for_status()
            self.host = str(create_resp.json()["host"])
            return self.host

        resp.raise_for_status()
        self.host = str(resp.json()["host"])
        return self.host

    def upsert_chunks(self, chunks: list[CodeChunk], batch_size: int = 50) -> int:
        """Upsert embedded CodeChunks into Pinecone and return the count upserted."""
        embedded = [c for c in chunks if c.embedding]
        if not embedded:
            return 0

        host = self._ensure_host(dimension=len(embedded[0].embedding or []))
        total = 0

        for start in range(0, len(embedded), batch_size):
            batch = embedded[start : start + batch_size]
            vectors = [
                {
                    "id": chunk.chunk_id,
                    "values": chunk.embedding,
                    "metadata": {
                        "file_path": chunk.file_path,
                        "start_line": chunk.start_line,
                        "end_line": chunk.end_line,
                        "symbol_name": chunk.symbol_name or "",
                        "content": chunk.content[:3000],
                    },
                }
                for chunk in batch
            ]
            resp = requests.post(
                f"https://{host}/vectors/upsert",
                headers=self._headers(),
                json={"vectors": vectors, "namespace": self.namespace},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            total += len(batch)

        return total

    def query(self, vector: list[float], top_k: int = 5) -> list[dict[str, Any]]:
        """Query Pinecone for the top_k nearest chunks."""
        host = self._ensure_host()
        resp = requests.post(
            f"https://{host}/query",
            headers=self._headers(),
            json={
                "vector": vector,
                "topK": top_k,
                "includeMetadata": True,
                "namespace": self.namespace,
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()

        results: list[dict[str, Any]] = []
        for match in resp.json().get("matches", []):
            meta = match.get("metadata", {})
            results.append(
                {
                    "chunk_id": match["id"],
                    "file_path": meta.get("file_path", ""),
                    "symbol_name": meta.get("symbol_name") or None,
                    "start_line": int(meta.get("start_line", 0)),
                    "end_line": int(meta.get("end_line", 0)),
                    "score": round(float(match.get("score", 0.0)), 4),
                    "content": meta.get("content", ""),
                }
            )
        return results
