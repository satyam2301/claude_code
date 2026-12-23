"""Entry point for apna_claude."""

from apna_claude.agent import ChatAgent
from apna_claude.config import load_config
from apna_claude.ui import TerminalUI


def run() -> None:
    """Run the interactive CLI chat loop."""
    ui = TerminalUI()
    config = load_config()
    llm_cfg = config.get("llm", {})

    if not llm_cfg.get("api_key"):
        env_var = llm_cfg.get("api_key_env", "GROQ_API_KEY")
        ui.console.print(f"[red]Missing API key.[/red] Add {env_var} to your .env file.")
        return

    agent = ChatAgent(
        config=config,
        on_tool_call=ui.log_tool_call,
        confirm_fn=ui.confirm_action,
    )
    ui.render_banner(
        provider=str(llm_cfg.get("provider", "")),
        model=str(llm_cfg.get("model", "")),
        thread_id=agent.session_id,
    )

    while True:
        try:
            user_input = ui.prompt_user()
        except (KeyboardInterrupt, EOFError):
            ui.console.print("\n[dim]Goodbye![/dim]")
            break

        if not user_input:
            continue

        cmd = user_input.lower()
        if cmd in {"exit", "quit"}:
            ui.console.print("[dim]Goodbye![/dim]")
            break
        if cmd == "/help":
            ui.render_help()
            continue
        if cmd == "/model":
            ui.console.print(f"[dim]Active model: {llm_cfg.get('provider')}:{llm_cfg.get('model')}[/dim]\n")
            continue
        if cmd == "/memory":
            facts = agent.memory.list_all()
            if facts:
                for fact in facts:
                    ui.console.print(f"  • {fact}")
            else:
                ui.console.print("[dim]No long-term memory facts saved yet.[/dim]")
            ui.console.print()
            continue
        if cmd == "/clear":
            agent = ChatAgent(
                config=config,
                on_tool_call=ui.log_tool_call,
                confirm_fn=ui.confirm_action,
            )
            ui.console.print(f"[dim]Cleared history. New thread: {agent.session_id[:8]}[/dim]\n")
            continue

        ui.start_thinking()
        try:
            reply = agent.chat(user_input)
        finally:
            ui.stop_thinking()

        ui.render_reply(reply)


if __name__ == "__main__":
    run()
