# schemas.py — Pydantic request / response models

from pydantic import BaseModel, Field
from typing import List, Optional


# ── Requests ────────────────────────────────────────────────────

class CorrectionRequest(BaseModel):
    """Payload sent by the browser extension."""
    text: str = Field(..., min_length=1, max_length=5000, description="Text to correct")
    cursor_pos: Optional[int] = Field(None, description="Cursor position (optional)")
    top_k: int = Field(3, ge=1, le=10, description="Max suggestions per word")


# ── Responses ───────────────────────────────────────────────────

class WordCorrection(BaseModel):
    original_word: str
    corrected_word: str
    confidence: float
    alternatives: List[str]
    start: int
    end: int


class CorrectionResponse(BaseModel):
    original: str
    corrected: str
    corrections: List[WordCorrection]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    version: str
