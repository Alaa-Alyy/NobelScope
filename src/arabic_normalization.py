"""Optional Arabic normalization; never applied to English-only input."""
import re
import unicodedata

def contains_arabic(text):
    return any(c.isalpha() and 'ARABIC' in unicodedata.name(c,'') for c in str(text))

def normalize_arabic(text):
    s = unicodedata.normalize('NFKC', text)
    s = re.sub(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]', '', s)
    return s.translate(str.maketrans('أإآٱى','ااااي'))
