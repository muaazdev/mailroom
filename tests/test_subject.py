from mailroom.checks import check_subject
from mailroom.issue import Issue


def issue(subject_line: str) -> Issue:
    return Issue(f"{subject_line}\nPreview: A short preview.\n\nHi {{{{first_name}}}},\n")


def test_a_short_subject_has_no_problems() -> None:
    assert check_subject(issue("Subject: The Steep Club opens Monday")) == []


def test_a_subject_of_exactly_50_characters_has_no_problems() -> None:
    assert check_subject(issue("Subject: Your Steep Club box ships on Monday with new teas.")) == []


def test_a_subject_of_51_characters_is_too_long() -> None:
    problems = check_subject(issue("Subject: Your Steep Club box ships on Monday with fresh teas"))
    assert len(problems) == 1
    assert "too long" in problems[0]


def test_an_empty_subject_is_a_problem() -> None:
    problems = check_subject(issue("Subject:"))
    assert len(problems) == 1
    assert "empty" in problems[0]


def test_a_subject_of_only_spaces_is_empty() -> None:
    problems = check_subject(issue("Subject:    "))
    assert len(problems) == 1
    assert "empty" in problems[0]


def test_an_issue_without_a_subject_line_is_a_problem() -> None:
    problems = check_subject(Issue("Preview: A short preview.\n\nHi {{first_name}},\n"))
    assert len(problems) == 1
    assert "missing" in problems[0]


def test_length_counts_what_len_counts_so_a_skin_tone_emoji_is_two() -> None:
    # A reader sees 50 characters here, but len() counts 51: the emoji is two code points.
    subject = "👍🏽 " + "a" * 48
    assert len(subject) == 51
    problems = check_subject(issue(f"Subject: {subject}"))
    assert len(problems) == 1
    assert "too long" in problems[0]
