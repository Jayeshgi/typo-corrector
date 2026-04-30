# bert_loader.py — loads the BERT masked-language-model pipeline

from transformers import pipeline, BertTokenizer, BertForMaskedLM
import torch
import logging

logger = logging.getLogger(__name__)

_fill_mask_pipeline = None
_tokenizer = None

MODEL_NAME = "bert-base-uncased"


def load_model():
    """
    Download / cache the BERT-base-uncased model and tokenizer,
    then build a HuggingFace fill-mask pipeline for typo correction.
    """
    global _fill_mask_pipeline, _tokenizer

    if _fill_mask_pipeline is not None:
        logger.info("BERT model already loaded — skipping.")
        return

    logger.info(f"Loading BERT model: {MODEL_NAME} ...")
    _tokenizer = BertTokenizer.from_pretrained(MODEL_NAME)
    model = BertForMaskedLM.from_pretrained(MODEL_NAME)

    device = 0 if torch.cuda.is_available() else -1
    _fill_mask_pipeline = pipeline(
        "fill-mask",
        model=model,
        tokenizer=_tokenizer,
        device=device,
        top_k=10,
    )
    logger.info(f"BERT model loaded successfully (device={'cuda' if device == 0 else 'cpu'}).")


def get_pipeline():
    """Return the cached fill-mask pipeline (call load_model first)."""
    if _fill_mask_pipeline is None:
        raise RuntimeError("BERT model not loaded. Call load_model() at startup.")
    return _fill_mask_pipeline


def get_tokenizer():
    """Return the cached tokenizer."""
    if _tokenizer is None:
        raise RuntimeError("Tokenizer not loaded. Call load_model() at startup.")
    return _tokenizer
