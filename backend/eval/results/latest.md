# LLM extraction evaluation

- Model: `openai/gpt-oss-120b`
- Date: 2026-12-06 22:15 UTC
- Cases: 10 (evaluated: 10, failed: 0)
- Average latency: 1.3 s per posting


| Field | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| required_skills | 0.98 | 0.94 | 0.96 | 49 | 1 | 3 |
| nice_to_have_skills | 0.86 | 0.95 | 0.90 | 18 | 3 | 1 |
| all_skills | 0.94 | 0.94 | 0.94 | 67 | 4 | 4 |
| languages | 1.00 | 1.00 | 1.00 | 15 | 0 | 0 |

- Company correct: 10/10
- Job title correct: 10/10

## Differences per case

- **001-backend-working-student**: perfect
- **002-data-engineering-intern**: perfect
- **003-werkstudent-java-de**: perfect
- **004-ml-working-student**: nice_to_have_skills missed: Hugging Face Transformers; nice_to_have_skills extra: Hugging Face, Transformers
- **005-frontend-intern**: perfect
- **006-devops-no-company**: perfect
- **007-ai-agents-working-student**: required_skills missed: LangChain, RAG; required_skills extra: Retrieval-Augmented Generation; nice_to_have_skills extra: Vector Databases
- **008-qa-automation**: perfect
- **009-werkstudent-datenanalyse-de**: perfect
- **010-cloud-backend-synonyms**: required_skills missed: Google Cloud
