# context_service.py — extract surrounding context for smarter masking

from typing import Optional


def extract_context(
    full_text: str,
    cursor_pos: Optional[int] = None,
    window: int = 120,
) -> str:
    """
    Return the portion of *full_text* around *cursor_pos* (±window chars).
    If cursor_pos is None, return the full text (capped at 2*window).
    """
    if cursor_pos is None:
        return full_text[: 2 * window]

    start = max(0, cursor_pos - window)
    end = min(len(full_text), cursor_pos + window)
    return full_text[start:end]
