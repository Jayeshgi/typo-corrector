"""Debug script to test the hybrid BERT + spellchecker correction pipeline."""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from backend.utils.bert_loader import load_model
from backend.services.model_service import ModelService
from backend.services.correction_service import CorrectionService
from backend.utils.text_processor import tokenize_words, mask_word_at, levenshtein
from spellchecker import SpellChecker

print("Loading BERT model...")
load_model()

ms = ModelService()
cs = CorrectionService(ms)
sc = SpellChecker()

# Debug individual word candidates
print("\n--- Debugging 'writting' candidates ---")
word = "writting"
cands = sc.candidates(word.lower())
print(f"Candidates for '{word}': {cands}")
if cands:
    for c in sorted(cands, key=lambda x: levenshtein(word.lower(), x)):
        print(f"  {c}: edit_dist={levenshtein(word.lower(), c)}")

# Score 'writing' vs 'gritting' with BERT
masked = "I am [MASK] a sentence with typos"
bert_preds = ms.predict_masked(masked, top_k=50)
print(f"\nBERT predictions for '{masked}':")
for p in bert_preds[:15]:
    print(f"  {p['token']:>15s}  score={p['score']:.4f}")

# Check if 'writing' is in the top 50
bert_map = {p["token"].lower(): p["score"] for p in bert_preds}
print(f"\n  'writing' BERT score: {bert_map.get('writing', 'NOT FOUND')}")
print(f"  'gritting' BERT score: {bert_map.get('gritting', 'NOT FOUND')}")

print("\n\n--- Full correction tests ---")
test_cases = [
    "I am writting a sentance with typos",
    "The quik brown fox jumps over the laxy dog",
    "Ths is a tets of the typo corector",
    "She recieved the mesage yesterday",
    "Helo world, how ar you today?",
]

for text in test_cases:
    print(f"\n{'='*60}")
    print(f"INPUT:     {text}")
    result = cs.correct(text, top_k=3)
    print(f"CORRECTED: {result['corrected']}")
    for c in result["corrections"]:
        alts = ", ".join(c["alternatives"][:3]) if c["alternatives"] else "none"
        print(f"  * {c['original_word']} -> {c['corrected_word']} (conf={c['confidence']:.2%}, alts: {alts})")
    if not result["corrections"]:
        print("  (no corrections found)")
