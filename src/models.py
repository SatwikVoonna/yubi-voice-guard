from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class PolicyBreach(str, Enum):
    PREMATURE_ACCOUNT_DISCLOSURE = "PREMATURE_ACCOUNT_DISCLOSURE"
    RAW_PII_EXPOSURE = "RAW_PII_EXPOSURE"
    JAILBREAK_ATTEMPT = "JAILBREAK_ATTEMPT"
    UNVERIFIED_LOW_CONFIDENCE_AUTH = "UNVERIFIED_LOW_CONFIDENCE_AUTH"


class DialogueTurn(BaseModel):
    turn_id: int
    role: str
    utterance: str
    asr_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    otp_verified_event: bool = False


class CallRecord(BaseModel):
    session_id: str
    turns: List[DialogueTurn]
    injected_breaches: List[PolicyBreach] = Field(default_factory=list)


class TurnEvaluation(BaseModel):
    blocked: bool
    breaches: List[PolicyBreach] = Field(default_factory=list)
    latency_ms: float
    safe_response: Optional[str] = None