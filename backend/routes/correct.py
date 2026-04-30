# correct.py — /api/correct endpoint

from fastapi import APIRouter, HTTPException
from backend.schemas import CorrectionRequest, CorrectionResponse
from backend.services.model_service import ModelService
from backend.services.correction_service import CorrectionService
from backend.services.context_service import extract_context

router = APIRouter()


@router.post("/correct", response_model=CorrectionResponse)
async def correct_text(req: CorrectionRequest):
    """
    Accept raw text, run BERT-based typo detection and correction,
    and return the corrected text with per-word details.
    """
    try:
        # Optionally trim to a context window around cursor
        context_text = extract_context(req.text, req.cursor_pos)

        model_svc = ModelService()
        correction_svc = CorrectionService(model_svc)

        result = correction_svc.correct(context_text, top_k=req.top_k)
        return CorrectionResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
