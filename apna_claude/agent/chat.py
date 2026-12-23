"""Multi-turn tool-calling chat agent with LangSmith tracing."""

from typing import Any, Callable
import uuid

from langsmith import traceable

from apna_claude.config import load_config
from apna_claude.context.memory import LongTermMemory, trim_messages
from apna_claude.llm.factory import get_llm
from apna_claude.project import load_claude_md
from apna_claude.tools import TOOL_SCHEMAS, execute_tool

DEFAULT_SYSTEM_PROMPT = (
    "You are apna_claude, a helpful coding assistant with access to file, "
    "search, and shell tools. Use tools to inspect the codebase before "
    "answering questions about it. Be concise and accurate."
)


class ChatAgent:
    """Interactive agent that maintains history and executes tool-calling loops."""

    def __init__(
        self,
        config: dict[str, Any] | None = None,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
        session_id: str | None = None,
        on_tool_call: Callable[[str, str], None] | None = None,
        confirm_fn: Callable[[str], bool] | None = None,
    ) -> None:
        self.config = config or load_config()
        self.llm_cfg = self.config["llm"]
        self.max_steps: int = self.config.get("agent", {}).get("max_steps", 15)
        self.client = get_llm(self.config)
        self.session_id = session_id or str(uuid.uuid4())
        self.on_tool_call = on_tool_call
        self.confirm_fn = confirm_fn
        self.memory = LongTermMemory()
        full_prompt = system_prompt + load_claude_md() + self.memory.format_for_prompt()
        self.messages: list[dict[str, Any]] = [
            {"role": "system", "content": full_prompt}
        ]

    def chat(self, user_input: str) -> str:
        """Send a user message, run the tool loop, and return the final reply."""
        return self._chat_turn(
            user_input,
            langsmith_extra={"metadata": {"thread_id": self.session_id}},
        )

    @traceable(name="chat_turn")
    def _chat_turn(self, user_input: str) -> str:
        """Execute a single traced turn with up to max_steps tool iterations."""
        self.messages.append({"role": "user", "content": user_input})

        for _ in range(self.max_steps):
            self.messages = trim_messages(self.messages)
            response = self.client.chat.completions.create(
                model=self.llm_cfg["model"],
                temperature=self.llm_cfg.get("temperature", 0.2),
                max_tokens=self.llm_cfg.get("max_tokens", 4096),
                messages=self.messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
            )
            msg = response.choices[0].message

            if not msg.tool_calls:
                reply = msg.content or ""
                self.messages.append({"role": "assistant", "content": reply})
                return reply

            self.messages.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
                }
            )
            for tc in msg.tool_calls:
                if self.on_tool_call:
                    self.on_tool_call(tc.function.name, tc.function.arguments)
                result = execute_tool(
                    tc.function.name,
                    tc.function.arguments,
                    confirm_fn=self.confirm_fn,
                )
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    }
                )

        return f"Stopped after reaching max_steps ({self.max_steps}) without a final response."
