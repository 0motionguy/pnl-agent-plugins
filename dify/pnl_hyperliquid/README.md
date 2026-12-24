# PNL Hyperliquid Traders

Ask who is long Bitcoin on Hyperliquid right now and who is short, and get the traders by name. Five read-only tools for agents and workflows.

**Source:** https://github.com/0motionguy/pnl-agent-plugins (MIT) · **Contact:** hello@pnl.social

## Set up

1. Install the plugin.
2. Open it under Tools and save. The key field can stay empty: PNL answers without a key, at 30 requests a minute for each network address, on a daily
   allowance that callers without a key share.
3. On Dify Cloud many users share one network address, so add a key there. It is free: https://pnl.social/dashboard gives 500 calls a day of your own.
4. "Who is long, who is short" usually takes one or two calls for BTC, ETH, SOL or HYPE. A coin with fewer than 8 named traders on one side is read to the end.
   One name can stand on several accounts: in a long or short list each account is its own row, and the note says so. Asked for one trader or a comparison, the plugin takes, among the accounts with the same X name, one that holds a position before an empty one, then a ranked one, then the one with the larger 7-day result, and says that several accounts carry the name.

## Required APIs and credentials

One API: PNL's data server at `https://pnl.meme/v1/mcp`, over outbound HTTPS. No credential is required. The PNL key is optional.

## Tools

| Tool | Asks for | Answers with |
| --- | --- | --- |
| Who is long, who is short | a coin (BTC, ETH, HYPE ...) | up to 8 named traders a side with size, entry, leverage and read time; the USD split |
| Hyperliquid leaderboard | 24 hours, 7 days or 30 days; how many | named traders with perps profit or loss and read time |
| A trader's open positions | a name from the leaderboard | open positions, profit or loss over three windows |
| Compare traders | 2 to 5 names with commas between | one table |
| Hyperliquid by day | 7 or 30 days | volume, open interest and active traders for each finished UTC day |

Every tool returns JSON. In a workflow, read it from the node's `json` output.

**Example for an agent:** "Who is long ETH on Hyperliquid, and who is short? Give the three largest on each side with the time of the reading."

## Good to know

- PNL covers only accounts it can name, so this is not every account on Hyperliquid.
- Profit and loss is perps only and includes open positions.
- `name_source` beside each trader says where the name comes from: `trader` (the trader's own profile on the venue, an app or a web3 name), `public list` or `unconfirmed`. A name from a public list is not a statement by that person or company.
- Wallet addresses and liquidation prices in PNL's reply are dropped before the answer reaches your app.
- Nothing is traded, signed or sent. This is data, not financial advice.

This is the maker's own plugin, from the PNL team.
