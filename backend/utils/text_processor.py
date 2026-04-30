# text_processor.py — text pre-processing and helper utilities

import re
from typing import List, Tuple


def tokenize_words(text: str) -> List[Tuple[str, int, int]]:
    """
    Split *text* into (word, start_index, end_index) triples.
    Preserves the original positions so corrections can be mapped back.
    """
    return [(m.group(), m.start(), m.end()) for m in re.finditer(r"[A-Za-z']+", text)]


def levenshtein(a: str, b: str) -> int:
    """Compute edit-distance between two strings (classic DP)."""
    n, m = len(a), len(b)
    dp = list(range(m + 1))
    for i in range(1, n + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, m + 1):
            temp = dp[j]
            if a[i - 1] == b[j - 1]:
                dp[j] = prev
            else:
                dp[j] = 1 + min(prev, dp[j], dp[j - 1])
            prev = temp
    return dp[m]


def mask_word_at(text: str, start: int, end: int, window_size: int = 250) -> str:
    """
    Replace the word between *start* and *end* with [MASK].
    Extracts a window of text around the masked word (up to *window_size* 
    characters on each side) to prevent token limits on long texts.
    Ensures words are not cut in half at the boundaries.
    """
    # Find safe start index
    ctx_start = max(0, start - window_size)
    if ctx_start > 0:
        # Move forward to the first space to avoid cutting a word
        while ctx_start < start and text[ctx_start] not in ' \n\t':
            ctx_start += 1

    # Find safe end index
    ctx_end = min(len(text), end + window_size)
    if ctx_end < len(text):
        # Move backward to the last space to avoid cutting a word
        while ctx_end > end and text[ctx_end - 1] not in ' \n\t':
            ctx_end -= 1

    return text[ctx_start:start] + "[MASK]" + text[end:ctx_end]


def similarity_ratio(a: str, b: str) -> float:
    """
    Compute similarity between two strings as LCS_length / max(len(a), len(b)).
    Higher means the candidate preserves more of the original character sequence.
    E.g. 'quik' vs 'quick' = 4/5 = 0.80, 'quik' vs 'quit' = 3/4 = 0.75.
    """
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return 0.0
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    lcs_len = dp[n][m]
    return lcs_len / max(n, m)


def rebuild_text(original: str, corrections: List[dict]) -> str:
    """
    Apply a list of corrections (sorted by position descending) to the
    original text and return the corrected version.
    Each correction dict: {start, end, original_word, corrected_word}
    """
    result = original
    # Apply from right-to-left so indices stay valid
    for c in sorted(corrections, key=lambda x: x["start"], reverse=True):
        result = result[: c["start"]] + c["corrected_word"] + result[c["end"] :]
    return result
