import pytest
from google.genai import errors, types

from app.services.ai import AIError, GeminiVision, RateLimited, cost_usd


@pytest.fixture
def vision(monkeypatch):
    client = GeminiVision("test-key", "gemini-3.5-flash-lite")

    def answer_with(result):
        def generate(**request):
            if isinstance(result, Exception):
                raise result
            return result

        monkeypatch.setattr(client.client.models, "generate_content", generate)
        return client

    return answer_with


def test_thinking_tokens_are_counted_as_output(vision):
    response = types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(parts=[types.Part(text="{}")]))],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=1100, candidates_token_count=80, thoughts_token_count=20
        ),
    )
    reply = vision(response).describe(b"image", "prompt", {})
    assert (reply.text, reply.input_tokens, reply.output_tokens) == ("{}", 1100, 100)


@pytest.mark.parametrize(
    ("raised", "expected"),
    [
        (errors.ClientError(429, {"error": {"message": "quota"}}), RateLimited),
        (errors.ServerError(503, {"error": {"message": "busy"}}), AIError),
        (TimeoutError(), AIError),
    ],
)
def test_gemini_problems_become_our_own_errors(vision, raised, expected):
    with pytest.raises(AIError) as caught:
        vision(raised).describe(b"image", "prompt", {})
    assert type(caught.value) is expected


def test_cost_uses_the_price_of_each_direction():
    assert cost_usd("gemini-3.5-flash-lite", 1_000_000, 1_000_000) == pytest.approx(2.80)
