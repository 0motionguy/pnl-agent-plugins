# PNL Hyperliquid Traders for Hermes Agent

Ask Hermes who is long Bitcoin on Hyperliquid right now and who is short, by name.

```sh
hermes plugins install 0motionguy/pnl-agent-plugins/hermes/pnl-hyperliquid
```

No key, no account, no wallet.

## What you can ask

| Question | Tool |
| --- | --- |
| Who is long Bitcoin on Hyperliquid right now, and who is short? | `pnl_hyperliquid_long_short` |
| Show the top 5 Hyperliquid traders of the last 7 days | `pnl_hyperliquid_top_traders` |
| What does this trader have open? | `pnl_hyperliquid_trader` |
| Compare these two traders | `pnl_hyperliquid_compare` |
| How much volume did Hyperliquid have on each of the last 7 days? | `pnl_hyperliquid_market` |

Every figure carries the time it was read. PNL covers only accounts it can name, so this is not every account on Hyperliquid. Profit and loss
is perps only and includes open positions. This is data, not financial advice.

One name can stand on several accounts. In a long or short list each account is its own row, and the note says so. Asked for one trader or a comparison, the plugin takes, among the accounts with the same X name, one that holds a position before an empty one, then a ranked one, then the one with the larger 7-day result, and says that several accounts carry the name.

`name_source` beside each trader says where the name comes from: `trader` (the trader's own profile on the venue, an app or a web3 name), `public list` or `unconfirmed`. A name from a public list is not a statement by that person or company.

## What it sends, and what it does not do

- **Network:** HTTPS requests to `https://pnl.meme/v1/mcp` only, PNL's hosted data server, when a tool runs. A request holds the coin, the time
  window or the trader names you asked about. Redirects are not followed. PNL limits calls without a key to 30 a minute for each network address, on a daily allowance that all callers
  without a key share. A comparison of 5 traders is 5 calls, one more for a trader asked by the display name. A long or short question is usually one or two calls for BTC, ETH, SOL or HYPE;
  a coin with fewer than 8 named traders on one side is read to the end.
- **Nothing else:** no shell, no files, no background process, no telemetry, no credentials, no trading, no signing.
- Wallet addresses and liquidation prices in PNL's reply are dropped before the model sees the answer.
- Standard library only.

## Who makes this

The PNL team: https://pnl.social. Questions: hello@pnl.social. Terms: https://pnl.social/terms. Privacy: https://pnl.social/privacy. The plugin is MIT licensed; PNL's server is closed source.
