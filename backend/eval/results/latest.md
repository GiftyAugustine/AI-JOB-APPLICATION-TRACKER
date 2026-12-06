# LLM extraction evaluation

- Model: `openai/gpt-oss-20b`
- Date: 2026-12-06 05:20 UTC
- Cases: 10 (evaluated: 10, failed: 0)
- Average latency: 0.8 s per posting

| Field | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| required_skills | 0.93 | 0.83 | 0.88 | 43 | 3 | 9 |
| nice_to_have_skills | 0.95 | 0.95 | 0.95 | 18 | 1 | 1 |
| all_skills | 0.94 | 0.86 | 0.90 | 61 | 4 | 10 |
| languages | 1.00 | 0.87 | 0.93 | 13 | 0 | 2 |

- Company correct: 10/10
- Job title correct: 10/10

## Differences per case

- **001-backend-working-student**: required_skills extra: Testing; languages missed: German
- **002-data-engineering-intern**: perfect
- **003-werkstudent-java-de**: perfect
- **004-ml-working-student**: required_skills missed: Computer Vision, MLflow
- **005-frontend-intern**: perfect
- **006-devops-no-company**: required_skills missed: Bash; required_skills extra: Bash scripting; languages missed: German
- **007-ai-agents-working-student**: required_skills missed: LLMs, LangChain, Prompt Engineering, RAG; required_skills extra: practical experience with LLMs and prompt engineering; nice_to_have_skills missed: Qdrant; nice_to_have_skills extra: vector databases such as Qdrant
- **008-qa-automation**: perfect
- **009-werkstudent-datenanalyse-de**: perfect
- **010-cloud-backend-synonyms**: required_skills missed: Google Cloud, JavaScript
