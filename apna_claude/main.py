"""Entry point for apna_claude."""

import argparse
import os
from pathlib import Path

from apna_claude.agent import ChatAgent
from apna_claude.config import load_config
from apna_claude.project import init_project
from apna_claude.ui import TerminalUI


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="apna-claude",
        description="Interactive AI coding assistant for any project directory.",
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="Optional 'init' subcommand or target project directory.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=None,
        help="Optional project directory when using 'init'.",
    )
    return parser.parse_args(argv)


def _print_init_result(ui: TerminalUI, result: dict[str, object]) -> None:
    claude_status = "created" if result["claude_md_created"] else "already exists"
    state_status = "created" if result["state_dir_created"] else "already exists"
    ui.console.print(f"[green]Initialized apna_claude[/green] in [bold]{result['workspace']}[/bold]")
    ui.console.print(f"  • CLAUDE.md ({claude_status})")
    ui.console.print(f"  • .apna_claude/ ({state_status})\n")


def run(argv: list[str] | None = None) -> None:
    """Run the interactive CLI chat loop or initialize a project workspace."""
    args = _parse_args(argv)
    ui = TerminalUI()

    if args.target == "init":
        target_dir = Path(args.path).expanduser().resolve() if args.path else Path.cwd()
        if not target_dir.is_dir():
            ui.console.print(f"[red]Directory not found:[/red] {target_dir}")
            return
        _print_init_result(ui, init_project(target_dir))
        return

    if args.target is not None:
        target_dir = Path(args.target).expanduser().resolve()
        if not target_dir.is_dir():
            ui.console.print(f"[red]Directory not found:[/red] {args.target}")
            return
        os.chdir(target_dir)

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
        if cmd == "/init":
            _print_init_result(ui, init_project())
            agent = ChatAgent(
                config=config,
                on_tool_call=ui.log_tool_call,
                confirm_fn=ui.confirm_action,
            )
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
