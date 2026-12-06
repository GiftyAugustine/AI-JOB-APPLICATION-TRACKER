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
import logging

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


logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Raised when we couldn't get a valid answer from the LLM."""


# Used only in the fallback attempt (JSON mode), where the provider doesn't
# enforce the schema: we describe it in words instead. Pydantic still validates.
SCHEMA_HINT = """

Return a JSON object with exactly these keys and nothing else:
job_title (string), company (string), location (string), working_hours (string),
languages (array of strings), required_skills (array of strings),
nice_to_have_skills (array of strings)."""


def _is_generation_failure(error: OpenAIError) -> bool:
    """True if the provider rejected the JSON the MODEL generated (worth retrying),
    as opposed to a problem with our request, key or quota (not worth retrying).

    Groq answers 400 "Failed to validate JSON" (code json_validate_failed) when
    the model's output breaks the strict schema.
    """
    if getattr(error, "status_code", None) != 400:
        return False
    return (
        getattr(error, "code", None) == "json_validate_failed"
        or "failed to validate json" in str(error).lower()
    )


def _failed_generation(error: OpenAIError) -> str:
    """The start of the rejected output, if the provider sent it (for the logs).
    The error body's shape differs between providers and SDK versions, so we
    search it instead of assuming one layout."""
    body = getattr(error, "body", None)
    if isinstance(body, dict):
        for candidate in (body, body.get("error")):
            if isinstance(candidate, dict) and candidate.get("failed_generation"):
                return str(candidate["failed_generation"])[:300]
        return f"(not found; error body: {str(body)[:300]})"
    return ""


def _extract_json(text: str) -> str:
    """Without JSON mode, models sometimes wrap the JSON in a Markdown code block
    or add a sentence around it. Take the part from the first '{' to the last '}'."""
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


class LLMClient:
    def __init__(self, api_key: str, base_url: str, model: str, client: OpenAI | None = None):
        # `client` can be passed in by tests (a fake), so tests never call the
        # real API. In normal use we create the real one.
        # timeout: never let a slow provider hang our request forever.
        self.client = client or OpenAI(api_key=api_key, base_url=base_url, timeout=30)
        self.model = model

    def extract_requirements(self, posting_text: str) -> JobRequirements:
        """Up to three attempts, each with a looser strategy:
        1. strict structured output: the provider forces the schema
        2. JSON mode: valid JSON guaranteed, schema described in the prompt
        3. plain text: no constraint; we pull the JSON out of the text
        Our Pydantic validation checks the result in EVERY case, so looser
        strategies never let bad data into the app.
        """
        attempts = [
            (
                SYSTEM_PROMPT,
                {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "job_requirements",
                        "strict": True,
                        "schema": JobRequirements.model_json_schema(),
                    },
                },
            ),
            (SYSTEM_PROMPT + SCHEMA_HINT, {"type": "json_object"}),
            # 3. last resort: no format constraint at all. The provider can't
            #    reject anything; WE extract and validate the JSON ourselves.
            (SYSTEM_PROMPT + SCHEMA_HINT, None),
        ]
        last_error: Exception | None = None

        for attempt, (system_prompt, response_format) in enumerate(attempts, start=1):
            request = {
                "model": self.model,
                "temperature": 0,  # as deterministic as possible: extraction, not creativity
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": posting_text},
                ],
            }
            if response_format is not None:
                request["response_format"] = response_format
            try:
                response = self.client.chat.completions.create(**request)
            except OpenAIError as error:
                if _is_generation_failure(error):
                    # The MODEL's output was rejected -> try the next strategy
                    logger.warning(
                        "Attempt %d: provider rejected the generated JSON: %s | failed_generation: %r",
                        attempt, error, _failed_generation(error),
                    )
                    last_error = error
                    continue
                # Wrong key, rate limit, network ... -> retrying won't help
                raise LLMError(f"LLM request failed: {error}") from error

            choice = response.choices[0]
            content = choice.message.content or ""
            try:
                # Parse the JSON string AND check it against the schema in one step
                return JobRequirements.model_validate_json(_extract_json(content))
            except ValidationError as error:
                last_error = error
                # finish_reason tells WHY the model stopped: "stop" = finished
                # normally, "length" = ran out of tokens (reply cut off).
                logger.warning(
                    "Attempt %d: invalid LLM reply (finish_reason=%s, %d chars): %r",
                    attempt, getattr(choice, "finish_reason", None), len(content), content[:300],
                )

        raise LLMError(f"LLM returned invalid data in all {len(attempts)} attempts") from last_error


def build_llm_client(settings: Settings) -> LLMClient:
    return LLMClient(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.llm_model,
    )
