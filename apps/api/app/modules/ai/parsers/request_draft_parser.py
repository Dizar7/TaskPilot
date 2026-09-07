import json
import re
from typing import Any
from app.modules.ai.schema import RequestDraftResponse

# Gemini 출력 검증
def parse_request_draft(raw_text: str) -> RequestDraftResponse:
    text = raw_text.strip()
    fenced_match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL)
    if fenced_match is not None:
        text = fenced_match.group(1).strip()

    data: dict[str, Any] = json.loads(text)
    return RequestDraftResponse.model_validate(data)
