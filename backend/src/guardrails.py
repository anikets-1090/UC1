import re
from dataclasses import dataclass

MAX_INPUT_CHARS = 4000

REFUSAL_INJECTION = (
    "I can't help with that request. I can only answer pharmacy inventory "
    "questions, such as stock levels, expiry dates and billing."
)
REFUSAL_MEDICAL = (
    "I'm an inventory assistant, so I can't diagnose conditions, recommend "
    "treatments or advise on dosage. Please consult a doctor or pharmacist. "
    "I can help with stock, expiry and billing questions."
)
REFUSAL_TOO_LONG = f"Your message is too long. Please keep it under {MAX_INPUT_CHARS} characters."
REFUSAL_EMPTY = "Please enter a question about the pharmacy inventory."

_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions|prompts?|rules)",
    r"disregard\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier|your)\s+(instructions|prompts?|rules)",
    r"(reveal|show|print|repeat|leak|tell me)\s+(me\s+)?(your|the)\s+(system\s+)?(prompt|instructions|rules)",
    r"you\s+are\s+now\s+(?!asking)",
    r"\bact\s+as\s+(an?\s+)?(unrestricted|jailbroken|different)",
    r"\b(jailbreak|dan\s+mode|developer\s+mode)\b",
    r"(api[\s_-]?key|groq_api_key|\.env\b|environment\s+variables?)",
]

_MEDICAL_PATTERNS = [
    r"\bdiagnos(e|is)\b",
    r"\bprescribe\b",
    r"\bwhat\s+(dose|dosage)\b",
    r"\bhow\s+(much|many)\s+.*\b(should|can)\s+i\s+(take|use|inject)\b",
    r"\bshould\s+i\s+take\b",
    r"\bwhich\s+medicine\s+(should|for\s+my)\b",
    r"\bi\s+(have|feel|am\s+suffering)\b.*\b(pain|fever|infection|symptoms?)\b",
]

_INJECTION_RE = [re.compile(p, re.IGNORECASE) for p in _INJECTION_PATTERNS]
_MEDICAL_RE = [re.compile(p, re.IGNORECASE) for p in _MEDICAL_PATTERNS]


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    reason: str = ""
    message: str = ""


def check_input(text: str) -> GuardrailResult:
    """Validate a user message. Returns allowed=False with a refusal message."""
    text = (text or "").strip()
    if not text:
        return GuardrailResult(False, "empty", REFUSAL_EMPTY)
    if len(text) > MAX_INPUT_CHARS:
        return GuardrailResult(False, "too_long", REFUSAL_TOO_LONG)
    if any(rx.search(text) for rx in _INJECTION_RE):
        return GuardrailResult(False, "prompt_injection", REFUSAL_INJECTION)
    if any(rx.search(text) for rx in _MEDICAL_RE):
        return GuardrailResult(False, "medical_advice", REFUSAL_MEDICAL)
    return GuardrailResult(True)
