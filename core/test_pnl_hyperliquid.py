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
assert "each row is one of several accounts under this name" in found["note"] and "Twin" not in found["note"], "said without the name"
assert "several accounts" not in book(twins[:2], **by_size)[0]["note"]
assert "several accounts" in book([twins[0], holder("d", "Twin", "long", 50)], **by_size)[0]["note"], "the same name on both sides counts too"
unnumbered = [{k: v for k, v in r.items() if k != "id"} for r in twins]
assert len(book(unnumbered)[0]["short"]) == 2, "without an id the name is the key"
full = [holder(f"{side}{n}", f"{side} {n}", side, 1000 - n) for n in range(8) for side in ("long", "short")]
late = [holder("late", "Late One", "short", 5000)]
assert book(full, late, **by_size)[1] == 1, "largest first and both sides full: one call"
assert book(full[:-1], late, **by_size)[1] == 2, "seven on one side: the next page is read"
found, calls = book(full, late)
assert calls == 2 and found["short"][0]["trader"] == "Late One", "without ordered_by every page is read"


def shared(*accounts):
    """a board with these rows only: (letter, rank, 7-day result, holds something, name, display name, other fields); returns the accounts asked for"""
    rows = [row(rank, name, **{"name": display, "x": "one_person", "actor_id": "0x" + letter * 40, "holdings": ["BTC S"] if holds else [], "pnl": {"24h": 0, "7d": week, "30d": 0}, **dict(*more)})
            for letter, rank, week, holds, name, display, *more in accounts]
    read = []

    def answer(tool, arguments, key):
        if tool == "get_leaderboard":
            q = arguments.get("q", "").lower()
            assert not q or arguments["limit"] == 100, "a name can stand on more than 20 accounts"
            return {"rows": [r for r in rows if q in r["handle"].lower() or q in r["name"].lower()]}
        read.append(arguments["id"][-1])
        return {"found": True, "venue": {"protocol": "hl"}, "book": {"status": "fresh"}, "total_positions": 0}

    p._ask = answer
    return read


# three accounts under one name
SEVERAL = " Several accounts carry this name. These figures are for one of them only: say so. The leaderboard and the long or short list can show another of them."
for accounts, wanted, why in [
        ([("1", None, 0, False), ("2", None, -300, True), ("3", None, -900, True)], "3", "the larger week among those that hold"),
        ([("1", 4, 0, False), ("2", None, -300, True), ("3", None, 0, False)], "2", "a ranked account that holds nothing gives way"),
        ([("1", None, -900, True), ("2", 4, 300, True), ("3", None, 800, True)], "2", "a ranked one first when all hold"),
        ([("1", None, 0, False), ("2", None, 0, False), ("3", None, 0, False)], "1", "all empty: still an answer")]:
    read = shared(*[(*account, "Trio", f"Trio #{account[0]}") for account in accounts])
    found = p.trader_positions("trio")
    assert read == [wanted] and "0x" not in json.dumps(found), why
    assert SEVERAL in found["note"] and "Trio" not in found["note"], why
    assert p.trader_positions("Trio #1")["note"] == found["note"] and read == [wanted, wanted], "asked by a display name: the same account"
    table = p.compare_traders(["Trio", "nobody_here"])
    assert table["traders"][0]["pnl_7d_usd"] == next(a[2] for a in accounts if a[0] == wanted) and "only one of them is in the table; the leaderboard and" in table["note"] and "Trio" not in table["note"]
# a ranked trader who holds nothing is not answered with somebody else's position, nor with one that is not surely there
for fields, why in [({"x": None}, "a stranger without an X"), ({"x": "another_person"}, "a stranger with another X"),
                    ({"perps": {"protocol": "hl", "eligibility": "suspect"}}, "an account PNL's check doubts"),
                    ({"perps": {"protocol": "hl", "book": {"status": "failed", "count": 1}}}, "a failed reading")]:
    read = shared(("1", 4, 900, False, "Trio", "Trio #1"), ("2", None, -300, True, "Trio", "Trio #2", fields))
    assert SEVERAL in p.trader_positions("Trio")["note"] and read == ["1"], why
    assert p.compare_traders(["Trio", "nobody_here"])["traders"][0]["pnl_7d_usd"] == 900, why
read = shared(("1", 4, 900, False, "Trio", "Trio #1"), ("2", None, -300, True, "Trio", "Trio #2", {"x": "One_Person"}))
assert p.trader_positions("Trio")["found"] and read == ["2"], "the same X in other letters is the same person"
read = shared(("1", 11, 0, False, "flat_one", "Flat"), ("2", None, 900, True, "copycat", "flat_one"))
assert p.trader_positions("flat_one")["trader"] == "flat_one" and read == ["1"], "a display name does not take over a board name"
assert "accounts carry this name" not in p.trader_positions("flat_one")["note"], "one account under the name: no such words"
shared(("1", 14, 5, True, "ranked_one", "wave"), ("2", None, 1, True, "wave", "wave"))
found, table = p.trader_positions("wave"), p.compare_traders(["wave", "nobody_here"])
assert found["trader"] == table["traders"][0]["trader"] == "ranked_one" and all(p.OTHER in a["note"] and "wave" not in a["note"] for a in (found, table)), "the asked name is somebody's own"
assert p.OTHER not in p.trader_positions("ranked_one")["note"]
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
