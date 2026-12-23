"""Short-term session message trimming to stay within context limits."""

from typing import Any


def trim_messages(
    messages: list[dict[str, Any]],
    max_messages: int = 24,
) -> list[dict[str, Any]]:
    """Keep the system message plus the most recent messages without orphaned tool calls."""
    if len(messages) <= max_messages:
        return messages

    system_msg = messages[0] if messages and messages[0].get("role") == "system" else None
    keep_count = max_messages - (1 if system_msg else 0)
    tail = messages[-keep_count:] if keep_count > 0 else []

    # Avoid starting the retained window on an orphaned tool result or assistant tool_calls.
    while tail and tail[0].get("role") != "user":
        tail = tail[1:]

    return ([system_msg] if system_msg else []) + tail
