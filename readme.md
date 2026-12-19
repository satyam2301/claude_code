# Claude Code - Design

Modular architecture and design for an agentic coding assistant.

## Project Structure

```text
claude_code/
├── context/                  # Context layer
│   ├── indexers/             # Build indexes
│   ├── retrievers/           # Query indexes
│   └── memory/               # Short-term and long-term memory
├── agent/                    # Agent reasoning layer
├── llm/                      # LLM provider abstraction
├── tools/                    # Individual tool functions
├── mcp/                      # MCP server integrations
├── skills/                   # Higher-level composed capabilities
├── safety/                   # Safety layer
├── freshness/                # Freshness layer
├── observability/            # Observability layer
└── eval/                     # Evaluation layer
    ├── datasets/             # Shared golden dataset
    ├── retrieval/            # Recall@k, MRR, NDCG, Hit Rate
    ├── context/              # Context precision, context recall
    ├── generation/           # Faithfulness, answer relevancy (RAGAS)
    └── agent/                # Task success rate, step accuracy
```

## Architecture Overview

### 1. Context (`context/`)
Manages how codebases, documents, and conversation state are indexed, retrieved, and remembered.
- **`indexers/`**: Build and update searchable indexes over source files and artifacts.
- **`retrievers/`**: Query indexes to fetch relevant context snippets.
- **`memory/`**: Short-term (session/working) and long-term (persistent) memory management.

### 2. Agent (`agent/`)
Core agent reasoning loop, planning, tool orchestration, and execution control.

### 3. LLM Abstraction (`llm/`)
Unified interface over LLM providers so models can be swapped or configured independently of agent logic.

### 4. Capabilities (`tools/`, `mcp/`, `skills/`)
- **`tools/`**: Individual, atomic tool functions exposed to the agent.
- **`mcp/`**: Model Context Protocol (MCP) server integrations for external tools and data sources.
- **`skills/`**: Higher-level composed capabilities built on top of tools, prompts, and workflows.

### 5. Cross-Cutting Concerns (`safety/`, `freshness/`, `observability/`)
- **`safety/`**: Guardrails, permission checks, sandboxing, and policy enforcement.
- **`freshness/`**: Ensures indexes, cached context, and external knowledge stay up to date.
- **`observability/`**: Logging, tracing, metrics, and debugging visibility across agent runs.

### 6. Evaluation (`eval/`)
End-to-end benchmarking and quality measurement across every stage of the pipeline:
- **`datasets/`**: Shared golden datasets for reproducible evaluation.
- **`retrieval/`**: Retrieval metrics (`Recall@k`, `MRR`, `NDCG`, `Hit Rate`).
- **`context/`**: Context quality metrics (`Context precision`, `Context recall`).
- **`generation/`**: Generation quality metrics (`Faithfulness`, `Answer relevancy` via RAGAS).
- **`agent/`**: End-to-end agent metrics (`Task success rate`, `Step accuracy`).

## Status

This repository is currently in the design phase. Modules will be built out incrementally following the structure above.
