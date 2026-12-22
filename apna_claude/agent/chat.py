"""Minimal multi-turn chat agent with LangSmith tracing."""

from typing import Any
import uuid

from langsmith import traceable

from apna_claude.config import load_config
from apna_claude.llm.factory import get_llm

DEFAULT_SYSTEM_PROMPT = (
    "You are apna_claude, a helpful coding assistant. Be concise and accurate."
)


class ChatAgent:
    """Interactive chat agent that maintains conversation history across turns."""

    def __init__(
        self,
        config: dict[str, Any] | None = None,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
        session_id: str | None = None,
    ) -> None:
        self.config = config or load_config()
        self.llm_cfg = self.config["llm"]
        self.client = get_llm(self.config)
        self.session_id = session_id or str(uuid.uuid4())
        self.messages: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt}
        ]

    def chat(self, user_input: str) -> str:
        """Send a user message, record history, and return the assistant reply."""
        return self._chat_turn(
            user_input,
            langsmith_extra={"metadata": {"thread_id": self.session_id}},
        )

    @traceable(name="chat_turn")
    def _chat_turn(self, user_input: str) -> str:
        """Execute a single traced turn against the LLM."""
        self.messages.append({"role": "user", "content": user_input})
        response = self.client.chat.completions.create(
            model=self.llm_cfg["model"],
            temperature=self.llm_cfg.get("temperature", 0.2),
            max_tokens=self.llm_cfg.get("max_tokens", 4096),
            messages=self.messages,
        )
        reply = response.choices[0].message.content or ""
        self.messages.append({"role": "assistant", "content": reply})
        return reply
