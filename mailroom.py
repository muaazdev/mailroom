"""Mailroom: reads the Steep Club subscribers, checks an issue, and sends it."""
import csv
import sys


def read_subscribers(path):
    """Read the subscribers file and return one dictionary per row."""
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def count_by_group(subscribers):
    """Count how many subscribers are in each group."""
    counts = {}
    for subscriber in subscribers:
        group = subscriber["group"]
        counts[group] = counts.get(group, 0) + 1
    return counts


def count_consented(subscribers):
    """Count the subscribers whose consent is not empty."""
    return len([s for s in subscribers if s["consent"].strip()])


def show_subscribers(path):
    subscribers = read_subscribers(path)
    print(f"Subscribers: {len(subscribers)}")
    for group, count in count_by_group(subscribers).items():
        print(f"  {group}: {count}")
    print(f"Gave consent: {count_consented(subscribers)}")


def main(args):
    if args and args[0] == "subscribers":
        show_subscribers("data/subscribers.csv")
    else:
        print("Usage: uv run mailroom.py subscribers")


if __name__ == "__main__":
    main(sys.argv[1:])
