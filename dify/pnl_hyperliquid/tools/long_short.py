from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools import base
from tools import pnl_hyperliquid as pnl


class LongShortTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from base.answer(self, pnl.long_short, coin=tool_parameters.get("coin") or "BTC")
