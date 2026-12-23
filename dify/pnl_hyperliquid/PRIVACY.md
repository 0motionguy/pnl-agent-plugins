# Privacy policy of the PNL Hyperliquid Traders plugin for Dify

**What the plugin sends.** When a tool runs, it sends the tool's parameters (a coin, a time window or the trader names you asked for) and, if you
entered one, your PNL key to PNL's server at `https://pnl.meme/v1/mcp` over HTTPS. It connects to no other address and does not follow redirects.

**What the plugin stores.** Nothing. It writes no logs, files or data of its own. Dify stores the optional key encrypted and keeps your apps'
inputs and outputs under its own policy.

**What PNL keeps.** For each call PNL records the key or the keyless tier, the tool, the status, the time taken and the cost. It does not record the
parameters of a call that succeeds. A failed call also stores the error sentence, which can quote part of what was asked. The network address is used to limit how
fast calls may come.

The plugin does not ask for personal data. Do not put personal data into its parameters.

PNL's full policy: https://pnl.social/privacy. Questions: hello@pnl.social.
