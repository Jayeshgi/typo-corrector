"""Quick debug to check BERT predictions for 'quik' in clean context."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from backend.utils.bert_loader import load_model
from backend.services.model_service import ModelService
from spellchecker import SpellChecker

load_model()
ms = ModelService()
sc = SpellChecker()

# Check spellchecker candidates for 'quik'
print("Spellchecker best guess for 'quik':", sc.correction("quik"))
print("Spellchecker candidates for 'quik':", sc.candidates("quik"))

# Check BERT with CLEAN context
clean_masked = "The [MASK] brown fox jumps over the lazy dog"
preds = ms.predict_masked(clean_masked, top_k=50)
bert_map = {p["token"].lower(): p["score"] for p in preds}
print(f"\nBERT top-15 for '{clean_masked}':")
for p in preds[:15]:
    print(f"  {p['token']:>15s}  score={p['score']:.4f}")
print(f"\n  'quick' BERT score: {bert_map.get('quick', 'NOT FOUND')}")
print(f"  'quit' BERT score: {bert_map.get('quit', 'NOT FOUND')}")

# Also check 'Helo' -> 'Hello' vs 'Help' in clean context
clean_masked2 = "[MASK] world, how are you today?"
preds2 = ms.predict_masked(clean_masked2, top_k=50)
bert_map2 = {p["token"].lower(): p["score"] for p in preds2}
print(f"\nBERT top-15 for '{clean_masked2}':")
for p in preds2[:15]:
    print(f"  {p['token']:>15s}  score={p['score']:.4f}")
print(f"\n  'hello' BERT score: {bert_map2.get('hello', 'NOT FOUND')}")
print(f"  'help' BERT score: {bert_map2.get('help', 'NOT FOUND')}")

# Check 'laxy' -> 'lazy' 
clean_masked3 = "The quick brown fox jumps over the [MASK] dog"
preds3 = ms.predict_masked(clean_masked3, top_k=50)
bert_map3 = {p["token"].lower(): p["score"] for p in preds3}
print(f"\nBERT top-15 for '{clean_masked3}':")
for p in preds3[:15]:
    print(f"  {p['token']:>15s}  score={p['score']:.4f}")
print(f"\n  'lazy' BERT score: {bert_map3.get('lazy', 'NOT FOUND')}")
print(f"  'lady' BERT score: {bert_map3.get('lady', 'NOT FOUND')}")
