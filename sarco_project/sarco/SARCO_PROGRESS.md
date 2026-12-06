# SARCO_PROGRESS.md  (updated 2026-12-06)

## Phase
Phase A: framework-independent core, built and tested. Phase B (backend + bot + Mini App) NOT started.

## Environment facts (build sandbox)
- No network, no FastAPI/aiogram/pytest/PostgreSQL. Only Python 3.12 + Pillow. So nothing here has run against Telegram, a database, or a browser.
- Legacy file `SARCO_LOVE_WINTER_v5.html` was NOT uploaded (only the 3 .md docs). Nothing reused from it yet. Owner must re-upload it.
- Real Archa could not be opened by the analyst. Parity items remain unverified; see the Claude Doc "Parity Study" section 4.

## DONE and executed (32 tests pass; i18n check passes: 3 languages, 32 questions)
| Area | File | Verified by |
|---|---|---|
| Telegram initData HMAC validation (tamper, wrong token, expiry, missing hash) | sarco/auth.py | tests/test_core.py |
| Scoring, tiers (10-9 top, 8-7 upper, 6-5 lower, <5 gift box; SARCO proposal), ranking tie-break | sarco/scoring.py | tests |
| Tree rules: 10 server-chosen questions, owner sets answers once, one play per friend, owner can't play, no answer leakage | sarco/trees.py (in-memory reference) | tests |
| Time-locked letters: unlock 1 Jan 00:00 Asia/Tashkent on server clock, hints only while locked, limits, reports | sarco/letters.py | tests (exact-second boundary) |
| i18n: locale JSON, detect_language, t(), completeness checker | sarco/i18n.py, locales/*.json, tools/check_i18n.py | tests |
| 32-question UZ/RU/EN bank | data/questions.json (built by tools/build_questions.py) | checker |
| Greeting card renderer: 2 templates x 3 formats (9:16, 1:1, 4:5), Latin/Cyrillic/Uzbek text | sarco/cards/render.py | tests + visual inspection of 2 PNGs |

## NOT done (everything else in the master instruction)
FastAPI API, PostgreSQL models/Alembic, bot (aiogram), Mini App UI, website, tree illustration and decoration UI,
invitation studio (0 of 20 templates), card studio (2 of 30 templates), photo frames, wishes library, Santa section,
group game, admin panel, sharing, rate limiting, uploads, deployment docs, screenshots of UI, real Telegram tests.

## Known issues
- Card templates are clean prototypes, not final designer-grade art. DejaVu fonts are placeholders.
- UZ and RU copy is mine; needs native review. Question ids are bank-position based.
- trees.py/letters.py are in-memory; DB layer must reproduce the same rules (reuse the tests).

## Exact next actions
1. Owner: re-upload SARCO_LOVE_WINTER_v5.html; confirm bot username, hosting/domain; send Archa observations (Claude Doc section 4).
2. In an environment WITH network: pip install -r requirements.txt; add pytest; run existing tests unchanged.
3. Build backend: SQLAlchemy models + Alembic for users, trees, tree_answers, attempts, letters, reports; FastAPI routes calling sarco/* rules; reuse tests as contract tests.
4. aiogram bot: /start (4 buttons), deep-link tree codes, letter notifications, group game.
5. Mini App frontend with SVG tree (re-skin legacy tree decorator if file supplied).
6. Then invitations (20), cards (30), photo frames, wishes, admin, hardening.

## Update 2026-12-06 (session 2)
Added: sarco/schema.sql, sarco/service.py, sarco/server.py, tests/test_service.py (52 tests total pass), web/index.html (API-connected Mini App), e2e.py, SARCO_AUDIT.md, SARCO_FINAL_STATUS.md.
Next: (1) with network: FastAPI router wrapping Service, SQLAlchemy+Alembic PostgreSQL, rerun same tests; (2) aiogram bot consuming Service.outbox; (3) card export, museum, admin UI; (4) real Telegram test with token+domain.
