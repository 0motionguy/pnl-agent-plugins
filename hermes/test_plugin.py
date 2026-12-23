"""python hermes/test_plugin.py [--live]: the plugin registers what plugin.yaml declares, and answers through its handlers."""
import importlib.util
import json
import pathlib
import re
import sys

here = pathlib.Path(__file__).parent / "pnl-hyperliquid"
core = here.parent.parent / "core" / "pnl_hyperliquid.py"
assert (here / "pnl_hyperliquid.py").read_bytes() == core.read_bytes(), "copy core/pnl_hyperliquid.py into hermes/pnl-hyperliquid"

spec = importlib.util.spec_from_file_location("pnl_plugin", here / "__init__.py", submodule_search_locations=[str(here)])
plugin = importlib.util.module_from_spec(spec)
sys.modules["pnl_plugin"] = plugin
spec.loader.exec_module(plugin)

tools = {}


class Context:
    def register_tool(self, name, toolset, schema, handler):
        assert schema["name"] == name and set(schema["parameters"]["required"]) <= set(schema["parameters"]["properties"])
        tools[name] = handler


plugin.register(Context())
declared = re.findall(r"^  - (pnl_\w+)$", (here / "plugin.yaml").read_text(encoding="utf-8"), re.M)
assert list(tools) == declared, (list(tools), declared)
assert "Hyperliquid symbol" in json.loads(tools["pnl_hyperliquid_long_short"]({"coin": "!"}))["error"]
assert "needs: coin" in json.loads(tools["pnl_hyperliquid_long_short"]({}))["error"]
print("offline: ok,", len(tools), "tools")

if "--live" in sys.argv:
    answer = json.loads(tools["pnl_hyperliquid_long_short"]({"coin": "BTC", "unknown": 1}, task_id="t"))
    assert answer.get("long") and answer.get("short"), answer
    print("live: ok", answer["read_at"], "largest short:", answer["short"][0]["trader"])
