"""Adds one stock movement from the command line.

python add_movement.py sold TB-24-WHT 10 "Sale recorded late" --date 2026-12-30
python add_movement.py adjusted TB-24-WHT -5 "Damaged in the warehouse"
python add_movement.py received PO-1051

Add --practice to see what would happen without saving it.
"""

import argparse
from datetime import date

from sqlalchemy.orm import Session

from db import get_engine
from movements import BelowZero, receive_order, record_adjustment, record_sale
from on_hand import DEMO_DATE, on_hand


def read_command():
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--date", type=date.fromisoformat, default=DEMO_DATE, help="such as 2026-12-30")
    shared.add_argument("--practice", action="store_true", help="show the result without saving it")

    parser = argparse.ArgumentParser(description="Adds one stock movement.")
    kinds = parser.add_subparsers(dest="type", required=True)
    for kind in ("sold", "adjusted"):
        command = kinds.add_parser(kind, parents=[shared])
        command.add_argument("sku")
        command.add_argument("units", type=int)
        command.add_argument("reason")
    kinds.add_parser("received", parents=[shared]).add_argument("po_number")
    return parser.parse_args()


def add(session, command, confirmed=False):
    if command.type == "received":
        return receive_order(session, command.po_number, command.date)
    record = record_sale if command.type == "sold" else record_adjustment
    return record(session, command.sku, command.units, command.date, command.reason, confirmed)


def main():
    command = read_command()
    with Session(get_engine()) as session:
        try:
            movement = add(session, command)
        except ValueError as problem:
            raise SystemExit(f"Not saved. {problem}")
        except BelowZero as warning:
            print(f"WARNING: {warning}")
            print("You can't ship bottles you don't have, so a count or a record is probably wrong.")
            if input("Type yes to add it anyway: ").strip().lower() != "yes":
                raise SystemExit("Not saved.")
            movement = add(session, command, confirmed=True)

        sku = movement.item.sku
        after = on_hand(session, sku)
        print(f"{movement.type} {movement.units:+,} {sku} on {movement.moved_on}: {movement.reason}")
        print(f"Entered on {movement.entered_on}")
        print(f"On hand today: {after - movement.units:,} before, {after:,} after")

        if command.practice:
            session.rollback()
            print("Practice only. Nothing was saved.")
        else:
            session.commit()
            print("Saved.")


if __name__ == "__main__":
    main()
