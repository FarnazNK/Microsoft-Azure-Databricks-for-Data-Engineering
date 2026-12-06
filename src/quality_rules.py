"""Small independent reference implementation for the synthetic CSV fixture."""
import csv
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


def reconcile(landing):
    landing = Path(landing)
    with (landing / "instruments.csv").open(newline="") as f:
        symbols = {row["symbol"].strip().upper() for row in csv.DictReader(f)}
    with (landing / "prices.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    unique = {tuple(row[k] for k in ("trade_date", "symbol", "close", "volume", "source")) for row in rows}
    keys = Counter()
    invalid = 0
    for day, symbol, price, volume, source in unique:
        try:
            parsed = date.fromisoformat(day)
            p = Decimal(price)
            valid = (parsed.isoformat() == day and symbol.strip().upper() in symbols
                     and p.is_finite() and p > 0 and int(volume) >= 0 and bool(source.strip()))
        except (ValueError, InvalidOperation, TypeError, AttributeError):
            valid = False
        if valid:
            keys[(day, symbol.strip().upper())] += 1
        else:
            invalid += 1
    silver = sum(n == 1 for n in keys.values())
    quarantined = invalid + sum(n for n in keys.values() if n > 1)
    return {"bronze": len(rows), "duplicates_removed": len(rows) - len(unique),
            "quarantined": quarantined, "silver": silver, "gold": silver}
