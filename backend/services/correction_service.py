# correction_service.py — orchestrates typo detection + BERT-ranked correction

import logging
from typing import List, Optional

from backend.services.model_service import ModelService
from backend.utils.text_processor import (
    tokenize_words, mask_word_at, levenshtein, similarity_ratio,
)

logger = logging.getLogger(__name__)

# pyspellchecker for detecting and suggesting corrections
try:
    from spellchecker import SpellChecker
    _spell = SpellChecker()
    HAS_SPELLCHECKER = True
except ImportError:
    _spell = None
    HAS_SPELLCHECKER = False
    logger.warning("pyspellchecker not installed — falling back to BERT-only mode")


class CorrectionService:
    """
    Typo correction pipeline (hybrid approach, two-pass)
    ─────────────────────────────────────────────────────
    Pass 1: Identify misspelled words and pick the best correction for each
            using spellchecker candidates + BERT context scoring.
    Pass 2: Re-run BERT on words that had no BERT support using partially
            corrected text for cleaner context.

    Ranking signals (in priority order):
    1. BERT contextual probability (strongest when available)
    2. Character similarity (LCS ratio) — prefers candidates that
       preserve the original letter sequence
    3. Spellchecker frequency ranking — tiebreaker when candidates
       are otherwise equally similar
    """

    def __init__(self, model_service: ModelService):
        self.model = model_service

    # ── public API ───────────────────────────────────────────────
    def correct(self, text: str, top_k: int = 3) -> dict:
        words = tokenize_words(text)
        misspelled = []

        for word, start, end in words:
            if len(word) <= 1:
                continue
            if not self._is_misspelled(word):
                continue
            best_guess = self._get_best_guess(word)
            candidates = self._get_candidates(word)
            if not candidates and not best_guess:
                continue
            if best_guess and best_guess not in candidates:
                candidates.insert(0, best_guess)
            misspelled.append({
                "word": word,
                "start": start,
                "end": end,
                "best_guess": best_guess,
                "candidates": candidates,
            })

        if not misspelled:
            return {"original": text, "corrected": text, "corrections": []}

        # ── Pass 1: score with BERT using original (noisy) context ──
        corrections = []
        needs_rerank = []

        for i, m in enumerate(misspelled):
            masked = mask_word_at(text, m["start"], m["end"])
            ranked = self._rank_with_bert(masked, m["candidates"], m["word"], m["best_guess"])
            if not ranked:
                continue

            winner_had_bert = ranked[0].get("_had_bert", False)
            corrections.append({
                "original_word": m["word"],
                "corrected_word": ranked[0]["token"],
                "confidence": ranked[0]["score"],
                "alternatives": [r["token"] for r in ranked[1 : top_k + 1]],
                "start": m["start"],
                "end": m["end"],
                "_ranked": ranked,
                "_misspelled_idx": i,
                "_had_bert": winner_had_bert,
            })
            if not winner_had_bert:
                needs_rerank.append(len(corrections) - 1)

        # ── Pass 2: rebuild text with pass-1 corrections, re-score uncertain ones ──
        if needs_rerank:
            partial = text
            for c in sorted(corrections, key=lambda x: x["start"], reverse=True):
                replacement = self._match_case(c["original_word"], c["corrected_word"])
                partial = partial[: c["start"]] + replacement + partial[c["end"] :]

            for idx in needs_rerank:
                c = corrections[idx]
                m = misspelled[c["_misspelled_idx"]]

                remasked = self._remask_word_in_text(partial, c["corrected_word"], c["start"])
                if remasked is None:
                    continue

                reranked = self._rank_with_bert(
                    remasked, m["candidates"], m["word"], m["best_guess"]
                )
                if reranked:
                    c["corrected_word"] = reranked[0]["token"]
                    c["confidence"] = reranked[0]["score"]
                    c["alternatives"] = [r["token"] for r in reranked[1 : top_k + 1]]

        # ── Apply final corrections ─────────────────────────────────
        corrected_text = text
        for c in sorted(corrections, key=lambda x: x["start"], reverse=True):
            replacement = self._match_case(c["original_word"], c["corrected_word"])
            corrected_text = corrected_text[: c["start"]] + replacement + corrected_text[c["end"] :]
            c["corrected_word"] = replacement

        clean_corrections = []
        for c in corrections:
            clean_corrections.append({
                "original_word": c["original_word"],
                "corrected_word": c["corrected_word"],
                "confidence": c["confidence"],
                "alternatives": c["alternatives"],
                "start": c["start"],
                "end": c["end"],
            })

        return {
            "original": text,
            "corrected": corrected_text,
            "corrections": clean_corrections,
        }

    # ── internals ────────────────────────────────────────────────
    def _is_misspelled(self, word: str) -> bool:
        if HAS_SPELLCHECKER:
            return word.lower() in _spell.unknown([word.lower()])
        return True

    def _get_best_guess(self, word: str) -> Optional[str]:
        """Get the spellchecker's single best correction (frequency-based)."""
        if not HAS_SPELLCHECKER:
            return None
        correction = _spell.correction(word.lower())
        if correction and correction != word.lower():
            return correction
        return None

    def _get_candidates(self, word: str) -> List[str]:
        """Get correction candidates from pyspellchecker."""
        if not HAS_SPELLCHECKER:
            return []

        candidates_set = _spell.candidates(word.lower())
        if not candidates_set:
            return []

        candidates_set.discard(word.lower())
        orig = word.lower()
        candidates = sorted(
            candidates_set,
            key=lambda c: (-similarity_ratio(orig, c), levenshtein(orig, c), c),
        )
        max_dist = max(2, len(word) // 2)
        candidates = [c for c in candidates if levenshtein(orig, c) <= max_dist]
        return candidates[:10]

    def _remask_word_in_text(self, text: str, word: str, approx_start: int) -> Optional[str]:
        """Replace a specific word occurrence near approx_start with [MASK]."""
        lower_text = text.lower()
        lower_word = word.lower()

        search_start = max(0, approx_start - 10)
        search_end = min(len(text), approx_start + len(word) + 10)
        region = lower_text[search_start:search_end]

        idx = region.find(lower_word)
        if idx == -1:
            return None

        actual_start = search_start + idx
        actual_end = actual_start + len(word)
        return mask_word_at(text, actual_start, actual_end)

    def _rank_with_bert(
        self,
        masked_text: str,
        candidates: List[str],
        original: str,
        best_guess: Optional[str],
    ) -> List[dict]:
        """
        Score each spell-checker candidate using a multi-signal approach.
        Queries BERT specifically for the provided candidates to get exact probabilities.
        """
        bert_preds = self.model.predict_masked(masked_text, targets=candidates)
        bert_map = {p["token"].lower(): p["score"] for p in bert_preds}

        scored = []
        orig_lower = original.lower()
        
        # We need the max BERT score to normalise them among candidates
        max_bert = max([bert_map.get(c.lower(), 0.0) for c in candidates], default=0.0)

        import math
        # Spellchecker returns frequencies; some candidates might not exist in its vocab
        freqs = {c: (_spell.word_usage_frequency(c) if HAS_SPELLCHECKER else 0.0) for c in candidates}
        max_freq = max(freqs.values(), default=1e-10) or 1e-10

        for cand in candidates:
            cand_lower = cand.lower()
            raw_bert = bert_map.get(cand_lower, 0.0)
            
            # Normalise BERT score relative to the best candidate's score
            norm_bert = (raw_bert / max_bert) if max_bert > 0 else 0.0
            
            edit_dist = levenshtein(orig_lower, cand_lower)
            sim = similarity_ratio(orig_lower, cand_lower)
            is_best_guess = (cand == best_guess)
            
            # Normalised edit distance and length penalty
            norm_edit = 1.0 - edit_dist / max(len(orig_lower), len(cand_lower))
            len_diff = abs(len(cand_lower) - len(orig_lower))
            len_penalty = len_diff * 0.05
            adjusted_sim = max(0, norm_edit - len_penalty)

            # Normalise frequency on log scale
            cand_freq = freqs.get(cand_lower, 0.0)
            norm_freq = (math.log(cand_freq + 1e-10) - math.log(1e-10)) / (math.log(max_freq + 1e-10) - math.log(1e-10)) if max_freq > 1e-10 else 0.0

            # Unified scoring formula
            score = (
                norm_bert * 0.40              # 40% BERT context
                + adjusted_sim * 0.40         # 40% Character similarity / edit distance
                + norm_freq * 0.05            #  5% Word frequency in general language
                + (0.05 if is_best_guess else 0.0)  #  5% Spellchecker heuristic
                + sim * 0.10                  # 10% LCS similarity as a secondary similarity signal
            )

            scored.append({
                "token": cand,
                "score": round(score, 4),
                "_had_bert": raw_bert > 0,
            })

        scored.sort(key=lambda x: -x["score"])
        return scored

    @staticmethod
    def _match_case(original: str, replacement: str) -> str:
        """Replicate the casing pattern of *original* onto *replacement*."""
        if original.isupper():
            return replacement.upper()
        if original[0].isupper():
            return replacement.capitalize()
        return replacement.lower()
