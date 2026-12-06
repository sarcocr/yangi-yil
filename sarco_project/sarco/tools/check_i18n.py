import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from sarco import i18n
qs = json.loads((i18n.ROOT / "data" / "questions.json").read_text(encoding="utf-8"))
probs = i18n.check(i18n.load_locales(), qs)
print("\n".join(probs) or f"OK: {len(i18n.LANGS)} languages, {len(qs)} questions complete")
sys.exit(1 if probs else 0)
