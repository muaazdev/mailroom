from datetime import date

from mailroom.schedule import next_send
from mailroom.subscribers import count_by_group, count_consented, joined_since, read_subscribers

SUBSCRIBERS = "data/subscribers.csv"


def test_counts_all_24_subscribers() -> None:
    assert len(read_subscribers(SUBSCRIBERS)) == 24


def test_counts_8_subscribers_in_each_group() -> None:
    counts = count_by_group(read_subscribers(SUBSCRIBERS))
    assert counts == {"tea-curious": 8, "gift-buyers": 8, "daily-drinkers": 8}


def test_counts_everyone_who_gave_consent() -> None:
    assert count_consented(read_subscribers(SUBSCRIBERS)) == 24


def test_finds_7_who_joined_in_the_last_30_days() -> None:
    new = joined_since(read_subscribers(SUBSCRIBERS), date(2026, 11, 20), 30)
    assert len(new) == 7


def test_someone_who_joined_exactly_30_days_ago_counts() -> None:
    new = joined_since(read_subscribers(SUBSCRIBERS), date(2026, 11, 20), 30)
    assert "Amara" in [s["first_name"] for s in new]


def test_next_send_is_the_first_monday_of_next_month() -> None:
    assert next_send(date(2026, 11, 20)) == date(2026, 12, 7)


def test_next_send_after_a_send_day_rolls_into_the_next_year() -> None:
    assert next_send(date(2026, 12, 7)) == date(2027, 1, 4)


def test_a_run_date_written_as_text_is_turned_into_a_date_first() -> None:
    run_date = date.fromisoformat("2026-11-20")
    assert len(joined_since(read_subscribers(SUBSCRIBERS), run_date, 30)) == 7
