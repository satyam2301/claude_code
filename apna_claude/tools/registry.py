"""Tool registry: OpenAI schemas and traced execution dispatcher."""

import json
from typing import Any, Callable

from langsmith import traceable

from apna_claude.context.memory import LongTermMemory
from apna_claude.context.retrievers import BM25Retriever
from apna_claude.safety import check_tool_permission
from apna_claude.tools.file_tools import (
    edit_file,
    list_files,
    read_file,
    search_code,
    write_file,
)
from apna_claude.tools.shell_tools import run_command

def retrieve_context(query: str, top_k: int = 5) -> str:
    """Search the indexed codebase for relevant AST/line code chunks."""
    retriever = BM25Retriever()
    return retriever.format_results(retriever.retrieve(query, top_k=top_k))


def remember_fact(fact: str) -> str:
    """Persist an important project fact or user preference across sessions."""
    return LongTermMemory().add(fact)


TOOL_MAP: dict[str, Callable[..., str]] = {
    "read_file": read_file,
    "write_file": write_file,
    "edit_file": edit_file,
    "list_files": list_files,
    "search_code": search_code,
    "run_command": run_command,
    "retrieve_context": retrieve_context,
    "remember_fact": remember_fact,
}

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file, optionally specifying 1-indexed start_line and end_line.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to read."},
                    "start_line": {"type": "integer", "description": "First line to read (1-indexed)."},
                    "end_line": {"type": "integer", "description": "Last line to read (1-indexed, inclusive)."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create a new file or overwrite an existing file with the given content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to write."},
                    "content": {"type": "string", "description": "Full content to write to the file."},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace a unique target text block in an existing file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file to edit."},
                    "target": {"type": "string", "description": "Exact existing text to replace."},
                    "replacement": {"type": "string", "description": "New text to replace target with."},
                },
                "required": ["path", "target", "replacement"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files and directories under a directory matching a glob pattern.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {"type": "string", "description": "Directory to list (default '.')."},
                    "pattern": {"type": "string", "description": "Glob pattern (default '*')."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_code",
            "description": "Search for a text query across files in a directory or file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Text string to search for."},
                    "path": {"type": "string", "description": "Root path to search (default '.')."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command in the workspace and return exit code, stdout, and stderr.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string", "description": "Shell command to execute."},
                    "timeout": {"type": "integer", "description": "Timeout in seconds (default 30)."},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "retrieve_context",
            "description": "Search the indexed codebase using BM25 to find relevant functions, classes, and files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Natural language or symbol query."},
                    "top_k": {"type": "integer", "description": "Maximum number of chunks to return (default 5)."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remember_fact",
            "description": "Save a persistent project fact or user preference across future sessions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "fact": {"type": "string", "description": "Concise fact or preference to remember."},
                },
                "required": ["fact"],
            },
        },
    },
]


@traceable(run_type="tool", name="execute_tool")
def execute_tool(
    name: str,
    arguments: dict[str, Any] | str,
    confirm_fn: Callable[[str], bool] | None = None,
) -> str:
    """Dispatch a tool call by name with safety checks and parsed arguments."""
    tool_fn = TOOL_MAP.get(name)
    if tool_fn is None:
        return f"Error: Unknown tool '{name}'."

    if isinstance(arguments, str):
        try:
            parsed_args: dict[str, Any] = json.loads(arguments) if arguments.strip() else {}
        except json.JSONDecodeError as exc:
            return f"Error: Invalid JSON arguments for '{name}': {exc}"
    else:
        parsed_args = arguments

    if denial := check_tool_permission(name, parsed_args, confirm_fn=confirm_fn):
        return denial

    try:
        return tool_fn(**parsed_args)
    except TypeError as exc:
        return f"Error: Invalid arguments for '{name}': {exc}"
    except Exception as exc:
        return f"Error executing '{name}': {exc}"
