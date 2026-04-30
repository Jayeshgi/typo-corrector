# main.py — FastAPI application entry-point

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routes import correct_router
from backend.utils.bert_loader import load_model

# ── Logging ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-28s │ %(levelname)-5s │ %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan (model loading on startup) ─────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🔄 Loading BERT model …")
    load_model()
    logger.info("✅ BERT model ready.")
    yield
    logger.info("👋 Shutting down.")


# ── App ─────────────────────────────────────────────────────────
app = FastAPI(
    title="Typo Corrector API",
    description="BERT-powered typo detection and correction service",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the Chrome extension to call us
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(correct_router, prefix="/api", tags=["correction"])


# ── Health check ────────────────────────────────────────────────
@app.get("/health")
async def health():
    from backend.utils.bert_loader import _fill_mask_pipeline
    return {
        "status": "ok",
        "model_loaded": _fill_mask_pipeline is not None,
        "version": "1.0.0",
    }
