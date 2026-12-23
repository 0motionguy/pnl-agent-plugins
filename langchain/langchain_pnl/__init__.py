"""LangChain tools for named Hyperliquid traders, from PNL (https://pnl.social). Read only."""
from __future__ import annotations

import os
from typing import Any, Callable, Literal

from langchain_core.tools import BaseTool, BaseToolkit, StructuredTool, ToolException
from pydantic import BaseModel, Field, SecretStr

from . import _pnl_hyperliquid as _pnl

__all__ = ["PnlToolkit"]

_NAMES = " A name from a public list is not a statement by that person or company."
_NAME = "The trader's name as a leaderboard shows it, with or without the @."


class _TopTraders(BaseModel):
    window: Literal["24h", "7d", "30d"] = Field("7d", description="Time the ranking covers.")
    limit: int = Field(10, ge=1, le=20, description="How many traders.")


class _LongShort(BaseModel):
    coin: str = Field(description="The coin's Hyperliquid symbol, such as BTC, ETH, SOL, HYPE or xyz:XYZ100.")


class _Trader(BaseModel):
    trader: str = Field(description=_NAME)


class _Compare(BaseModel):
    traders: list[str] = Field(description="2 to 5 traders' names as a leaderboard shows them.", min_length=2, max_length=5)


class _Market(BaseModel):
    window: Literal["7d", "30d"] = Field("7d", description="How many days.")


_TOOLS: list[tuple[str, Callable[..., dict[str, Any]], str, type[BaseModel]]] = [
    ("pnl_hyperliquid_long_short", _pnl.long_short,
     "Named Hyperliquid traders long and short on one coin, largest first, with size, entry, leverage and read time, and the USD split between the two sides." + _NAMES, _LongShort),
    ("pnl_hyperliquid_top_traders", _pnl.top_traders,
     "Named Hyperliquid traders ranked by perps profit or loss over 24 hours, 7 days or 30 days, each with the time it was read." + _NAMES, _TopTraders),
    ("pnl_hyperliquid_trader", _pnl.trader_positions, "One named Hyperliquid trader's open positions and profit or loss." + _NAMES, _Trader),
    ("pnl_hyperliquid_compare", _pnl.compare_traders,
     "2 to 5 named Hyperliquid traders in one table: profit or loss over 24 hours, 7 days and 30 days, and open positions." + _NAMES, _Compare),
    ("pnl_hyperliquid_market", _pnl.market_days, "Hyperliquid's perps volume, open interest and active traders for each finished UTC day.", _Market),
]


class PnlToolkit(BaseToolkit):
    """Five read-only tools. No key is needed; `pnl_key` or the variable PNL_KEY raises the limits."""

    pnl_key: SecretStr | None = Field(default_factory=lambda: SecretStr(os.environ["PNL_KEY"]) if os.environ.get("PNL_KEY") else None)

    def get_tools(self) -> list[BaseTool]:
        key = self.pnl_key.get_secret_value() if self.pnl_key else None

        def bound(function: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
            def run(**arguments: Any) -> dict[str, Any]:
                try:
                    return function(**arguments, key=key)
                except _pnl.PnlError as error:
                    raise ToolException(str(error)) from None
            return run

        return [StructuredTool.from_function(func=bound(function), name=name, description=text, args_schema=schema, handle_tool_error=True)
                for name, function, text, schema in _TOOLS]
