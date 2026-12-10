"""Small synthetic ordered change-feed contract and deterministic reference replay."""
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

FIELDS = ["event_id", "op", "symbol", "trade_date", "close", "volume"]
MAX_EVENTS = 100000


def read_events(path, lower, upper):
    if type(lower) is not int or type(upper) is not int or not 0 <= lower < upper <= 2**63 - 1 or upper-lower > MAX_EVENTS:
        raise ValueError("Invalid or oversized offset window")
    events = []
    with Path(path).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected feed schema")
        for row in reader:
            if len(events) >= MAX_EVENTS or None in row or None in row.values():
                raise ValueError("Invalid row or oversized feed")
            try:
                offset = int(row["event_id"])
                day = date.fromisoformat(row["trade_date"])
                if day.isoformat() != row["trade_date"]:
                    raise ValueError("Noncanonical date")
                symbol = row["symbol"]
                op = row["op"]
                if not re.fullmatch(r"[A-Z0-9]{1,12}", symbol) or op not in {"I", "U", "D"}:
                    raise ValueError("Invalid key or operation")
                if op == "D":
                    if row["close"] or row["volume"]:
                        raise ValueError("Delete payload must be empty")
                    price = volume = None
                else:
                    price = Decimal(row["close"])
                    volume = int(row["volume"])
                    if not price.is_finite() or not 0 < price < Decimal("1000000000000") or price.as_tuple().exponent < -6 or not 0 <= volume <= 2**63-1:
                        raise ValueError("Invalid price or volume")
            except (ValueError, InvalidOperation, OverflowError) as error:
                raise ValueError("Invalid event payload") from error
            events.append((offset, op, symbol, day, price, volume))
    events.sort(key=lambda e: e[0])
    if len(events) != upper-lower or any(e[0] != lower+i+1 for i,e in enumerate(events)):
        raise ValueError("Missing, duplicate or unexpected offset")
    return events


def replay(state, events):
    """Return a copy; tombstones retain the last event ID; old events cannot resurrect rows."""
    result = dict(state)
    for offset, op, symbol, day, price, volume in events:
        key = (symbol, day)
        previous = result.get(key)
        if previous and previous[0] >= offset:
            continue
        result[key] = (offset, op == "D", price, volume)
    return result
