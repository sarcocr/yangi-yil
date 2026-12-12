import os, re


def has_bad_words(text):
    words = tuple(w.strip().lower() for w in os.environ.get("BAD_WORDS", "").split(",") if w.strip())
    s = re.sub(r"['`‘’ʻʼ]", "", (text or "").lower())
    return bool(words) and any(t.startswith(words) for t in re.findall(r"\w+", s))
  
