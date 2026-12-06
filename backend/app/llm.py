"""
The LLM client: sends a job posting to the model and gets back validated,
structured requirements.

THREE LAYERS OF SAFETY, because LLM output can't be trusted blindly:
1. Strict structured output: we send our JSON schema and the provider
   constrains the model to produce JSON that matches it.
2. Pydantic validation: we still validate the reply ourselves. If the
   provider ever misbehaves (or we switch to one without strict mode),
   bad data never enters our app.
3. One retry: if the reply is invalid, try once more before giving up.

WHY THE "OpenAI-compatible" API: Groq, OpenAI, Gemini and others accept the
same request format. We use the official `openai` Python library and just
point base_url at the provider. Switching provider = changing 3 settings.
"""
from openai import OpenAI, OpenAIError
from pydantic import ValidationError

from app.config import Settings
from app.schemas import JobRequirements

# The "system" message sets the model's task and rules for every request.
# Clear, specific rules give much more consistent results than a vague ask.
# Version 2: rules added after the first evaluation run showed three error
# patterns (phrases instead of skill names, technologies outside the
# requirements section missed, optional languages skipped).
# NOTE: the examples are deliberately NOT taken from the evaluation cases.
# Copying test postings into the prompt would make the scores look better
# without making the model better ("data leakage").
SYSTEM_PROMPT = """You extract structured requirements from job postings.

Rules:
- Use ONLY information stated in the posting. Never guess or add skills.
- Read the WHOLE posting: tasks, tech stack and requirements. A technology named
  anywhere is required, unless it is marked as optional (see nice_to_have_skills).
- Each skill is a SHORT name (usually 1-3 words) of a technology, tool, framework,
  programming language or named method. Never copy a phrase or sentence.
  Split phrases into separate skills, for example:
    "hands-on experience with Kafka and stream processing" -> "Kafka", "Stream Processing"
    "a message broker such as RabbitMQ" -> "RabbitMQ"
    "PowerShell scripting" -> "PowerShell"
    "TS/React" -> "TypeScript", "React"
  Write out abbreviations of products: "AWS" stays, but "MSSQL" -> "Microsoft SQL Server".
- Do NOT list generic activities ("Testing", "Debugging", "Documentation"),
  soft skills ("teamwork"), degrees or years of experience.
- required_skills: everything not marked as optional.
- nice_to_have_skills: marked as a plus, nice to have, preferred, ideally, bonus,
  wünschenswert or von Vorteil.
- languages: EVERY human language mentioned, including ones marked as a plus,
  with the level if stated (e.g. "English (C1)", "German (B1)").
- If a text field is not stated, use an empty string. If a list has no items, use [].
- The posting may be in English or German; always answer in English.
Return only the JSON object."""


class LLMError(Exception):
    """Raised when we couldn't get a valid answer from the LLM."""


class LLMClient:
    def __init__(self, api_key: str, base_url: str, model: str, client: OpenAI | None = None):
        # `client` can be passed in by tests (a fake), so tests never call the
        # real API. In normal use we create the real one.
        # timeout: never let a slow provider hang our request forever.
        self.client = client or OpenAI(api_key=api_key, base_url=base_url, timeout=30)
        self.model = model

    def extract_requirements(self, posting_text: str) -> JobRequirements:
        last_error: Exception | None = None

        for _attempt in range(2):  # first try + one retry
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    temperature=0,  # as deterministic as possible: extraction, not creativity
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": posting_text},
                    ],
                    # Structured output: the schema comes straight from our Pydantic class
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": "job_requirements",
                            "strict": True,
                            "schema": JobRequirements.model_json_schema(),
                        },
                    },
                )
            except OpenAIError as error:
                # Network problem, wrong key, rate limit ... -> no point retrying blindly
                raise LLMError(f"LLM request failed: {error}") from error

            content = response.choices[0].message.content or ""
            try:
                # Parse the JSON string AND check it against the schema in one step
                return JobRequirements.model_validate_json(content)
            except ValidationError as error:
                last_error = error  # invalid reply -> loop and retry once

        raise LLMError("LLM returned invalid data twice") from last_error


def build_llm_client(settings: Settings) -> LLMClient:
    return LLMClient(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.llm_model,
    )
