"""Unit tests for skill normalisation and matching (no HTTP, no database)."""
from app.skills import compute_match, dedupe_skills, normalize_skill


def test_normalize_case_and_whitespace():
    assert normalize_skill("  Python  ") == "python"
    assert normalize_skill("Machine   Learning") == "machine learning"


def test_normalize_synonyms():
    assert normalize_skill("Postgres") == normalize_skill("PostgreSQL")
    assert normalize_skill("JS") == normalize_skill("JavaScript")
    assert normalize_skill("k8s") == normalize_skill("Kubernetes")
    assert normalize_skill("Bash scripting") == normalize_skill("Bash")


def test_dedupe_keeps_first_spelling_and_order():
    assert dedupe_skills(["Python", "Docker", "python ", "Postgres", "PostgreSQL"]) == [
        "Python",
        "Docker",
        "Postgres",
    ]


def test_compute_match_score_and_lists():
    match = compute_match(
        required=["Python", "SQL", "Docker", "Kubernetes"],
        nice_to_have=["AWS", "React"],
        user_skills=["python", "Postgres", "SQL", "docker", "aws"],
    )
    # 3/4 required, 1/2 nice: (2*3 + 1) / (2*4 + 2) = 7/10
    assert match.score == 70
    assert match.missing_required == ["Kubernetes"]
    assert match.matched_nice_to_have == ["AWS"]
    assert match.missing_nice_to_have == ["React"]


def test_synonym_counts_as_match():
    match = compute_match(required=["PostgreSQL"], nice_to_have=[], user_skills=["Postgres"])
    assert match.score == 100


def test_skill_in_both_lists_counts_as_required_only():
    match = compute_match(required=["Python"], nice_to_have=["python"], user_skills=[])
    assert match.missing_required == ["Python"]
    assert match.missing_nice_to_have == []


def test_no_skills_in_posting_gives_no_score():
    assert compute_match(required=[], nice_to_have=[], user_skills=["Python"]).score is None
