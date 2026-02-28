import sys
import os

# Fix path
PROJECT_ROOT = os.path.abspath(os.curdir)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from chains.language_chain import detect_language
from chains.intent_chain import classify_intent

test_cases = [
    "¡Increíble video! Me ha encantado todo, gracias por compartir.", # Spanish Praise
    "How do you make these so fast? Amazing work!",                # English Query (with praise)
    "Bhai next video kab aayega?",                                 # Hinglish Query
    "Great content, keep it up",                                   # English Praise
]

print("--- Analysis Robustness Test ---")
for text in test_cases:
    lang = detect_language(text)
    intent = classify_intent(text)
    print(f"Text: '{text}'")
    print(f"  -> Detected Language: {lang}")
    print(f"  -> Detected Intent: {intent}")
    print("-" * 30)
