"""AST-aware and overlapping-line codebase indexer with identifier tokenization."""

import ast
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
from typing import Any

IGNORED_DIRS = {
    ".git",
    ".apna_claude",
    "__pycache__",
    ".venv",
    "node_modules",
    ".mypy_cache",
    ".pytest_cache",
}
INDEXABLE_EXTENSIONS = {".py", ".md", ".yaml", ".yml", ".toml", ".json", ".txt"}
DEFAULT_INDEX_PATH = Path(".apna_claude") / "index.json"


@dataclass
class CodeChunk:
    """A single indexed slice of a source file."""

    chunk_id: str
    file_path: str
    start_line: int
    end_line: int
    content: str
    tokens: list[str]
    symbol_name: str | None = None
    embedding: list[float] | None = None


def tokenize(text: str) -> list[str]:
    """Split text into lowercase tokens, breaking snake_case and camelCase."""
    expanded = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    return [tok.lower() for tok in re.findall(r"[A-Za-z0-9]+", expanded)]


def _make_chunk(
    rel_path: str,
    lines: list[str],
    start_line: int,
    end_line: int,
    symbol_name: str | None = None,
) -> CodeChunk:
    """Build a CodeChunk from 1-indexed inclusive line bounds."""
    snippet = "\n".join(lines[start_line - 1 : end_line])
    token_source = f"{rel_path} {symbol_name or ''}\n{snippet}"
    return CodeChunk(
        chunk_id=f"{rel_path}:{start_line}-{end_line}",
        file_path=rel_path,
        start_line=start_line,
        end_line=end_line,
        content=snippet,
        tokens=tokenize(token_source),
        symbol_name=symbol_name,
    )


def _chunk_python_ast(file_path: Path, root: Path, text: str) -> list[CodeChunk] | None:
    """Split a Python file by top-level AST definitions, or None on SyntaxError."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None

    lines = text.splitlines()
    rel_path = str(file_path.relative_to(root))
    defs = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and node.end_lineno is not None
    ]
    if not defs:
        return None

    chunks: list[CodeChunk] = []
    if defs[0].lineno > 1:
        header_end = defs[0].lineno - 1
        if any(line.strip() for line in lines[:header_end]):
            chunks.append(_make_chunk(rel_path, lines, 1, header_end, symbol_name="<module>"))

    for node in defs:
        assert node.end_lineno is not None
        chunks.append(
            _make_chunk(rel_path, lines, node.lineno, node.end_lineno, symbol_name=node.name)
        )
    return chunks


def chunk_file(
    file_path: Path,
    root: Path,
    chunk_size: int = 40,
    overlap: int = 10,
) -> list[CodeChunk]:
    """Split a Python file by AST definitions, or fall back to overlapping line chunks."""
    try:
        text = file_path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []

    lines = text.splitlines()
    if not lines:
        return []

    if file_path.suffix.lower() == ".py":
        ast_chunks = _chunk_python_ast(file_path, root, text)
        if ast_chunks is not None:
            return ast_chunks

    rel_path = str(file_path.relative_to(root))
    step = max(1, chunk_size - overlap)
    chunks: list[CodeChunk] = []

    for start_idx in range(0, len(lines), step):
        end_idx = min(len(lines), start_idx + chunk_size)
        chunks.append(_make_chunk(rel_path, lines, start_idx + 1, end_idx))
        if end_idx >= len(lines):
            break

    return chunks


class CodebaseIndexer:
    """Builds and saves a local chunked index for a repository."""

    def __init__(self, chunk_size: int = 40, overlap: int = 10) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def build_index(
        self,
        root: Path | str | None = None,
        output_path: Path | str | None = None,
        embedder: Any | None = None,
    ) -> dict[str, Any]:
        """Scan files under root, chunk them, optionally embed them, and write index JSON."""
        root_path = Path(root or Path.cwd()).resolve()
        out_path = Path(output_path) if output_path else (root_path / DEFAULT_INDEX_PATH)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        chunks: list[CodeChunk] = []
        file_count = 0

        for file_path in sorted(root_path.rglob("*")):
            if not file_path.is_file():
                continue
            if any(part in IGNORED_DIRS for part in file_path.parts):
                continue
            if file_path.suffix.lower() not in INDEXABLE_EXTENSIONS:
                continue

            file_chunks = chunk_file(
                file_path,
                root=root_path,
                chunk_size=self.chunk_size,
                overlap=self.overlap,
            )
            if file_chunks:
                file_count += 1
                chunks.extend(file_chunks)

        embedded_count = 0
        if embedder is not None and chunks:
            vectors = embedder.embed([c.content for c in chunks])
            for chunk, vec in zip(chunks, vectors):
                chunk.embedding = vec
            embedded_count = len(vectors)

        index_data: dict[str, Any] = {
            "root": str(root_path),
            "file_count": file_count,
            "chunk_count": len(chunks),
            "embedded_count": embedded_count,
            "chunks": [asdict(chunk) for chunk in chunks],
        }
        out_path.write_text(json.dumps(index_data, indent=2), encoding="utf-8")
        return {
            "file_count": file_count,
            "chunk_count": len(chunks),
            "embedded_count": embedded_count,
            "index_path": str(out_path),
        }
