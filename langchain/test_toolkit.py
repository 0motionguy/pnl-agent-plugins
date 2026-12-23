"""python langchain/test_toolkit.py [--live]   (needs the package installed: pip install ./langchain)"""
import pathlib
import sys

here = pathlib.Path(__file__).parent
assert (here / "langchain_pnl/_pnl_hyperliquid.py").read_bytes() == (here.parent / "core/pnl_hyperliquid.py").read_bytes(), "copy core/pnl_hyperliquid.py into langchain/langchain_pnl"

from langchain_core.tools import BaseTool  # noqa: E402
from langchain_core.utils.function_calling import convert_to_openai_tool  # noqa: E402
from langchain_pnl import PnlToolkit  # noqa: E402

toolkit = PnlToolkit(pnl_key="pnl_secret_for_the_test")
assert "secret_for" not in repr(toolkit), "the key must not show"
tools = {t.name: t for t in PnlToolkit().get_tools()}
assert len(tools) == 5 and all(isinstance(t, BaseTool) and t.description for t in tools.values())
schema = convert_to_openai_tool(tools["pnl_hyperliquid_compare"])["function"]["parameters"]
assert schema["required"] == ["traders"] and schema["properties"]["traders"]["maxItems"] == 5
assert "Hyperliquid symbol" in tools["pnl_hyperliquid_long_short"].invoke({"coin": "!"}), "a refusal reaches the model as a sentence"
print("offline: ok,", ", ".join(tools))

if "--live" in sys.argv:
    top = tools["pnl_hyperliquid_top_traders"].invoke({"limit": 2})["traders"]
    book = tools["pnl_hyperliquid_long_short"].invoke({"coin": "SOL"})
    assert len(top) == 2 and book["long"] and book["short"], (top, book)
    print("live: ok", book["read_at"], "largest SOL short:", book["short"][0]["trader"])
