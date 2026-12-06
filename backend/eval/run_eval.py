"""
Evaluate the REAL LLM against the hand-labelled cases in eval/cases/.

Run (from the project folder):
    docker compose run --rm api python -m eval.run_eval
Options:
    --delay 3     seconds to wait between requests (free tiers have rate limits)
    --limit 3     only run the first 3 cases (quick check)

Output: a table in the terminal, plus eval/results/latest.md and latest.json
(saved to your laptop through the volume in docker-compose.yml).

Unlike the pytest tests, this calls the real API: it needs LLM_API_KEY,
takes time, and the result can vary slightly between runs.
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from app.config import get_settings
from app.evaluation import (
    Counts,
    compare_lists,
    normalize_language,
    normalize_text,
    normalize_title,
)
from app.llm import LLMError, build_llm_client
from app.skills import normalize_skill

# Path(__file__).parent = the folder this script is in (eval/)
CASES_DIR = Path(__file__).parent / "cases"
RESULTS_DIR = Path(__file__).parent / "results"

LIST_FIELDS = ["required_skills", "nice_to_have_skills", "all_skills", "languages"]


def load_cases() -> list[dict]:
    """Every *.json file in eval/cases/, sorted by name (001, 002, ...)."""
    return [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(CASES_DIR.glob("*.json"))
    ]


def evaluate_case(case: dict, result) -> dict:
    """Compare one LLM result with the expected labels."""
    exp = case["expected"]
    comparisons = {
        "required_skills": compare_lists(
            exp["required_skills"], result.required_skills, normalize_skill
        ),
        "nice_to_have_skills": compare_lists(
            exp["nice_to_have_skills"], result.nice_to_have_skills, normalize_skill
        ),
        # all_skills ignores WHICH list a skill was put in. Comparing it with
        # the two above tells us: is the LLM missing skills (low all_skills),
        # or finding them but putting them in the wrong list?
        "all_skills": compare_lists(
            exp["required_skills"] + exp["nice_to_have_skills"],
            result.required_skills + result.nice_to_have_skills,
            normalize_skill,
        ),
        "languages": compare_lists(exp["languages"], result.languages, normalize_language),
    }
    return {
        "id": case["id"],
        "comparisons": comparisons,
        "company_ok": normalize_text(exp["company"]) == normalize_text(result.company),
        "title_ok": normalize_title(exp["job_title"]) == normalize_title(result.job_title),
        "predicted": result.model_dump(),
    }


def build_report(model: str, n_cases: int, totals, company, title, failures, latencies, rows) -> str:
    """Build the Markdown report (shown in the terminal and saved to a file)."""
    evaluated = n_cases - len(failures)
    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    lines = [
        "# LLM extraction evaluation",
        "",
        f"- Model: `{model}`",
        f"- Date: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
        f"- Cases: {n_cases} (evaluated: {evaluated}, failed: {len(failures)})",
        f"- Average latency: {avg_latency:.1f} s per posting",
        "",
    ]
    if evaluated == 0:
        # Without any evaluated case the metrics would show a misleading 1.00
        lines += ["", "**No cases were evaluated, so there are no metrics.**"]
        if failures:
            lines += ["", f"Failed cases (LLM error): {', '.join(failures)}"]
        return "\n".join(lines) + "\n"
    lines += [
        "",
        "| Field | Precision | Recall | F1 | TP | FP | FN |",
        "|---|---|---|---|---|---|---|",
    ]
    for name in LIST_FIELDS:
        c: Counts = totals[name]
        lines.append(
            f"| {name} | {c.precision:.2f} | {c.recall:.2f} | {c.f1:.2f} | {c.tp} | {c.fp} | {c.fn} |"
        )
    lines += [
        "",
        f"- Company correct: {company}/{evaluated}",
        f"- Job title correct: {title}/{evaluated}",
    ]
    if failures:
        lines += ["", f"Failed cases (LLM error): {', '.join(failures)}"]

    # The most useful part for improving the system: WHAT went wrong, per case.
    lines += ["", "## Differences per case", ""]
    for row in rows:
        problems = []
        for name in ["required_skills", "nice_to_have_skills", "languages"]:
            comp = row["comparisons"][name]
            if comp.missed:
                problems.append(f"{name} missed: {', '.join(comp.missed)}")
            if comp.extra:
                problems.append(f"{name} extra: {', '.join(comp.extra)}")
        if not row["company_ok"]:
            problems.append(f"company: got '{row['predicted']['company']}'")
        if not row["title_ok"]:
            problems.append(f"title: got '{row['predicted']['job_title']}'")
        lines.append(f"- **{row['id']}**: " + ("; ".join(problems) if problems else "perfect"))
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate LLM requirement extraction")
    parser.add_argument("--delay", type=float, default=3.0, help="seconds between requests")
    parser.add_argument("--limit", type=int, default=None, help="only run the first N cases")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.llm_api_key:
        sys.exit("LLM_API_KEY is not set. Add it to backend/.env first.")

    llm = build_llm_client(settings)
    cases = load_cases()[: args.limit]
    print(f"Evaluating {len(cases)} cases with model {settings.llm_model} ...\n")

    totals = {name: Counts() for name in LIST_FIELDS}
    company_correct = title_correct = 0
    failures: list[str] = []
    latencies: list[float] = []
    rows: list[dict] = []

    for i, case in enumerate(cases):
        if i > 0:
            time.sleep(args.delay)  # be polite to the free tier's rate limit

        start = time.perf_counter()  # perf_counter = precise timer for durations
        try:
            result = llm.extract_requirements(case["posting"])
        except LLMError as error:
            print(f"  {case['id']}: FAILED ({error})")
            failures.append(case["id"])
            continue
        latency = time.perf_counter() - start
        latencies.append(latency)

        row = evaluate_case(case, result)
        rows.append(row)
        for name in LIST_FIELDS:
            totals[name].add(row["comparisons"][name].counts)
        company_correct += row["company_ok"]  # True counts as 1, False as 0
        title_correct += row["title_ok"]
        print(f"  {case['id']}: done in {latency:.1f} s")

    report = build_report(
        settings.llm_model, len(cases), totals, company_correct, title_correct,
        failures, latencies, rows,
    )
    print("\n" + report)

    # Save results: Markdown for humans (README), JSON for later comparison
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "latest.md").write_text(report, encoding="utf-8")
    # Also keep a timestamped copy, so earlier runs aren't overwritten and you
    # can compare "before" and "after" a change.
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M")
    (RESULTS_DIR / f"{stamp}.md").write_text(report, encoding="utf-8")
    summary = {
        "model": settings.llm_model,
        "cases": len(cases),
        "failed": failures,
        "metrics": {
            name: {"precision": c.precision, "recall": c.recall, "f1": c.f1}
            for name, c in totals.items()
        },
        "predictions": {row["id"]: row["predicted"] for row in rows},
    }
    (RESULTS_DIR / "latest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved latest.md, latest.json and {stamp}.md in {RESULTS_DIR}")


# Only run main() when the file is executed, not when it is imported (e.g. by tests)
if __name__ == "__main__":
    main()
