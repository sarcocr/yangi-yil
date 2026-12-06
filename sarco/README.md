# SARCO core (Phase A)
Run the checks (no installs needed):
    python3 tools/check_i18n.py
    python3 -m unittest discover -s tests -v
Regenerate the question bank: python3 tools/build_questions.py
Layout: sarco/ (rules), locales/ (uz/ru/en), data/questions.json, tools/, tests/, out/ (sample cards).
