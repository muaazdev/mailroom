from mailroom.subscribers import validate_rows

SIGNUPS = "data/new-signups.csv"


def test_the_model_accepts_maria_sara_tom_and_ines() -> None:
    accepted, _ = validate_rows(SIGNUPS)
    assert [s.first_name for s in accepted] == ["Maria", "Sara", "Tom", "Ines"]


def test_the_model_rejects_omar_lena_kofi_and_hana_with_their_field() -> None:
    _, rejected = validate_rows(SIGNUPS)
    assert [(r.name, r.field) for r in rejected] == [
        ("Omar Farooq", "email"),
        ("Lena Weber", "consent"),
        ("Kofi Mensah", "group"),
        ("Hana Sato", "joined_on"),
    ]


def test_our_rules_reject_sara_for_gmail_and_tom_for_joining_after_the_run_date() -> None:
    from datetime import date

    from mailroom.subscribers import apply_our_rules

    accepted, _ = validate_rows(SIGNUPS)
    kept, refused = apply_our_rules(accepted, run_date=date(2026, 11, 20))
    assert [s.first_name for s in kept] == ["Maria", "Ines"]
    assert [(r.name, r.field) for r in refused] == [("Sara Ali", "email"), ("Tom Lee", "joined_on")]


def test_an_example_org_address_is_refused_by_our_rules() -> None:
    from datetime import date

    from mailroom.subscribers import Subscriber, apply_our_rules

    org = Subscriber(
        first_name="Ann", last_name="Org", email="ann@example.org",
        group="tea-curious", joined_on=date(2026, 11, 1), consent="waitlist form",
    )
    kept, refused = apply_our_rules([org], run_date=date(2026, 11, 20))
    assert kept == [] and refused[0].field == "email"
