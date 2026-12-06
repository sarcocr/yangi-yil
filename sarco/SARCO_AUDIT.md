# SARCO_AUDIT.md (2026-12-06)
Found: sarco_core_phaseA.zip (core modules + 32 tests), 2 card PNGs, SARCO_PROGRESS.md, 2 promo videos (analysed as frames), roadmap, master prompts.
NOT supplied: `SARCO_LOVE_WINTER_v5.html`. Tabrikchiapp itself was NOT opened (no network); conclusions come only from the 2 promo videos.

| # | Finding | Risk | Status |
|---|---|---|---|
| 1 | Owner name rendered via innerHTML unescaped (stored XSS) | High | FIXED: server NAME_RE + client esc(); e2e: markup name rejected, wish `<img onerror>` inert |
| 2 | Earlier frontend kept data/game/scoring in localStorage | High | FIXED: all state via API; localStorage only caches UI language |
| 3 | Countdown used device clock | High | FIXED: server-clock offset for display; server decides visibility (boundary tests) |
| 4 | Unlock year hard-coded in JS | Med | FIXED: UNLOCK_AT env |
| 5 | core trees.py: 10 questions, in-memory | Med | SUPERSEDED by service.py (12, SQL); trees.py left untouched |
| 6 | questions.json: 32 q, 4 options, uz/ru/en complete, no dup ids/texts/empties | OK | PASS (script + tools/check_i18n.py) |
| 7 | Video 1 shows 10 questions, video 2 shows 12 | Info | 12 used per brief |
| 8 | Rate limiter is per-process memory | Med | open |
| 9 | Card renderer uses placeholder fonts/templates, not wired to app | Low | open |
