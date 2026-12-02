"""My expected answers, written before the code."""
from mailroom import count_by_group, count_consented, read_subscribers

subscribers = read_subscribers("data/subscribers.csv")

assert len(subscribers) == 24, len(subscribers)
assert count_by_group(subscribers) == {"tea-curious": 8, "gift-buyers": 8, "daily-drinkers": 8}
assert count_consented(subscribers) == 24

print("All checks pass.")
