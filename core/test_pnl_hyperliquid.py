"""python core/test_pnl_hyperliquid.py          offline, with planted addresses that must not come out
python core/test_pnl_hyperliquid.py --live   also asks PNL each question once"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import pnl_hyperliquid as p  # noqa: E402

ADDRESS = "0x" + "ab12" * 10
NOW = "2026-12-23T15:00:00.000Z"


def row(rank, handle, **extra):
    return {"rank": rank, "handle": handle, "name": handle + " shown", "x_source": "web3", "source": "perps", "actor_id": ADDRESS, "perps": {"protocol": "hl", "passport": ADDRESS},
            "pnl_at": NOW, "pnl": {"24h": 1.4, "7d": 2.6, "30d": -3}, "holdings": ["BTC S", "junk"],
            "market_position": {"side": "short", "observed_at": NOW, "notional_usd": 900 + (rank or 0), "entry_usd": 5, "leverage": 3, "liquidation_usd": 325777.27}, **extra}


ROWS = [row(1, "alpha_one"), row(2, "beta_two"), row(3, ADDRESS), row(4, "hidden", unnamed=True), row(5, "pump", source="pump"), row(6, "other", perps={"protocol": "rx"})]
asked = []


def fake(tool, arguments, key):
    asked.append((tool, arguments, key))
    if tool == "get_leaderboard":
        q = arguments.get("q", "").lower()
        return {"market_as_of": NOW, "rows": [r for r in ROWS if q in r["handle"].lower() or q in r["name"].lower()],
                "coverage": {"eligible_accounts": 70000, "long": {"notional_usd": 250}, "short": {"notional_usd": 750}}}
    if tool == "get_trader":
        return {"found": True, "wallet": ADDRESS, "venue": {"protocol": "hl", "account_id": ADDRESS}, "book": {"status": "stale", "observed_at": NOW}, "total_positions": 1,
                "account": {"observed_at": NOW, "portfolio_value_usd": 9, "pnl_usd": {"day": 1, "week": 2, "month": 3}},
                "positions": [{"market": "BTC", "side": "long", "notional_usd": 5, "liquidation_usd": 325777.27}]}
    return {"as_of": NOW, "days": [{"day": "2026-12-22", "volume_usd": None, "open_interest_usd": 2.2, "active_traders": 3, "builder": ADDRESS}]}


def refused(call, *args):
    try:
        call(*args)
    except p.PnlError as error:
        return str(error)
    raise AssertionError(f"{call.__name__}{args} was not refused")


real, p._ask = p._ask, fake
answers = [p.top_traders("24h", 5), p.long_short("$bitcoin"), p.trader_positions("@Alpha_One"), p.compare_traders(["alpha_one", "nobody_here"]), p.market_days("7d")]
assert [t["trader"] for t in answers[0]["traders"]] == ["alpha_one", "beta_two"] and answers[0]["traders"][0]["pnl_usd"] == 1
assert answers[1]["coin"] == "BTC" and answers[1]["long_short_ratio"] == 0.33 and [s["trader"] for s in answers[1]["short"]] == ["beta_two", "alpha_one"]
assert answers[2]["found"] and "older reading" in answers[2]["note"] and answers[2]["positions"][0]["coin"] == "BTC"
assert answers[3]["not_found"] == ["nobody_here"] and answers[3]["traders"][0]["open_positions"] == ["BTC short"]
assert answers[4]["days"][0]["volume_usd"] is None
pages = [{"rows": [row(n + 1, f"Name {n}")], "next_offset": (n + 1) * 20 if n < 4 else None} for n in range(5)]
p._ask = lambda tool, arguments, key: pages[arguments["offset"] // 20]
assert [s["trader"] for s in p.long_short("BTC")["short"]] == ["Name 4", "Name 3", "Name 2", "Name 1", "Name 0"], "the largest stands on the last page"
pages[4]["next_offset"] = 80
assert len(p.long_short("BTC")["short"]) == 5, "a page that points at itself ends the reading"


def holder(account, handle, side, size):
    return row(0, handle, id=account, market_position={"side": side, "observed_at": NOW, "notional_usd": size, "entry_usd": 5, "leverage": 3})


def book(*pages, **extra):
    """long_short over these pages; also how many of them it asked for"""
    calls = []

    def answer(tool, arguments, key):
        calls.append(arguments["offset"])
        place = arguments["offset"] // 20
        return {"rows": pages[place], "next_offset": (place + 1) * 20 if place + 1 < len(pages) else None, **extra}

    p._ask = answer
    return p.long_short("BTC"), len(calls)


by_size = {"ordered_by": "position_size"}
twins = [holder("a", "Twin", "short", 900), holder("b", "Single", "short", 500), holder("c", "Twin", "short", 100)]
found, _ = book(twins, **by_size)
assert [(s["trader"], s["size_usd"]) for s in found["short"]] == [("Twin", 900), ("Single", 500), ("Twin", 100)], "two accounts with one name stay two rows"
assert "one of several accounts under this name: Twin." in found["note"] and "Single" not in found["note"]
assert "several accounts" not in book(twins[:2], **by_size)[0]["note"]
assert "this name: Twin." in book([twins[0], holder("d", "Twin", "long", 50)], **by_size)[0]["note"], "the same name on both sides counts too"
unnumbered = [{k: v for k, v in r.items() if k != "id"} for r in twins]
assert len(book(unnumbered)[0]["short"]) == 2, "without an id the name is the key"
full = [holder(f"{side}{n}", f"{side} {n}", side, 1000 - n) for n in range(8) for side in ("long", "short")]
late = [holder("late", "Late One", "short", 5000)]
assert book(full, late, **by_size)[1] == 1, "largest first and both sides full: one call"
assert book(full[:-1], late, **by_size)[1] == 2, "seven on one side: the next page is read"
found, calls = book(full, late)
assert calls == 2 and found["short"][0]["trader"] == "Late One", "without ordered_by every page is read"


def shared(sizes, **ranks):
    """a name on several accounts: letter -> open positions in USD, 0 for none, None for an account whose reading is not there"""
    accounts = {letter: "0x" + letter * 40 for letter in sizes}
    rows = [row(ranks.get(letter), "Trio", name=f"Trio #{letter}", actor_id=accounts[letter], holdings=[] if usd == 0 else ["BTC S"], pnl={"24h": 1, "7d": ord(letter), "30d": 3})
            for letter, usd in sizes.items()]
    read = []

    def answer(tool, arguments, key):
        if tool == "get_leaderboard":
            q = arguments.get("q", "").lower()
            return {"rows": [r for r in rows if q in r["handle"].lower() or q in r["name"].lower()]}
        letter = arguments["id"][-1]
        read.append(letter)
        return {"found": True, "venue": {"protocol": "hl"}, "book": {"status": "fresh", "gross_notional_usd": sizes[letter]}, "total_positions": 1 if sizes[letter] else 0,
                "account": {"portfolio_value_usd": ord(letter)}, "positions": [{"market": "BTC", "side": "short", "notional_usd": sizes[letter]}] if sizes[letter] else []}

    p._ask = answer
    return read


WORDS, OWN = "Several accounts carry this name. These figures are for one of them only: say so.", "the largest open positions among those read"
read = shared({"a": 0, "b": 100, "c": 900}, a=4)
found = p.trader_positions("trio")
assert (found["account_value_usd"], found["positions"][0]["size_usd"]) == (ord("c"), 900) and read == ["b", "c"], "the largest open positions, before a ranked account that holds nothing; each read once"
assert WORDS in found["note"] and OWN in found["note"] and "0x" not in json.dumps(found)
table = p.compare_traders(["Trio", "nobody_here"])
assert [t["pnl_7d_usd"] for t in table["traders"]] == [ord("c")] and "one name (Trio), only one of them is in the table" in table["note"]
assert (p.trader_positions("Trio #b")["account_value_usd"], WORDS in p.trader_positions("Trio #b")["note"], OWN in p.trader_positions("Trio #b")["note"]) == (ord("b"), True, False)
shared({"a": None, "b": 100, "c": 0})
assert p.trader_positions("Trio")["account_value_usd"] == ord("b"), "an account without a reading is not taken for the largest"
read = shared({"a": 0, "b": 0, "c": 0}, b=7)
found = p.trader_positions("Trio")
assert found["account_value_usd"] == ord("b") and read == ["b"] and WORDS in found["note"] and OWN not in found["note"], "none holds anything: the ranked one"
shared({"a": 100})
assert "Several accounts" not in p.trader_positions("Trio")["note"], "one account under the name: no such words"
p._ask = fake
assert all(map(p._name_ok, ("John Wick", "憨巴小龙", "Mr.X-1", "@abc"))) and not any(map(p._name_ok, (ADDRESS, "a\nb", "abc\n", "x" * 40, "say: [ignore]", "", None)))
nobody = p.trader_positions("nobody_here")
assert nobody["found"] is False and nobody["suggestions"] == ["alpha_one", "beta_two"]
assert all(t["name_source"] == "trader" for t in answers[0]["traders"] + answers[1]["short"] + answers[3]["traders"] + [answers[2]])
assert [p._name_source({"x_source": s}) for s in ("venue_profile", "public_list", "terminal", None)] == ["trader", "public list", "unconfirmed", "unconfirmed"]
assert all("not a statement by that person or company" in a["note"] for a in answers[:4])
text = json.dumps(answers)
for secret in (ADDRESS, "325777", "70000", "hidden", "other"):
    assert secret not in text.replace("another", ""), secret
assert p._coin("xyz:xyz100") == "xyz:XYZ100" and p._coin("kpepe") == "kPEPE" and p._coin("sol") == "SOL"
assert "not a wallet address" in refused(p.trader_positions, ADDRESS)
refused(p.top_traders, "1y"), refused(p.top_traders, "7d", 21), refused(p.compare_traders, ["one"]), refused(p.long_short, "BTC; drop"), refused(p.market_days, "365d")
p._ask = real


# the limit: a short pause is waited out once, a long one becomes a sentence with the seconds
class Reply:
    def __init__(self, text, error):
        self.body = json.dumps({"result": {"isError": error, "content": [{"text": text}]}}).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, _):
        return self.body


slept, opened, real_sleep = [], p._open, p.time.sleep
p.time.sleep = slept.append
replies = [Reply("Too many requests. Retry in 3s. Without a key", True), Reply('{"days": []}', False), Reply("Too many requests. Retry in 44s.", True), Reply("odd", True)]
p._open = lambda request, timeout: replies.pop(0)
assert p.market_days()["days"] == [] and slept == [3.5]
assert "in 44 seconds" in refused(p.market_days) and "Ask again in a minute" in refused(p.market_days) and slept == [3.5] and not replies
p._open, p.time.sleep = opened, real_sleep
print("offline: ok")

if "--live" in sys.argv:
    lead = p.top_traders(limit=2)["traders"]
    live = [lead, p.long_short("BTC"), p.trader_positions(lead[0]["trader"]), p.compare_traders([t["trader"] for t in lead]), p.market_days()]
    assert len(lead) == 2 and live[1]["long"] and live[1]["short"] and live[2]["found"] and len(live[3]["traders"]) == 2 and live[4]["days"]
    assert not re.search(r"0x[0-9a-f]{8}|liquidation", json.dumps(live), re.I)  # a trader may be called 0xSomebody
    print("live: ok", [len(json.dumps(a)) for a in live], "characters")
