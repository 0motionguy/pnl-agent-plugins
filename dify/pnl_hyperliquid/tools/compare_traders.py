from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from tools import base
from tools import pnl_hyperliquid as pnl


class CompareTradersTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        names = [name.strip() for name in str(tool_parameters.get("traders") or "").split(",") if name.strip()]
        yield from base.answer(self, pnl.compare_traders, traders=names)
