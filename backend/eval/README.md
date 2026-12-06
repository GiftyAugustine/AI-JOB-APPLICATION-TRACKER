# Evaluation set

Hand-labelled job postings used to measure how accurately the LLM extracts requirements.

## Run it

```bash
docker compose run --rm api python -m eval.run_eval            # all cases
docker compose run --rm api python -m eval.run_eval --limit 2  # quick check
```

Results are written to `results/latest.md` (human-readable) and `results/latest.json`.

## Metrics

For skills and languages: **precision** (of what the LLM listed, how much was correct), **recall** (of what the posting contained, how much the LLM found) and **F1** (their harmonic mean), micro-averaged over all cases.
`all_skills` ignores whether a skill was classed as required or nice-to-have, so comparing it with the two separate lists shows whether errors come from *missing* skills or from *misclassifying* them.
Skill names are normalised before comparison (`Postgres` = `PostgreSQL`), language levels are ignored.

## Labelling guidelines

Consistent labels matter more than anything else; otherwise the metrics measure the labeller, not the model.

1. **Required** = a technology named in the tasks or requirements without a softening word.
2. **Nice to have** = marked as *a plus, nice to have, ideally, preferred, bonus, wünschenswert, von Vorteil*.
3. Use **specific tools and named concepts** (`PyTorch`, `RAG`, `Deep Learning`), not soft skills (`team player`) or degrees.
4. **Languages** = human languages mentioned, including those marked as a plus.
5. **Company** = the hiring company's name as written; empty string if not named (e.g. recruiter postings).
6. **Job title** = as written; gender tags like `(m/f/d)` are ignored during comparison.

## Add a case

Copy an existing file in `cases/`, give it the next number, set `"source"` (`"synthetic"` or `"real"`), paste the posting text and label it following the rules above. Then run the tests: `test_evaluation.py` checks every case file is valid.
