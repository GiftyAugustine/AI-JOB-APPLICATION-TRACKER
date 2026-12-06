"""
Tests for the evaluation metrics, and a check that every case file is valid.

The dataset check matters: a typo in a hand-written JSON file would otherwise
only show up as a crash in the middle of an evaluation run.
"""
import pytest

from app.evaluation import (
    Counts,
    compare_lists,
    normalize_language,
    normalize_title,
)
from app.schemas import PostingInput
from app.skills import normalize_skill
from eval.run_eval import load_cases

# ---------- metrics ----------


def test_precision_recall_f1_example():
    # The example from the docstring: expected {Python, SQL, Docker}, got {Python, SQL, AWS}
    result = compare_lists(["Python", "SQL", "Docker"], ["python", "SQL", "AWS"], normalize_skill)
    assert (result.counts.tp, result.counts.fp, result.counts.fn) == (2, 1, 1)
    assert result.counts.precision == pytest.approx(2 / 3)
    assert result.counts.recall == pytest.approx(2 / 3)
    assert result.missed == ["Docker"]
    assert result.extra == ["AWS"]


def test_synonyms_count_as_correct():
    result = compare_lists(["PostgreSQL", "Kubernetes"], ["Postgres", "k8s"], normalize_skill)
    assert result.counts.f1 == 1.0


def test_empty_lists_are_perfect():
    counts = compare_lists([], [], normalize_skill).counts
    assert (counts.precision, counts.recall) == (1.0, 1.0)


def test_counts_add_up_micro_average():
    total = Counts()
    total.add(Counts(tp=8, fp=2, fn=0))
    total.add(Counts(tp=1, fp=0, fn=1))
    assert total.precision == pytest.approx(9 / 11)
    assert total.recall == pytest.approx(9 / 10)


def test_normalize_language_ignores_level():
    assert normalize_language("German (B2)") == "german"
    assert normalize_language("Englisch") == "english"
    assert normalize_language("English - fluent") == "english"


def test_normalize_title_removes_gender_tags():
    assert normalize_title("Werkstudent Datenanalyse (m/w/d)") == "werkstudent datenanalyse"
    assert normalize_title("Working Student DevOps (all genders)") == "working student devops"


# ---------- dataset ----------

CASES = load_cases()


def test_dataset_is_not_empty():
    assert len(CASES) >= 10


def test_case_ids_are_unique():
    ids = [case["id"] for case in CASES]
    assert len(ids) == len(set(ids))


# parametrize: runs this test once per case, so a bad file is named in the output
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case_file_is_valid(case):
    expected = case["expected"]
    assert set(expected) == {
        "job_title", "company", "required_skills", "nice_to_have_skills", "languages"
    }
    assert case["source"] in {"synthetic", "real"}
    # The posting must be accepted by the real API endpoint too
    PostingInput(text=case["posting"])
    # A skill can't be both required and nice-to-have
    required = {normalize_skill(s) for s in expected["required_skills"]}
    nice = {normalize_skill(s) for s in expected["nice_to_have_skills"]}
    assert not required & nice
