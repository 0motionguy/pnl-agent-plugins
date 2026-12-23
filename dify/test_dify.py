"""python dify/test_dify.py   (needs `pip install -r dify/pnl_hyperliquid/requirements.txt pyyaml`): every tool in the provider file loads through
Dify's own SDK and answers live; a wrong name, a wrong coin and a false key come back as a sentence."""
import importlib
import pathlib
import re
import sys

import yaml

here = pathlib.Path(__file__).parent / "pnl_hyperliquid"
assert (here / "tools/pnl_hyperliquid.py").read_bytes() == (here.parent.parent / "core/pnl_hyperliquid.py").read_bytes(), "copy core/pnl_hyperliquid.py into dify"
sys.path.insert(0, str(here))

from dify_plugin import Tool  # noqa: E402
from dify_plugin.errors.tool import ToolProviderCredentialValidationError  # noqa: E402

ASK = {"long_short": {"coin": "ETH"}, "top_traders": {"window": "24h", "limit": 3.0}, "market_days": {"window": "7d"}}
provider = yaml.safe_load((here / "provider/pnl_hyperliquid.yaml").read_text(encoding="utf-8"))
tools = {}
for path in provider["tools"]:
    spec = yaml.safe_load((here / path).read_text(encoding="utf-8"))
    module = importlib.import_module(spec["extra"]["python"]["source"][:-3].replace("/", "."))
    found = [c for c in vars(module).values() if isinstance(c, type) and issubclass(c, Tool) and c is not Tool]
    assert len(found) == 1, path
    tools[spec["identity"]["name"]] = found[0].from_credentials({"pnl_key": ""})


def ask(name, **parameters):
    [message] = tools[name].invoke(parameters)
    return message.message.json_object


lead = ask("top_traders", **ASK["top_traders"])["traders"]
assert len(lead) == 3
names = [t["trader"] for t in lead[:2]]
assert ask("long_short", coin="ETH")["coin"] == "ETH" and len(ask("market_days", window="7d")["days"]) == 7
assert ask("trader_positions", trader=names[0])["found"] and len(ask("compare_traders", traders=", ".join(names))["traders"]) == 2
for name, wrong, says in [("compare_traders", {"traders": "one"}, "2 to 5"), ("long_short", {"coin": "$$"}, "symbol"), ("trader_positions", {}, "2 to 40")]:
    try:
        ask(name, **wrong)
        raise AssertionError(name)
    except ValueError as error:
        assert says in str(error), error
from provider.pnl_hyperliquid import PnlHyperliquidProvider  # noqa: E402

check = PnlHyperliquidProvider._validate_credentials
check(None, {})
try:
    check(None, {"pnl_key": "pnl_not_a_key"})
    raise AssertionError("a false key was accepted")
except ToolProviderCredentialValidationError as error:
    assert "does not know this key" in str(error) and not re.search("pnl_not", str(error))
print("ok:", len(tools), "tools through dify_plugin")
