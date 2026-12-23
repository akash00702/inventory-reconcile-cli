"""Compare two warehouse inventory snapshots, with no external dependencies."""
import argparse
import csv
import io
import json
import re
import sys

MAX_BYTES = 1024 * 1024
MAX_ROWS = 5000
SKU = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}")
QTY = re.compile(r"0|[1-9][0-9]{0,8}")


def parse_snapshot(raw, label):
    if len(raw) > MAX_BYTES:
        raise ValueError(f"{label}: exceeds the {MAX_BYTES}-byte limit")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label}: expected UTF-8 text") from exc

    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    result = {}
    try:
        if next(reader, None) != ["sku", "quantity"]:
            raise ValueError(f"{label}: expected header sku,quantity")
        for number, row in enumerate(reader, 1):
            location = f"{label} line {reader.line_num}"
            if number > MAX_ROWS:
                raise ValueError(f"{label}: exceeds the {MAX_ROWS}-row limit")
            if len(row) != 2 or not SKU.fullmatch(row[0]) or not QTY.fullmatch(row[1]):
                raise ValueError(f"{location}: expected a valid SKU and whole quantity")
            sku, quantity = row
            if sku in result:
                raise ValueError(f"{location}: duplicate SKU {sku}")
            result[sku] = int(quantity)
    except csv.Error as exc:
        raise ValueError(f"{label} line {reader.line_num}: invalid CSV") from exc
    return result


def differences(expected, counted):
    result = []
    for sku in sorted(expected.keys() | counted.keys()):
        before, after = expected.get(sku), counted.get(sku)
        if before == after:
            continue
        if before is None:
            status = "unexpected"
        elif after is None:
            status = "missing"
        else:
            status = "quantity_mismatch"
        result.append({
            "sku": sku,
            "status": status,
            "expected": before,
            "counted": after,
            "delta": after - before if before is not None and after is not None else None,
        })
    return result


def load_snapshot(path, label):
    try:
        with open(path, "rb") as source:
            raw = source.read(MAX_BYTES + 1)
    except OSError as exc:
        raise ValueError(f"{label}: cannot read file ({exc.strerror})") from exc
    return parse_snapshot(raw, label)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected")
    parser.add_argument("counted")
    args = parser.parse_args(argv)
    try:
        report = differences(load_snapshot(args.expected, "expected"), load_snapshot(args.counted, "counted"))
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"difference_count": len(report), "differences": report}, indent=2))
    return int(bool(report))


if __name__ == "__main__":
    sys.exit(main())
