"""PNL Hyperliquid Traders for Hermes Agent: five read-only tools over PNL's public data server."""
from __future__ import annotations

import json
from typing import Any

if __package__:
    from . import pnl_hyperliquid as pnl
else:
    import pnl_hyperliquid as pnl

_NAME = {"type": "string", "description": "The trader's name as a leaderboard shows it, with or without the @."}
_WINDOW = {"type": "string", "enum": ["24h", "7d", "30d"], "description": "Time the ranking covers. 7d if left out."}

_NAMES = " A name from a public list is not a statement by that person or company."

# tool name: (function, description, properties, required)
TOOLS: dict[str, tuple[Any, str, dict[str, Any], list[str]]] = {
    "pnl_hyperliquid_top_traders": (
        pnl.top_traders, "Named Hyperliquid traders ranked by perps profit or loss over 24 hours, 7 days or 30 days, each with the time it was read." + _NAMES,
        {"window": _WINDOW, "limit": {"type": "integer", "minimum": 1, "maximum": 20, "description": "How many traders. 10 if left out."}}, []),
    "pnl_hyperliquid_long_short": (
        pnl.long_short, "Named Hyperliquid traders long and short on one coin, largest first, with size, entry, leverage and read time, and the split between the two sides." + _NAMES,
        {"coin": {"type": "string", "description": "The coin's Hyperliquid symbol, such as BTC, ETH, SOL, HYPE or xyz:XYZ100."}}, ["coin"]),
    "pnl_hyperliquid_trader": (
        pnl.trader_positions, "One named Hyperliquid trader's open positions and profit or loss." + _NAMES, {"trader": _NAME}, ["trader"]),
    "pnl_hyperliquid_compare": (
        pnl.compare_traders, "2 to 5 named Hyperliquid traders in one table: profit or loss over 24 hours, 7 days and 30 days, and open positions." + _NAMES,
        {"traders": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 5, "description": "Names as a leaderboard shows them."}}, ["traders"]),
    "pnl_hyperliquid_market": (
        pnl.market_days, "Hyperliquid's perps volume, open interest and active traders for each finished UTC day.",
        {"window": {"type": "string", "enum": ["7d", "30d"], "description": "How many days. 7d if left out."}}, []),
}


def _handler(function: Any, allowed: dict[str, Any]) -> Any:
    def run(args: dict[str, Any] | None = None, **_: Any) -> str:
        given = {k: v for k, v in (args or {}).items() if k in allowed and v is not None}
        try:
            return json.dumps(function(**given), ensure_ascii=False)
        except pnl.PnlError as error:
            return json.dumps({"error": str(error)})
        except TypeError:
            return json.dumps({"error": f"This tool needs: {', '.join(allowed)}."})
    return run


def register(ctx: Any) -> None:
    for name, (function, description, properties, required) in TOOLS.items():
        schema = {"name": name, "description": description, "parameters": {"type": "object", "properties": properties, "required": required}}
        ctx.register_tool(name=name, toolset="pnl_hyperliquid", schema=schema, handler=_handler(function, properties))
