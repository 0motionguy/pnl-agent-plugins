# PNL agent plugins

Small, read-only plugins that let an agent ask who is long and who is short on Hyperliquid, by name.

| For | Folder | What you get |
| --- | --- | --- |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | [`hermes/pnl-hyperliquid`](hermes/pnl-hyperliquid) | five tools, no key |
| [Dify](https://github.com/langgenius/dify) | [`dify/pnl_hyperliquid`](dify/pnl_hyperliquid) | the same five tools for agents and workflows, optional key |
| [LangChain](https://github.com/langchain-ai/langchain) | [`langchain`](langchain) | `PnlToolkit` with the same five tools, optional key |
| Any Python program | [`core/pnl_hyperliquid.py`](core/pnl_hyperliquid.py) | one file, standard library only |

For Claude Code, Codex, Cursor, Gemini CLI and other tools that speak MCP, use the [PNL trader kit](https://github.com/0motionguy/pnl-trader-kit) instead.

## One file, five questions

```python
from pnl_hyperliquid import long_short, top_traders

book = long_short("BTC")
print(book["read_at"], "long", book["long_usd"], "short", book["short_usd"])
for trader in book["short"][:3]:
    print(trader["trader"], trader["size_usd"], trader["leverage"], trader["read_at"])
```

| Function | Answers |
| --- | --- |
| `long_short(coin)` | named traders long and short on one coin, largest first, and the split in USD |
| `top_traders(window, limit)` | named traders ranked by perps profit or loss over 24h, 7d or 30d |
| `trader_positions(trader)` | one trader's open positions and record |
| `compare_traders([a, b])` | 2 to 5 traders in one table |
| `market_days(window)` | Hyperliquid's volume, open interest and active traders by UTC day |

## Good to know

- The data comes from PNL's hosted server at `https://pnl.meme/v1/mcp`. Without a key: 30 requests a minute for each network address, on a daily allowance
  that callers without a key share. A free key gives 500 calls a day of your own: https://pnl.social/dashboard
- PNL's server answers with the largest position first, so `long_short` stops when it has 8 traders a side: usually one or two calls for BTC, ETH, SOL or HYPE.
  A coin with fewer named traders on one side is read to the end.
- One name can stand on several accounts. In a long or short list each account is its own row, and the note says so. Asked for one trader or a comparison, the plugin takes, among the accounts with the same X name, one that holds a position before an empty one, then a ranked one, then the one with the larger 7-day result, and says that several accounts carry the name.
- PNL covers only accounts it can name, so this is not every account on Hyperliquid. Profit and loss is perps only and includes open positions.
- `name_source` beside each trader says where the name comes from: `trader` (the trader's own profile on the venue, an app or a web3 name), `public list` or `unconfirmed`. A name from a public list is not a statement by that person or company.
- Wallet addresses and liquidation prices in PNL's reply are dropped. Nothing is traded, signed or sent.
- This is data, not financial advice.

## Check it

```sh
python core/test_pnl_hyperliquid.py --live
python hermes/test_plugin.py --live
pip install -r dify/pnl_hyperliquid/requirements.txt pyyaml && python dify/test_dify.py
pip install ./langchain && python langchain/test_toolkit.py --live
```

The files in `hermes/`, `dify/` and `langchain/` carry a copy of `core/pnl_hyperliquid.py`; the tests fail when a copy differs.

## Who makes this

The [PNL](https://pnl.social) team. Questions: hello@pnl.social. MIT licensed; PNL's server is closed source and has its own [terms](https://pnl.social/terms) and [privacy policy](https://pnl.social/privacy).
