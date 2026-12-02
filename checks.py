"""My expected answers, written before the code."""
from datetime import date

from mailroom import count_by_group, count_consented, joined_since, next_send, read_subscribers

subscribers = read_subscribers("data/subscribers.csv")

assert len(subscribers) == 24, len(subscribers)
assert count_by_group(subscribers) == {"tea-curious": 8, "gift-buyers": 8, "daily-drinkers": 8}
assert count_consented(subscribers) == 24

run_date = date(2026, 11, 20)
new = joined_since(subscribers, run_date, 30)
assert len(new) == 7, len(new)
assert "Amara" in [s["first_name"] for s in new]  # joined 2026-10-21: counts

assert next_send(date(2026, 11, 20)) == date(2026, 12, 7)
assert next_send(date(2026, 12, 7)) == date(2027, 1, 4)

print("All checks pass.")
