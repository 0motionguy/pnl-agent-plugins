from collections.abc import Callable, Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools import pnl_hyperliquid as pnl


def answer(tool: Tool, question: Callable[..., dict[str, Any]], **arguments: Any) -> Generator[ToolInvokeMessage, None, None]:
    """Asks PNL and hands the answer on as JSON. A refusal stops the node with a sentence a person can read."""
    given = {name: value for name, value in arguments.items() if value not in (None, "")}
    key = (tool.runtime.credentials.get("pnl_key") or "").strip() or None
    try:
        data = question(**given, key=key)
    except pnl.PnlError as error:
        raise ValueError(str(error)) from None
    yield tool.create_json_message(data)
