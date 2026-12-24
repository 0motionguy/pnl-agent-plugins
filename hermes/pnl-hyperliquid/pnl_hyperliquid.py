"""Five read-only questions about Hyperliquid traders, answered by PNL (https://pnl.social).

Standard library only. No key is needed (30 requests a minute); a PNL key raises the limits.
Every answer is built field by field, so wallet addresses and liquidation prices in PNL's reply never come out of here.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from typing import Any

ENDPOINT = "https://pnl.meme/v1/mcp"
USER_AGENT = "pnl-agent-plugins/0.1 (+https://github.com/0motionguy/pnl-agent-plugins)"
WINDOWS = ("24h", "7d", "30d")
MAX_BYTES = 3_000_000
MAX_HOLDERS = 500
SHOWN = 8
NAMES = "name_source says where a name comes from. A name from a public list is not a statement by that person or company."
# no name stands in a note: a trader writes it, and a note is read as an instruction
OTHER = " Another account has an asked name as its own name: say which trader the answer is for."
NAMED_ONLY = f"Ranked among accounts PNL can name, not every account on Hyperliquid. Profit or loss covers perps only and includes open positions. {NAMES}"

_ADDRESS = re.compile(r"0x[0-9a-f]{4,}|^\d{6,}$|^[0-9a-f]{12,}$", re.I)
_SOLANA = re.compile(r"^(?=.*\d)[1-9A-HJ-NP-Za-km-z]{24,}$")
_COIN = re.compile(r"^([a-z0-9]{1,8}:)?[A-Za-z0-9]{1,16}$")
_FULL_NAMES = {"bitcoin": "BTC", "ethereum": "ETH", "ether": "ETH", "solana": "SOL", "hyperliquid": "HYPE"}
_THOUSANDS = {"kpepe", "kshib", "kbonk", "kfloki", "klunc", "kneiro", "kdogs"}


class PnlError(Exception):
    """A sentence for the person who asked. It never quotes the server's reply."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:  # a key must not follow a redirect
        return None


_open = urllib.request.build_opener(_NoRedirect).open


class _Wait(Exception):
    """PNL asks for a pause: args[0] is the seconds."""


def _ask(tool: str, arguments: dict[str, Any], key: str | None) -> dict[str, Any]:
    try:
        return _post(tool, arguments, key)
    except _Wait as wait:
        seconds = wait.args[0]
    if seconds <= 10:  # a short pause is waited out once
        time.sleep(seconds + 0.5)
        try:
            return _post(tool, arguments, key)
        except _Wait as wait:
            seconds = wait.args[0]
    raise PnlError(f"PNL's request limit is reached. Ask again in {seconds} seconds.")


def _post(tool: str, arguments: dict[str, Any], key: str | None) -> dict[str, Any]:
    headers = {"content-type": "application/json", "accept": "application/json, text/event-stream", "user-agent": USER_AGENT}
    if key:
        headers["authorization"] = f"Bearer {key}"
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}})
    try:
        with _open(urllib.request.Request(ENDPOINT, data=body.encode(), headers=headers), timeout=20) as reply:
            raw = reply.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError
        result = json.loads(raw)["result"]
        text = result["content"][0]["text"]
        if result.get("isError"):
            pause = re.search(r"Retry in (\d{1,5})s", text)  # the limit comes as a tool error with status 200, not as a 429
            raise _Wait(int(pause[1])) if pause else ValueError
        data = json.loads(text)
    except urllib.error.HTTPError as error:
        if error.code == 401:
            raise PnlError("PNL does not know this key. Check it on https://pnl.social/dashboard, or leave it empty.") from None
        if error.code == 429:
            wait = error.headers.get("retry-after", "")
            raise _Wait(int(wait) if wait.isdigit() else 60) from None
        raise PnlError("PNL could not be read just now. Ask again in a minute.") from None
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise PnlError("PNL could not be read just now. Ask again in a minute.") from None
    if not isinstance(data, dict):
        raise PnlError("PNL could not be read just now. Ask again in a minute.")
    return data


