"""BM25 keyword/symbol retriever over the local codebase index."""

from collections import Counter
import json
import math
from pathlib import Path
from typing import Any

from apna_claude.context.indexers.code_indexer import (
    DEFAULT_INDEX_PATH,
    CodebaseIndexer,
    tokenize,
)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class BM25Retriever:
    """Ranks AST/line code chunks using Okapi BM25 (plus optional cosine similarity)."""

    def __init__(
        self,
        root: Path | str | None = None,
        index_path: Path | str | None = None,
        k1: float = 1.5,
        b: float = 0.75,
        embedder: Any | None = None,
    ) -> None:
        self.root = Path(root or Path.cwd()).resolve()
        self.index_path = (
            Path(index_path) if index_path else (self.root / DEFAULT_INDEX_PATH)
        )
        self.k1 = k1
        self.b = b
        self.embedder = embedder
        self._chunks: list[dict[str, Any]] = []
        self._doc_freqs: Counter[str] = Counter()
        self._avg_len: float = 0.0
        self._load_or_build()

    def _load_or_build(self) -> None:
        """Load index.json if present, otherwise build it first."""
        if not self.index_path.exists():
            CodebaseIndexer().build_index(root=self.root, output_path=self.index_path)

        data = json.loads(self.index_path.read_text(encoding="utf-8"))
        self._chunks = data.get("chunks", [])
        self._doc_freqs = Counter()
        total_len = 0

        for chunk in self._chunks:
            tokens = chunk.get("tokens", [])
            total_len += len(tokens)
            for term in set(tokens):
                self._doc_freqs[term] += 1

        self._avg_len = (total_len / len(self._chunks)) if self._chunks else 0.0

    def reload(self) -> None:
        """Rebuild or reload the index from disk."""
        self._load_or_build()

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Return the top_k highest-scoring chunks for a query."""
        query_terms = tokenize(query)
        if (not query_terms and self.embedder is None) or not self._chunks:
            return []

        query_vec: list[float] | None = None
        if self.embedder is not None and any(c.get("embedding") for c in self._chunks):
            query_vec = self.embedder.embed([query])[0]

        n_docs = len(self._chunks)
        scored: list[tuple[float, dict[str, Any]]] = []

        for chunk in self._chunks:
            tokens = chunk.get("tokens", [])
            doc_len = len(tokens)
            bm25_score = 0.0

            if doc_len > 0 and query_terms:
                tf_map = Counter(tokens)
                for term in query_terms:
                    df = self._doc_freqs.get(term, 0)
                    if df == 0:
                        continue
                    idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                    tf = tf_map[term]
                    denom = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self._avg_len))
                    bm25_score += idf * ((tf * (self.k1 + 1.0)) / denom)

            vec_score = 0.0
            if query_vec is not None and chunk.get("embedding"):
                vec_score = max(0.0, _cosine_similarity(query_vec, chunk["embedding"]))

            score = bm25_score + (5.0 * vec_score if query_vec is not None else 0.0)
            if score > 0.0:
                scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "chunk_id": chunk["chunk_id"],
                "file_path": chunk["file_path"],
                "symbol_name": chunk.get("symbol_name"),
                "start_line": chunk["start_line"],
                "end_line": chunk["end_line"],
                "score": round(score, 4),
                "content": chunk["content"],
            }
            for score, chunk in scored[:top_k]
        ]

    @staticmethod
    def format_results(results: list[dict[str, Any]]) -> str:
        """Format retrieved chunks into a readable string for the LLM."""
        if not results:
            return "No relevant code chunks found."

        blocks: list[str] = []
        for idx, item in enumerate(results, start=1):
            sym = f" ({item['symbol_name']})" if item.get("symbol_name") else ""
            header = f"[{idx}] {item['file_path']}:{item['start_line']}-{item['end_line']}{sym} [score={item['score']}]"
            blocks.append(f"{header}\n{item['content']}")
        return "\n\n".join(blocks)
