"""Run the SQL queries or the booking scenario against a fresh SQLite database."""
import argparse
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3

BASE = Path(__file__).resolve().parent
DEFAULT_START = "2026-12-07 18:00:00"
DEFAULT_DURATION = 60


def load_queries():
    return [
        query.strip()
        for query in (BASE / "queries.sql").read_text(encoding="utf-8").split(";")
        if query.strip()
    ]


def run_queries(db, queries, number, slot):
    for index, query in enumerate(queries, 1):
        if number is not None and number != index:
            continue
        cursor = db.execute(query, slot if index == 1 else {})
        print(f"Q{index}: " + " | ".join(column[0] for column in cursor.description))
        for row in cursor:
            print(" | ".join(str(value) for value in row))


def create_booking(db, user_id, computer_id, starts_at, duration_minutes):
    with db:
        db.execute("BEGIN IMMEDIATE")
        cursor = db.execute(
            """
            INSERT INTO bookings(user_id, computer_id, starts_at, duration_minutes, total_kzt, status)
            SELECT ?, c.id, ?, ?, t.rate_per_minute * ?, 'confirmed'
            FROM computers c JOIN tariffs t ON t.id = c.tariff_id
            WHERE c.id = ?
            """,
            (user_id, starts_at, duration_minutes, duration_minutes, computer_id),
        )
        if cursor.rowcount != 1:
            raise LookupError("Computer does not exist")
        return db.execute(
            "SELECT id, total_kzt FROM bookings WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()


def run_booking_demo(db, availability_query):
    slot = {"starts_at": DEFAULT_START, "duration_minutes": DEFAULT_DURATION}
    print("SQLite · PC-02 · 07.12.2026 · 18:00–19:00")
    print()

    def show_available():
        computers = db.execute(availability_query, slot)
        prices = (f"{code} ({price} ₸)" for _, code, _, _, price in computers)
        print("   Бос компьютерлер: " + ", ".join(prices))

    print("1. Бос орындарды іздеу (SELECT)")
    show_available()

    booking_id, total = create_booking(db, 1, 2, DEFAULT_START, DEFAULT_DURATION)
    print(f"2. PC-02 брондалды (INSERT): №{booking_id}, {total} ₸")
    show_available()

    try:
        create_booking(db, 2, 2, DEFAULT_START, DEFAULT_DURATION)
    except sqlite3.IntegrityError as error:
        if str(error) != "booking_conflict":
            raise
        print("3. Екінші клиентке сол уақыт берілмеді (booking_conflict)")
    else:
        raise RuntimeError("Expected SQLite to reject the overlapping booking")

    with db:
        db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
    print(f"4. Бірінші брондаудың күші жойылды (№{booking_id}, UPDATE → cancelled)")
    show_available()

    next_id, total = create_booking(db, 2, 2, DEFAULT_START, DEFAULT_DURATION)
    print(f"5. PC-02 екінші клиентке брондалды (INSERT): №{next_id}, {total} ₸")
    show_available()


def main():
    queries = load_queries()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default=":memory:", help="New DB path (default: in-memory)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--query", type=int, choices=range(1, len(queries) + 1), help="Run only one SQL query")
    mode.add_argument("--booking-demo", action="store_true", help="Show booking, conflict and cancellation in memory")
    parser.add_argument("--start", metavar="YYYY-MM-DD HH:MM", help="Local start time for Q1")
    parser.add_argument("--minutes", type=int, help="Q1 duration in minutes (15–360, in steps of 15)")
    args = parser.parse_args()

    custom_slot = args.start is not None or args.minutes is not None
    if custom_slot and (args.booking_demo or args.query not in (None, 1)):
        parser.error("--start and --minutes apply only to Q1")
    if args.booking_demo and args.database != ":memory:":
        parser.error("--booking-demo uses an in-memory database")
    minutes = DEFAULT_DURATION if args.minutes is None else args.minutes
    if not 15 <= minutes <= 360 or minutes % 15:
        parser.error("--minutes must be 15–360 in steps of 15")
    starts_at = DEFAULT_START
    if args.start is not None:
        try:
            start = datetime.strptime(args.start, "%Y-%m-%d %H:%M")
            start + timedelta(minutes=minutes)
            starts_at = start.isoformat(sep=" ", timespec="seconds")
        except (ValueError, OverflowError):
            parser.error("--start must be a valid date and time in YYYY-MM-DD HH:MM format")

    if args.database != ":memory:":
        try:
            Path(args.database).touch(exist_ok=False)
        except OSError as error:
            parser.error(f"Cannot create a new database file: {error}")

    slot = {"starts_at": starts_at, "duration_minutes": minutes}
    with closing(sqlite3.connect(args.database)) as db:
        db.executescript((BASE / "schema.sql").read_text(encoding="utf-8"))
        if args.booking_demo:
            run_booking_demo(db, queries[0])
        else:
            run_queries(db, queries, args.query, slot)


if __name__ == "__main__":
    main()
