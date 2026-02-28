import sys
import os

# Fix path
PROJECT_ROOT = os.path.abspath(os.curdir)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from chains.language_chain import detect_language

test_cases = [
    "how u choose the content for vedios?", # Informal English with typos
    "Nice video bhai, informative tha.",     # Hinglish
    "video bahut accha hai",                # Hinglish
    "वीडियो बहुत अच्छा है।",                  # Pure Hindi
    "yo this is lit af",                     # English Slang
]

print("--- Language Detection Test ---")
for text in test_cases:
    lang = detect_language(text)
    print(f"Text: '{text}' -> Detected: {lang}")
