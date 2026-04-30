# model_service.py — singleton wrapper around the BERT model

import logging
from backend.utils.bert_loader import get_pipeline, get_tokenizer

logger = logging.getLogger(__name__)


class ModelService:
    """Thin wrapper that exposes BERT fill-mask predictions."""

    def __init__(self):
        self._pipe = get_pipeline()
        self._tokenizer = get_tokenizer()

    def predict_masked(self, masked_text: str, top_k: int = 5, targets: list[str] = None) -> list[dict]:
        """
        Run the fill-mask pipeline on *masked_text*.
        If *targets* is provided, return scores specifically for those tokens.
        Returns a list of dicts with keys: token, score, sequence.
        """
        try:
            # Filter out multi-word targets as BERT fill-mask doesn't handle them well
            if targets:
                targets = [t for t in targets if len(self._tokenizer.tokenize(t)) == 1]
                if not targets:
                    return []
                
                # Silence pipeline warnings for targets out of vocab
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    results = self._pipe(masked_text, targets=targets)
            else:
                results = self._pipe(masked_text, top_k=top_k)
                
            # Normalise HF output (may be nested list for single [MASK])
            if results and isinstance(results[0], list):
                results = results[0]
                
            # If a single result was returned as a dict, wrap it in a list
            if isinstance(results, dict):
                results = [results]
                
            return [
                {
                    "token": r["token_str"].strip(),
                    # Store higher precision for target comparison
                    "score": r["score"],
                    "sequence": r["sequence"],
                }
                for r in results
            ]
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return []
