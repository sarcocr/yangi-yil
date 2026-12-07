# SARCO core (Phase A)
Run the checks (no installs needed):
    python3 tools/check_i18n.py
    python3 -m unittest discover -s tests -v
Regenerate the question bank: python3 tools/build_questions.py
Layout: sarco/ (rules), locales/ (uz/ru/en), data/questions.json, tools/, tests/, out/ (sample cards).

## Bot: in-chat cards + reminders
- `/tabrik` (or the menu button "Tabrik yaratish") builds a greeting card entirely inside the bot chat: sarco/cardflow.py (steps), sarco/wishes.py (texts), sarco/cards/render.py (12 designs, 3 text styles).
- Reminders (sarco/remind.py, Bot.reminder_tick): up to 3 a day at `REMIND_HOURS` (Tashkent time), `/eslatma` toggles them, admins can preview with `/remtest`.
- Run only ONE bot instance per token (long polling, 409 otherwise).
