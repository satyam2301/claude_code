"""Claude-Code-inspired Rich terminal UI for apna_claude."""

import json
from pathlib import Path
from typing import Any

from rich import box
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.status import Status
from rich.text import Text

ACCENT = "#d97757"

_TOOL_DISPLAY = {
    "read_file": ("Read", "path"),
    "write_file": ("Write", "path"),
    "edit_file": ("Edit", "path"),
    "list_files": ("List", "directory"),
    "search_code": ("Search", "query"),
    "retrieve_context": ("Retrieve", "query"),
    "remember_fact": ("Remember", "fact"),
    "run_command": ("Bash", "command"),
}


class TerminalUI:
    """Styled terminal interface using Rich panels, spinners, and prompts."""

    def __init__(self) -> None:
        self.console = Console()
        self._status: Status | None = None

    def render_banner(
        self,
        provider: str,
        model: str,
        thread_id: str,
        workspace: Path | None = None,
    ) -> None:
        """Display the startup welcome banner."""
        ws = str(workspace or Path.cwd())
        body = Text()
        body.append("✻ apna_claude", style=f"bold {ACCENT}")
        body.append("  v0.1.0\n", style="dim")
        body.append("  Model:     ", style="dim")
        body.append(f"{provider}:{model}\n", style="bold white")
        body.append("  Workspace: ", style="dim")
        body.append(f"{ws}\n", style="white")
        body.append("  Thread:    ", style="dim")
        body.append(f"{thread_id[:8]}\n", style="cyan")
        body.append("  Commands:  ", style="dim")
        body.append("/help  /init  /memory  /clear  /model  exit", style="dim italic")

        self.console.print(
            Panel(
                body,
                box=box.ROUNDED,
                border_style=ACCENT,
                padding=(0, 2),
            )
        )
        self.console.print()

    def start_thinking(self, message: str = "Thinking...") -> None:
        """Start the animated thinking spinner."""
        if self._status is None:
            self._status = self.console.status(
                f"[{ACCENT}]{message}[/{ACCENT}]",
                spinner="dots",
            )
            self._status.start()

    def stop_thinking(self) -> None:
        """Stop the thinking spinner if currently active."""
        if self._status is not None:
            self._status.stop()
            self._status = None

    def log_tool_call(self, name: str, arguments: str) -> None:
        """Render a concise Claude-Code-style tool invocation line."""
        label, key = _TOOL_DISPLAY.get(name, (name, ""))
        preview = self._extract_preview(arguments, key)
        self.console.print(f"  [bold {ACCENT}]⏺[/bold {ACCENT}] [bold]{label}[/bold][dim]({preview})[/dim]")

    def confirm_action(self, summary: str) -> bool:
        """Pause the spinner, show an approval panel, and ask [y/N]."""
        was_thinking = self._status is not None
        self.stop_thinking()

        self.console.print(
            Panel(
                Text(summary, style="white"),
                title="[bold yellow]Permission Required[/bold yellow]",
                title_align="left",
                box=box.ROUNDED,
                border_style="yellow",
                padding=(0, 1),
            )
        )
        answer = (
            self.console.input("[bold yellow]  Allow? [y/N]: [/bold yellow]")
            .strip()
            .lower()
        )
        allowed = answer in {"y", "yes"}
        if not allowed:
            self.console.print("  [red]✗ Denied[/red]")

        if was_thinking:
            self.start_thinking()
        return allowed

    def render_reply(self, reply: str) -> None:
        """Stop spinner and render the assistant's markdown response."""
        self.stop_thinking()
        self.console.print(f"[bold {ACCENT}]⏺[/bold {ACCENT}] ", end="")
        self.console.print(Markdown(reply))
        self.console.print()

    def render_help(self) -> None:
        """Display available slash commands."""
        self.console.print(
            Panel(
                "/help    Show this help\n"
                "/init    Initialize CLAUDE.md and .apna_claude/ in this project\n"
                "/clear   Reset conversation history and start a new thread\n"
                "/model   Show active LLM provider and model\n"
                "/memory  Show persisted project memory facts\n"
                "exit     Quit apna_claude",
                title="[bold]Commands[/bold]",
                title_align="left",
                box=box.ROUNDED,
                border_style="dim",
                padding=(0, 1),
            )
        )
        self.console.print()

    def prompt_user(self) -> str:
        """Prompt for the next user message."""
        return self.console.input(f"[bold {ACCENT}]❯[/bold {ACCENT}] ").strip()

    @staticmethod
    def _extract_preview(arguments: str, key: str) -> str:
        """Extract a short argument preview from JSON tool arguments."""
        try:
            parsed: dict[str, Any] = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError:
            return arguments[:60]

        val = parsed.get(key) if key else None
        text = str(val) if val is not None else json.dumps(parsed)
        return text if len(text) <= 60 else text[:57] + "..."
