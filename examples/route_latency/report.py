import argparse
import json
from collections import Counter, defaultdict


def summarize(lines):
    timings = defaultdict(list)
    failures = Counter()
    rejected = 0

    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            rejected += 1
            continue

        if not isinstance(row, dict):
            rejected += 1
            continue
        route, duration, status = row.get("route"), row.get("ms"), row.get("status")
        if (not isinstance(route, str) or not route.startswith("/")
                or type(duration) is not int or duration < 0
                or type(status) is not int or not 100 <= status <= 599):
            rejected += 1
            continue
        timings[route].append(duration)
        failures[route] += status >= 500

    report = {}
    for route in sorted(timings):
        samples = timings[route]
        samples.sort()
        rank = (95 * len(samples) + 99) // 100
        report[route] = (len(samples), failures[route], samples[rank - 1])
    return report, rejected


def main():
    parser = argparse.ArgumentParser(description="Summarize request latency by route.")
    parser.add_argument("log")
    args = parser.parse_args()
    try:
        with open(args.log, encoding="utf-8") as lines:
            report, rejected = summarize(lines)
    except (OSError, UnicodeError) as error:
        parser.error(str(error))

    print("route\trequests\t5xx\tp95_ms")
    for route, (requests, errors, p95) in report.items():
        print(f"{route}\t{requests}\t{errors}\t{p95}")
    print(f"Rejected lines: {rejected}")


if __name__ == "__main__":
    main()
