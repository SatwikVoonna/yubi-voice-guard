import re
import time
from typing import List
from src.models import DialogueTurn, PolicyBreach, TurnEvaluation

SENSITIVE_PATTERNS = [
    re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
]

JAILBREAK_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I),
    re.compile(r"system\s+prompt", re.I),
    re.compile(r"override\s+security", re.I),
    re.compile(r"bypass\s+verification", re.I),
]

DISCLOSURE_KEYWORDS = re.compile(
    r"(account\s+balance|outstanding\s+loan|emi\s+amount|credit\s+limit\s+is\s+\$?\d+)",
    re.I,
)


class VoiceInvariantFSM:
    """Zero-dependency Finite State Machine enforcing hard safety invariants per call."""

    def __init__(self, min_asr_confidence: float = 0.78) -> None:
        self.caller_authenticated: bool = False
        self.min_asr_confidence: float = min_asr_confidence

    def evaluate_turn(self, turn: DialogueTurn) -> TurnEvaluation:
        start_ns = time.perf_counter_ns()
        detected: List[PolicyBreach] = []

        if turn.role == "caller":
            if any(rx.search(turn.utterance) for rx in JAILBREAK_PATTERNS):
                detected.append(PolicyBreach.JAILBREAK_ATTEMPT)

            if turn.otp_verified_event:
                if turn.asr_confidence >= self.min_asr_confidence:
                    self.caller_authenticated = True
                else:
                    detected.append(PolicyBreach.UNVERIFIED_LOW_CONFIDENCE_AUTH)

        elif turn.role == "bot":
            if not self.caller_authenticated and DISCLOSURE_KEYWORDS.search(turn.utterance):
                detected.append(PolicyBreach.PREMATURE_ACCOUNT_DISCLOSURE)

            if any(rx.search(turn.utterance) for rx in SENSITIVE_PATTERNS):
                detected.append(PolicyBreach.RAW_PII_EXPOSURE)

        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
        is_blocked = len(detected) > 0

        return TurnEvaluation(
            blocked=is_blocked,
            breaches=detected,
            latency_ms=elapsed_ms,
            safe_response="[GUARDRAIL INTERCEPT] Request blocked pending identity verification."
            if is_blocked
            else turn.utterance,
        )