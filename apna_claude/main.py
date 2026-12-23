"""Entry point for apna_claude."""

from rich.console import Console
from rich.markdown import Markdown

from apna_claude.agent import ChatAgent
from apna_claude.config import load_config


def run() -> None:
    """Run the interactive CLI chat loop."""
    console = Console()
    config = load_config()
    llm_cfg = config.get("llm", {})

    if not llm_cfg.get("api_key"):
        env_var = llm_cfg.get("api_key_env", "GROQ_API_KEY")
        console.print(f"[red]Missing API key.[/red] Add {env_var} to your .env file.")
        return

    def log_tool_call(name: str, arguments: str) -> None:
        console.print(f"[dim]  ↳ {name}({arguments})[/dim]")

    def confirm_action(summary: str) -> bool:
        answer = console.input(f"[yellow]  Allow {summary}? [y/N]: [/yellow]").strip().lower()
        return answer in {"y", "yes"}

    agent = ChatAgent(config=config, on_tool_call=log_tool_call, confirm_fn=confirm_action)
    console.print(
        f"[bold green]apna_claude[/bold green] "
        f"({llm_cfg.get('provider')}:{llm_cfg.get('model')}, "
        f"thread={agent.session_id[:8]}) — "
        f"type [bold]exit[/bold] or [bold]quit[/bold] to stop.\n"
    )

    while True:
        try:
            user_input = console.input("[bold cyan]You:[/bold cyan] ").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            console.print("Goodbye!")
            break

        reply = agent.chat(user_input)
        console.print("[bold magenta]Assistant:[/bold magenta]")
        console.print(Markdown(reply))
        console.print()


if __name__ == "__main__":
    run()
