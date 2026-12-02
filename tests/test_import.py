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
