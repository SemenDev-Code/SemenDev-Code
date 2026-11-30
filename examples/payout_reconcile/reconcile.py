import argparse
import csv
import re


def amount_in_cents(value):
    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]{1,2})?", value):
        raise ValueError(f"invalid amount {value!r}")
    whole, _, fraction = value.lstrip("-").partition(".")
    cents = int(whole) * 100 + int(fraction.ljust(2, "0"))
    return -cents if value.startswith("-") else cents


def read_totals(lines):
    totals = {}
    rows = csv.DictReader(lines, strict=True)
    if set(rows.fieldnames or ()) != {"payout_id", "amount"} or len(rows.fieldnames) != 2:
        raise ValueError("expected two columns: payout_id and amount")

    for row in rows:
        payout_id = (row["payout_id"] or "").strip()
        if not payout_id or None in row:
            raise ValueError(f"line {rows.line_num}: invalid payout row")
        try:
            cents = amount_in_cents((row["amount"] or "").strip())
        except ValueError as error:
            raise ValueError(f"line {rows.line_num}: {error}") from error
        totals[payout_id] = totals.get(payout_id, 0) + cents
    return totals


def reconcile(expected_lines, settled_lines):
    expected = read_totals(expected_lines)
    settled = read_totals(settled_lines)
    return [
        (payout_id, expected.get(payout_id), settled.get(payout_id))
        for payout_id in sorted(expected.keys() | settled.keys())
        if expected.get(payout_id) != settled.get(payout_id)
    ]


def main():
    parser = argparse.ArgumentParser(description="Compare expected payouts with the settlement export.")
    parser.add_argument("expected")
    parser.add_argument("settled")
    args = parser.parse_args()

    try:
        with (open(args.expected, encoding="utf-8-sig", newline="") as expected,
              open(args.settled, encoding="utf-8-sig", newline="") as settled):
            differences = reconcile(expected, settled)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))

    print("payout_id\texpected_cents\tsettled_cents")
    for payout_id, expected_cents, settled_cents in differences:
        before = "missing" if expected_cents is None else expected_cents
        after = "missing" if settled_cents is None else settled_cents
        print(f"{payout_id}\t{before}\t{after}")
    return int(bool(differences))


if __name__ == "__main__":
    raise SystemExit(main())