def _obj(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _num(value: Any) -> float | int | None:
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and abs(value) < 1e18
    return value if ok else None


def _usd(value: Any) -> int | None:
    number = _num(value)
    return None if number is None else round(number)


def _time(value: Any) -> str | None:
    return value if isinstance(value, str) and re.match(r"^\d{4}-\d\d-\d\dT[\d:.]+Z$", value) else None


def _name_ok(handle: Any) -> bool:
    # short and plain: a name is text from outside and goes to a model
    return isinstance(handle, str) and bool(re.fullmatch(r"@?\w[\w .!'-]{1,27}", handle)) and not _ADDRESS.search(handle) and not _SOLANA.match(handle)


def _name_source(row: dict[str, Any]) -> str:
    source = row.get("x_source")
    return "trader" if source in ("venue_profile", "app_profile", "web3") else "public list" if source == "public_list" else "unconfirmed"


def _board(key: str | None, **arguments: Any) -> dict[str, Any]:
    board = _ask("get_leaderboard", {"board": "perps", **arguments}, key)
    rows = [row for row in map(_obj, _list(board.get("rows")))
            if row.get("source") == "perps" and _obj(row.get("perps")).get("protocol") == "hl" and not row.get("unnamed") and _name_ok(row.get("handle"))]
    return {**board, "rows": rows}


def _holds(row: dict[str, Any]) -> list[str]:
    found = (re.match(r"^(\S+) ([LS])$", str(item)) for item in _list(row.get("holdings")))
    return [f"{m[1]} {'long' if m[2] == 'L' else 'short'}" for m in found if m and _COIN.match(m[1])][:3]


def _one_of(value: str, allowed: tuple[str, ...]) -> str:
    if value not in allowed:
        raise PnlError(f"Use one of {', '.join(allowed)}.")
    return value


def _clean_name(value: Any) -> str:
    name = value.strip().lstrip("@") if isinstance(value, str) else ""
    if _ADDRESS.search(name) or _SOLANA.match(name):
        raise PnlError("Give the trader's name as a leaderboard shows it, not a wallet address.")
    if not 2 <= len(name) <= 40:
        raise PnlError("Give a trader's name of 2 to 40 characters.")
    return name


def _coin(value: Any) -> str:
    text = value.strip().lstrip("$") if isinstance(value, str) else ""
    low = text.lower()
    if not _COIN.match(low):
        raise PnlError("Give a coin's Hyperliquid symbol, such as BTC, ETH or xyz:XYZ100.")
    if low in _FULL_NAMES:
        return _FULL_NAMES[low]
    if low in _THOUSANDS:
        return "k" + low[1:].upper()
    dex, _, symbol = low.rpartition(":")
    return f"{dex}:{symbol.upper()}" if dex else symbol.upper()


def _named(name: str, key: str | None) -> list[dict[str, Any]]:
    """The accounts a name can mean: a ranked one first, then the board name before the display name, then the higher place."""
    low = name.lower()
    rows = [r for r in _board(key, window="7d", q=name, limit=100)["rows"] if low in (str(r.get("handle")).lower(), str(r.get("name")).lower())]
    return sorted(rows, key=lambda r: (_num(r.get("rank")) is None, str(r["handle"]).lower() != low, _num(r.get("rank")) or 0))


def _find(name: str, key: str | None) -> tuple[dict[str, Any] | None, bool, bool]:
    """The account a name means, whether several accounts carry its board name, and whether the asked name is another account's board name.
    The trader is chosen first (_named). Then among the accounts of that same person (same board name and same X: a list's label can equal
    a stranger's X name) one that holds something, a ranked one, the larger week up or down."""
    rows = _named(name, key)
    if not rows:
        return None, False, False
    first, handle = rows[0], rows[0]["handle"].lower()
    other = handle != name.lower() and any(r["handle"].lower() == name.lower() for r in rows)
    if handle != name.lower():  # asked by the display name: the other accounts stand under the board name
        try:
            rows = _named(first["handle"], key)
        except PnlError:  # the trader found is answered all the same
            pass
    same = [r for r in rows if r["handle"].lower() == handle]

    def who(r: dict[str, Any]) -> str:
        return str(r.get("x") or "").lower()

    def order(r: dict[str, Any]) -> tuple[bool, bool, float, float]:
        perps = _obj(r.get("perps"))
        book = _obj(perps.get("book"))
        # a failed reading, or an account PNL's own check doubts, counts as holding nothing
        holds = perps.get("eligibility") != "suspect" and book.get("status") != "failed" and (bool(_holds(r)) or (_num(book.get("count")) or 0) > 0)
        return not holds, _num(r.get("rank")) is None, _num(r.get("rank")) or 0, -abs(_num(_obj(r.get("pnl")).get("7d")) or 0)

    return min((r for r in same if who(r) == who(first)), key=order, default=first), len({r.get("actor_id") for r in same}) > 1, other


def top_traders(window: str = "7d", limit: int = 10, key: str | None = None) -> dict[str, Any]:
    """Named Hyperliquid traders ranked by profit or loss over 24h, 7d or 30d."""
    window = _one_of(window, WINDOWS)
    if not isinstance(limit, int) or not 1 <= limit <= 20:
        raise PnlError("Use a limit from 1 to 20.")
    rows = _board(key, window=window, limit=20)["rows"][:limit]
    return {"window": window, "traders": [{
        "rank": _num(r.get("rank")), "trader": r["handle"], "name_source": _name_source(r), "pnl_usd": _usd(_obj(r.get("pnl")).get(window)),
        "read_at": _time(r.get("pnl_at")), "open_positions": _holds(r)} for r in rows], "note": NAMED_ONLY}


def long_short(coin: str, key: str | None = None) -> dict[str, Any]:
    """Named traders long and short on one coin, largest first, and the split between the two sides."""
    coin = _coin(coin)
    # PNL answers with the largest position first (ordered_by: position_size), so the reading ends when both sides are full.
    # An answer without that word may hold the largest on its last page: then every page is read before the sort.
    board: dict[str, Any] = {}
    holders: dict[str, dict[str, Any]] = {}

    def side(which: str) -> list[dict[str, Any]]:
        held = [(r, _obj(r.get("market_position"))) for r in holders.values()]
        held = sorted((h for h in held if h[1].get("side") == which), key=lambda h: -(_num(h[1].get("notional_usd")) or 0))[:SHOWN]
        return [{"trader": r["handle"], "name_source": _name_source(r), "size_usd": _usd(p.get("notional_usd")), "entry_usd": _num(p.get("entry_usd")),
                 "leverage": _num(p.get("leverage")), "read_at": _time(p.get("observed_at"))} for r, p in held]

    offset = 0
    while offset < MAX_HOLDERS:
        page = _board(key, window="7d", market=coin, limit=100, offset=offset)
        board = board or page
        holders.update({str(r.get("id") or r["handle"]): r for r in page["rows"]})  # by account: one name can stand on several
        if page.get("ordered_by") == "position_size" and len(side("long")) == len(side("short")) == SHOWN:
            break
        following = _num(page.get("next_offset"))
        if following is None or following <= offset:
            break
        offset = int(following)
    cover = _obj(board.get("coverage"))
    long_usd, short_usd = (_usd(_obj(cover.get(which)).get("notional_usd")) for which in ("long", "short"))
    longs, shorts = side("long"), side("short")
    several = len({t["trader"] for t in longs + shorts}) < len(longs + shorts)
    accounts = "Where a name is shown more than once, each row is one of several accounts under this name. " if several else ""
    return {
        "coin": coin, "read_at": _time(board.get("market_as_of")), "long_usd": long_usd, "short_usd": short_usd,
        "long_short_ratio": round(long_usd / short_usd, 2) if long_usd is not None and short_usd else None,
        "long": longs, "short": shorts,
        "note": "Positions read in the last 30 minutes. The split covers only the accounts read. The names are the largest positions among the holders PNL can name, up to 8 a side. " + accounts + NAMES
        if longs or shorts or long_usd or short_usd else f"No position in {coin} is held right now. Check the symbol, or ask again later."}


def trader_positions(trader: str, key: str | None = None) -> dict[str, Any]:
    """One named Hyperliquid trader's open positions and profit or loss."""
    row, several, other = _find(_clean_name(trader), key)
    account = str(_obj(row).get("actor_id", ""))
    # the address is used to ask PNL and for nothing else: it is in no answer
    found = _ask("get_trader", {"id": f"perps:{account}"}, key) if re.match(r"^0x[0-9a-fA-F]{40}$", account) else {}
    if not row or found.get("found") is not True or _obj(found.get("venue")).get("protocol") != "hl":
        return {"found": False, "suggestions": [r["trader"] for r in top_traders(limit=20, key=key)["traders"] if r["name_source"] == "trader"][:3],
                "note": "No named Hyperliquid trader by that name is held. The suggestions are names from this week's leaderboard."}
    record, book = _obj(found.get("account")), _obj(found.get("book"))
    pnl = _obj(record.get("pnl_usd"))
    held = [p for p in map(_obj, _list(found.get("positions"))) if p.get("side") in ("long", "short") and _COIN.match(str(p.get("market")))]
    held.sort(key=lambda p: -(_num(p.get("notional_usd")) or 0))
    return {
        "found": True, "trader": row["handle"], "name_source": _name_source(row), "rank_7d": _num(row.get("rank")), "record_read_at": _time(record.get("observed_at")),
        "account_value_usd": _usd(record.get("portfolio_value_usd")), "pnl_24h_usd": _usd(pnl.get("day")), "pnl_7d_usd": _usd(pnl.get("week")),
        "pnl_30d_usd": _usd(pnl.get("month")), "positions_read_at": _time(book.get("observed_at")), "open_positions": _num(found.get("total_positions")),
        "positions": [{"coin": p["market"], "side": p["side"], "size_usd": _usd(p.get("notional_usd")), "entry_usd": _num(p.get("entry_usd")),
                       "unrealized_pnl_usd": _usd(p.get("unrealized_pnl_usd")), "leverage": _num(p.get("leverage"))} for p in held[:15]],
        "note": ("Largest first, up to 15. " if book.get("status") == "fresh" else "This is an older reading and may have changed. Say when it was read. ") + NAMES
        + (" Several accounts carry this name. These figures are for one of them only: say so. The leaderboard and the long or short list can show another of them." if several else "")
        + (OTHER if other else "")}


def compare_traders(traders: list[str], key: str | None = None) -> dict[str, Any]:
    """2 to 5 named traders in one table: profit or loss over 24h, 7d and 30d, and open positions."""
    if not isinstance(traders, list) or not 2 <= len(traders) <= 5:
        raise PnlError("Give 2 to 5 trader names.")
    table, missing, any_several, any_other = [], [], False, False
    for name in dict.fromkeys(map(_clean_name, traders)):
        row, several, other = _find(name, key)
        if row is None:
            missing.append(name)
            continue
        any_several, any_other = any_several or several, any_other or other
        pnl = _obj(row.get("pnl"))
        table.append({"trader": row["handle"], "name_source": _name_source(row), "rank_7d": _num(row.get("rank")), "pnl_24h_usd": _usd(pnl.get("24h")), "pnl_7d_usd": _usd(pnl.get("7d")),
                      "pnl_30d_usd": _usd(pnl.get("30d")), "read_at": _time(row.get("pnl_at")), "open_positions": _holds(row)})
    accounts = " Where several accounts carry one name, only one of them is in the table; the leaderboard and the long or short list can show another." if any_several else ""
    return {"traders": table, "not_found": missing, "note": NAMED_ONLY + accounts + (OTHER if any_other else "")}


def market_days(window: str = "7d", key: str | None = None) -> dict[str, Any]:
    """Hyperliquid's perps volume, open interest and active traders for each finished UTC day."""
    window = _one_of(window, ("7d", "30d"))
    answer = _ask("get_perps_market", {"window": window}, key)
    days = [d for d in map(_obj, _list(answer.get("days"))) if re.match(r"^\d{4}-\d\d-\d\d$", str(d.get("day")))]
    return {"window": window, "read_at": _time(answer.get("as_of")), "days": [{
        "day": d["day"], "volume_usd": _usd(d.get("volume_usd")), "open_interest_usd": _usd(d.get("open_interest_usd")),
        "active_traders": _num(d.get("active_traders"))} for d in days], "note": "A day PNL does not hold is null."}
