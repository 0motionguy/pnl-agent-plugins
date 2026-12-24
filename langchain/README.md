# langchain-pnl

LangChain tools for named Hyperliquid traders: ask who is long Bitcoin right now and who is short, and get the traders by name. Read only, no key needed.

The package is not on PyPI yet. Install it from this repository:

```sh
pip install "git+https://github.com/0motionguy/pnl-agent-plugins#subdirectory=langchain"
```

```python
from langchain_pnl import PnlToolkit

tools = {tool.name: tool for tool in PnlToolkit().get_tools()}
book = tools["pnl_hyperliquid_long_short"].invoke({"coin": "BTC"})
print(book["read_at"], book["short"][0])
```

In an agent:

```python
from langchain.agents import create_agent
from langchain_pnl import PnlToolkit

agent = create_agent("openai:gpt-6-luna", tools=PnlToolkit().get_tools())
agent.invoke({"messages": [("user", "Who is long ETH on Hyperliquid right now, and who is short?")]})
```

| Tool | Answers |
| --- | --- |
| `pnl_hyperliquid_long_short` | named traders long and short on one coin, largest first, and the split in USD |
| `pnl_hyperliquid_top_traders` | named traders by perps profit or loss over 24h, 7d or 30d |
| `pnl_hyperliquid_trader` | one trader's open positions and record |
| `pnl_hyperliquid_compare` | 2 to 5 traders in one table |
| `pnl_hyperliquid_market` | Hyperliquid's volume, open interest and active traders by UTC day |

## Good to know

- Data comes from PNL's hosted server at `https://pnl.meme/v1/mcp` over HTTPS, and from no other host. Without a key: 30 requests a minute for each network address, on a
  daily allowance that callers without a key share. A long or short question usually takes one or two of them for BTC, ETH, SOL or HYPE; a coin with fewer than 8 named traders on one side is read to the end.
- One name can stand on several accounts. In a long or short list each account is its own row, and the note says so. Asked for one trader or a comparison, the plugin takes, among the accounts with the same X name, one that holds a position before an empty one, then a ranked one, then the one with the larger 7-day result, and says that several accounts carry the name.
- A free key gives 500 calls a day of your own: https://pnl.social/dashboard. Pass it as `PnlToolkit(pnl_key=...)` or set `PNL_KEY`.
- PNL covers only accounts it can name, so this is not every account on Hyperliquid. Profit and loss is perps only and includes open positions.
- `name_source` beside each trader says where the name comes from: `trader` (the trader's own profile on the venue, an app or a web3 name), `public list` or `unconfirmed`. A name from a public list is not a statement by that person or company.
- Wallet addresses and liquidation prices in PNL's reply are dropped. Nothing is traded or signed. This is data, not financial advice.

Made by the [PNL](https://pnl.social) team, MIT licensed. PNL's server is closed source: [terms](https://pnl.social/terms), [privacy](https://pnl.social/privacy). Questions: hello@pnl.social.
