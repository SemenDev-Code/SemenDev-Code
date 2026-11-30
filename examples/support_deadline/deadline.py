import argparse
from datetime import date, datetime, time, timedelta


OPEN = time(9)
CLOSE = time(17)


def deadline(received, minutes, holidays=()):
    if received.tzinfo is not None:
        raise ValueError("use local office time without a UTC offset")
    if type(minutes) is not int or minutes < 0:
        raise ValueError("minutes must be a nonnegative whole number")
    if minutes == 0:
        return received

    holidays = set(holidays)
    cursor = received
    remaining = timedelta(minutes=minutes)
    while True:
        day = cursor.date()
        if day.weekday() < 5 and day not in holidays:
            start = max(cursor, datetime.combine(day, OPEN))
            end = datetime.combine(day, CLOSE)
            if start < end:
                available = end - start
                if remaining <= available:
                    return start + remaining
                remaining -= available
        cursor = datetime.combine(day + timedelta(days=1), OPEN)


def main():
    parser = argparse.ArgumentParser(description="Add support minutes in local office time.")
    parser.add_argument("received", type=datetime.fromisoformat)
    parser.add_argument("minutes", type=int)
    parser.add_argument("--holiday", action="append", type=date.fromisoformat, default=[])
    args = parser.parse_args()
    try:
        result = deadline(args.received, args.minutes, args.holiday)
    except (ValueError, OverflowError) as error:
        parser.error(str(error))
    print(result.isoformat(timespec="seconds"))


if __name__ == "__main__":
    main()
