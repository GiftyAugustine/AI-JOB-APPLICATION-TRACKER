# LLM extraction evaluation

- Model: `openai/gpt-oss-20b`
- Date: 2026-12-06 05:28 UTC
- Cases: 10 (evaluated: 10, failed: 0)
- Average latency: 3.3 s per posting

| Field | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| required_skills | 1.00 | 0.96 | 0.98 | 50 | 0 | 2 |
| nice_to_have_skills | 0.95 | 1.00 | 0.97 | 19 | 1 | 0 |
| all_skills | 0.99 | 0.97 | 0.98 | 69 | 1 | 2 |
| languages | 1.00 | 1.00 | 1.00 | 15 | 0 | 0 |

- Company correct: 10/10
- Job title correct: 10/10

## Differences per case

- **001-backend-working-student**: perfect
- **002-data-engineering-intern**: perfect
- **003-werkstudent-java-de**: perfect
- **004-ml-working-student**: required_skills missed: Computer Vision
- **005-frontend-intern**: perfect
- **006-devops-no-company**: perfect
- **007-ai-agents-working-student**: nice_to_have_skills extra: Vector Databases
- **008-qa-automation**: perfect
- **009-werkstudent-datenanalyse-de**: perfect
- **010-cloud-backend-synonyms**: required_skills missed: JavaScript
