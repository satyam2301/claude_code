# apna_claude — Step-by-Step Roadmap

Sequential build plan aligned with the modular architecture in [readme.md](./readme.md).

---

## Completed

- [x] **Step 0: Foundation & Configuration**
  - Project packaging and dependencies ([pyproject.toml](./pyproject.toml))
  - YAML + `.env` configuration loader ([apna_claude/config/config.yaml](./apna_claude/config/config.yaml), [apna_claude/config/loader.py](./apna_claude/config/loader.py))
  - Structured logging ([apna_claude/observability/logger.py](./apna_claude/observability/logger.py))

- [x] **Step 1: LLM Provider Abstraction & LangSmith Tracing**
  - OpenAI-compatible client factory supporting Groq and OpenAI ([apna_claude/llm/factory.py](./apna_claude/llm/factory.py))
  - LangSmith tracing via `wrap_openai` and project routing (`claude-code-local`)

- [x] **Step 2: Interactive Multi-Turn CLI Chat Loop**
  - `ChatAgent` with conversation history and `@traceable` per-turn tracing ([apna_claude/agent/chat.py](./apna_claude/agent/chat.py))
  - Per-session `thread_id` so multi-turn conversations appear sequentially in LangSmith **Threads**
  - `rich`-formatted interactive terminal loop ([apna_claude/main.py](./apna_claude/main.py))

---

## Next Steps

- [x] **Step 3: Core File & Shell Tools (`apna_claude/tools/`)**
  - Implement atomic coding tools: `read_file`, `write_file`, `edit_file`, `list_files`, `search_code` (grep), and `run_command`
  - Define JSON schemas so the LLM can invoke tools via function calling

- [x] **Step 4: Agent Tool-Calling Loop (`apna_claude/agent/`)**
  - Upgrade `ChatAgent` into a multi-step tool-use loop (model → tool call → tool result → model)
  - Enforce `agent.max_steps` from `config.yaml` and trace tool executions as nested spans in LangSmith

- [ ] **Step 5: Safety & Permission Layer (`apna_claude/safety/`)**
  - Restrict file operations to the active workspace root
  - Add interactive user confirmation before running shell commands or overwriting/deleting files

- [ ] **Step 6: Context, Indexing & Memory (`apna_claude/context/`)**
  - **`indexers/`**: Chunk and index repository files into ChromaDB (`chromadb`)
  - **`retrievers/`**: Semantic + keyword search to inject relevant codebase snippets into prompts
  - **`memory/`**: Short-term session compaction and long-term project memory

- [ ] **Step 7: Index Freshness (`apna_claude/freshness/`)**
  - Track file hashes / timestamps to re-index only changed files instead of rebuilding the whole index

- [ ] **Step 8: MCP & Composable Skills (`apna_claude/mcp/`, `apna_claude/skills/`)**
  - Integrate Model Context Protocol (MCP) clients for external tools and data sources
  - Add reusable, higher-level skill workflows (e.g., code review, test generation, debugging)

- [ ] **Step 9: Evaluation & Benchmarking (`apna_claude/eval/`)**
  - **`datasets/`**: Build a golden dataset of coding tasks and expected outcomes
  - **`retrieval/`**: Measure `Recall@k`, `MRR`, `NDCG`, `Hit Rate`
  - **`context/` & `generation/`**: Measure context precision/recall, faithfulness, and answer relevancy
  - **`agent/`**: Track end-to-end task success rate and step accuracy
