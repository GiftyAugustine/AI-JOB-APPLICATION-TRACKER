"""
Skill normalisation and matching. Pure functions: no database, no LLM,
so they are easy to unit-test.

THE PROBLEM: the same skill is written in many ways.
"PostgreSQL", "Postgres", "postgresql " and "Postgre SQL" should all match.
A plain string comparison would say they're different, and the app would
wrongly tell you that you're missing a skill you have.

THE SOLUTION: turn every name into one canonical form before comparing.
"""
from collections.abc import Iterable

from app.schemas import SkillMatch

# Different spellings -> one canonical name (all lowercase).
# Keys must already be lowercase with single spaces.
# Extend this list whenever you notice a missed match (a good thing to
# mention in an interview: "the evaluation set showed X, so I added Y").
SYNONYMS: dict[str, str] = {
    "postgres": "postgresql",
    "postgre sql": "postgresql",
    "psql": "postgresql",
    "js": "javascript",
    "ecmascript": "javascript",
    "ts": "typescript",
    "py": "python",
    "python3": "python",
    "python 3": "python",
    "reactjs": "react",
    "react.js": "react",
    "node": "node.js",
    "nodejs": "node.js",
    "golang": "go",
    "k8s": "kubernetes",
    "ml": "machine learning",
    "dl": "deep learning",
    "ai": "artificial intelligence",
    "nlp": "natural language processing",
    "llm": "llms",
    "large language models": "llms",
    "amazon web services": "aws",
    "gcp": "google cloud",
    "google cloud platform": "google cloud",
    "ms azure": "azure",
    "microsoft azure": "azure",
    "c sharp": "c#",
    "cpp": "c++",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "ci / cd": "ci/cd",
    "cicd": "ci/cd",
    "ci-cd": "ci/cd",
    "rest": "rest apis",
    "rest api": "rest apis",
    "restful apis": "rest apis",
    "github action": "github actions",
    "docker compose": "docker",
    "bash scripting": "bash",
    "shell scripting (bash)": "bash",
    "sql server": "microsoft sql server",
    "mssql": "microsoft sql server",
}


def normalize_skill(name: str) -> str:
    """'  PostgreSQL ' -> 'postgresql',  'Postgres' -> 'postgresql'."""
    # .split() + " ".join(...) collapses any run of spaces/tabs into one space
    key = " ".join(name.strip().lower().split())
    return SYNONYMS.get(key, key)


def dedupe_skills(names: Iterable[str]) -> list[str]:
    """Remove duplicates by their normalised form, keeping the first spelling.

    ["Python", "python", "Docker"] -> ["Python", "Docker"]
    A set remembers what we've seen; the list keeps the original order.
    """
    seen: set[str] = set()
    result: list[str] = []
    for name in names:
        key = normalize_skill(name)
        if key and key not in seen:
            seen.add(key)
            result.append(name.strip())
    return result


def compute_match(
    required: list[str], nice_to_have: list[str], user_skills: Iterable[str]
) -> SkillMatch:
    """Compare the posting's skills with the user's skills.

    Score: required skills count double, because missing a must-have matters
    more than missing a nice-to-have.
        score = (2 * matched_required + matched_nice) / (2 * total_required + total_nice)
    Example: 3 of 4 required, 1 of 2 nice -> (6 + 1) / (8 + 2) = 70.
    """
    user_set = {normalize_skill(s) for s in user_skills}  # set: fast "in" checks

    required = dedupe_skills(required)
    # A skill listed as required AND nice-to-have only counts as required.
    required_keys = {normalize_skill(s) for s in required}
    nice_to_have = [s for s in dedupe_skills(nice_to_have) if normalize_skill(s) not in required_keys]

    matched_req = [s for s in required if normalize_skill(s) in user_set]
    missing_req = [s for s in required if normalize_skill(s) not in user_set]
    matched_nice = [s for s in nice_to_have if normalize_skill(s) in user_set]
    missing_nice = [s for s in nice_to_have if normalize_skill(s) not in user_set]

    max_points = 2 * len(required) + len(nice_to_have)
    if max_points == 0:
        score = None
    else:
        score = round(100 * (2 * len(matched_req) + len(matched_nice)) / max_points)

    return SkillMatch(
        score=score,
        matched_required=matched_req,
        missing_required=missing_req,
        matched_nice_to_have=matched_nice,
        missing_nice_to_have=missing_nice,
    )
