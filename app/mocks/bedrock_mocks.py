"""Mock AWS responses for Bedrock (Converse API). Owned by Sebastian.

Topic prompts (reviews given as "ID: <review_id>" lines) get valid JSON with one
food/positive topic per review. Any other prompt gets a short markdown text.
"""

import json
import re
from collections.abc import Callable
from uuid import uuid4

_REVIEW_ID = re.compile(r"^ID:\s*(\S+)", re.MULTILINE)

_REPORT = """### What is working
- Customers consistently praise the food, especially the signature dish.
- Portions are described as generous.
- Several reviews mention a pleasant atmosphere.

### What is not working
- Waiting times for a table or the bill come up repeatedly.
- Some guests find the prices high for what they get.
- A few reviews describe unfriendly or rushed service.

### Top 3 actions for the owner
1. Add a waitlist with SMS notification to shorten perceived waiting time.
2. Explain on the menu what is included in the price, including side dishes.
3. Brief the staff on greeting guests and bringing the bill promptly at peak hours."""

_COMPARISON = """- (mock) Both restaurants are praised mainly for their food.
- (mock) Waiting time is the most frequent complaint at the first restaurant.
- (mock) Price is the most frequent complaint at the second restaurant.
- (mock) Service is rated more positively at the second restaurant.
- (mock) Ambience gets similar, mostly positive mentions at both."""


def _prompt_text(params: dict) -> str:
    """Join the system prompt and all message texts."""
    parts = [block.get("text", "") for block in params.get("system", [])]
    for message in params.get("messages", []):
        parts.extend(block.get("text", "") for block in message.get("content", []))
    return "\n".join(parts)


def _converse(params: dict) -> dict:
    prompt = _prompt_text(params)
    review_ids = _REVIEW_ID.findall(prompt)
    if review_ids:
        answer = [{"review_id": rid, "topics": [{"topic": "food", "sentiment": "positive"}]} for rid in review_ids]
        text = json.dumps(answer)
    elif "compar" in prompt.lower():
        text = _COMPARISON
    else:
        text = _REPORT
    input_tokens = max(1, len(prompt) // 4)
    output_tokens = max(1, len(text) // 4)
    return {
        "output": {"message": {"role": "assistant", "content": [{"text": text}]}},
        "stopReason": "end_turn",
        "usage": {"inputTokens": input_tokens, "outputTokens": output_tokens, "totalTokens": input_tokens + output_tokens},
        "metrics": {"latencyMs": 0},
        "ResponseMetadata": {"RequestId": f"mock-{uuid4()}", "HTTPStatusCode": 200},
    }


BEDROCK_MOCKS: dict[tuple[str, str], Callable[[dict], dict]] = {
    ("bedrock-runtime", "converse"): _converse,
}
