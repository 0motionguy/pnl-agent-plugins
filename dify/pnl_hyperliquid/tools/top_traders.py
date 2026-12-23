from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools import base
from tools import pnl_hyperliquid as pnl


class TopTradersTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        limit = tool_parameters.get("limit")
        yield from base.answer(self, pnl.top_traders, window=tool_parameters.get("window"), limit=None if limit is None else int(limit))
