"""Centralized translations + completeness check (used by CI)."""
import json, pathlib
LANGS = ("uz", "ru", "en")
DEFAULT = "uz"
ROOT = pathlib.Path(__file__).resolve().parent.parent

def load_locales(root: pathlib.Path = ROOT) -> dict:
    return {l: json.loads((root / "locales" / f"{l}.json").read_text(encoding="utf-8")) for l in LANGS}

def detect_language(telegram_code: str | None, saved: str | None = None) -> str:
    """Saved user choice wins; else Telegram/browser code; unsupported -> Uzbek."""
    if saved in LANGS:
        return saved
    code = (telegram_code or "").lower()[:2]
    return code if code in LANGS else DEFAULT

def t(locales: dict, lang: str, key: str, **kw) -> str:
    lang = lang if lang in LANGS else DEFAULT
    s = locales[lang].get(key) or locales[DEFAULT].get(key)
    if s is None:
        raise KeyError(key)
    return s.format(**kw) if kw else s

def check(locales: dict, questions: list) -> list[str]:
    """Returns a list of problems (empty = complete)."""
    problems = []
    base = set(locales[DEFAULT])
    for l in LANGS:
        keys = set(locales[l])
        problems += [f"{l}: missing {k}" for k in sorted(base - keys)]
        problems += [f"{l}: extra {k}" for k in sorted(keys - base)]
        problems += [f"{l}: empty/identifier value for {k}" for k, v in locales[l].items()
                     if not v.strip() or v == k]
    for q in questions:
        for l in LANGS:
            if not q["text"].get(l, "").strip():
                problems.append(f"question {q['id']} empty {l}")
            for i, o in enumerate(q["options"]):
                if not o.get(l, "").strip():
                    problems.append(f"question {q['id']} option {i} empty {l}")
    return problems
