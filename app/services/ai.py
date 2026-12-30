"""The only file that talks to Gemini. Everything else depends on `AIReply` and the two errors."""

from dataclasses import dataclass
from typing import Protocol

from google import genai
from google.genai import errors, types

# Paid-tier US dollars per million tokens (input, output), from the Gemini pricing page, 2026-12-28.
# The free tier charges nothing; this records what the same calls would cost.
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
}


class AIError(Exception):
    """The call failed and may work if tried again."""


class RateLimited(AIError):
    """The free quota is used up for now."""


@dataclass(frozen=True)
class AIReply:
    text: str
    input_tokens: int
    output_tokens: int


class VisionClient(Protocol):
    def describe(self, image: bytes, prompt: str, schema: dict) -> AIReply: ...


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    input_price, output_price = PRICES[model]
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


class GeminiVision:
    def __init__(self, api_key: str, model: str) -> None:
        self.model = model
        self.client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=60_000))

    def describe(self, image: bytes, prompt: str, schema: dict) -> AIReply:
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=[types.Part.from_bytes(data=image, mime_type="image/jpeg"), prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json", response_json_schema=schema
                ),
            )
        except errors.APIError as error:
            kind = RateLimited if error.code == 429 else AIError
            raise kind(f"Gemini returned {error.code}: {error.message}") from error
        except Exception as error:  # timeouts and dropped connections
            raise AIError(f"Could not reach Gemini: {type(error).__name__}") from error
        usage = response.usage_metadata
        return AIReply(
            text=response.text or "",
            input_tokens=usage.prompt_token_count or 0,
            output_tokens=(usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0),
        )
