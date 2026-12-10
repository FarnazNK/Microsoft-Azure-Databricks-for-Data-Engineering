"""Create a bounded, immutable synthetic snapshot manifest; no Azure credentials."""
import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path

HEADERS = {
    "prices.csv": ["trade_date", "symbol", "close", "volume", "source"],
    "instruments.csv": ["symbol", "sector", "currency"],
}
MAX_BYTES = 20 * 1024 * 1024


def inspect_csv(path, header):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Lab file exceeds 20 MiB")
    reader = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if next(reader, None) != header:
        raise ValueError(f"Unexpected header: {path.name}")
    count = 0
    for row in reader:
        if len(row) != len(header):
            raise ValueError(f"Invalid row width: {path.name}")
        count += 1
    if not count:
        raise ValueError(f"Empty input: {path.name}")
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "rows": count}


def build_manifest(directory, batch_id):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", batch_id):
        raise ValueError("Invalid batch ID")
    return {"version": 1, "batch_id": batch_id,
            "files": {name: inspect_csv(directory / name, header)
                      for name, header in HEADERS.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = build_manifest(args.directory, args.batch_id)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
