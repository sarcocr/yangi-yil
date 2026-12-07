# Status 2026-12-06 — local/CI level only. NOT production-ready, NOT tested in real Telegram.
Run tests: `python -m unittest discover -s tests` (52 pass). Run app: `SARCO_DEV_AUTH=1 python -m sarco.server` -> http://127.0.0.1:8000/?dev=1:Name
Browser e2e (e2e.py, headless Chromium, real server): create tree, owner 12 answers, friend plays via code, score/rank, leaderboard, replay blocked, XSS inert, persistence after reload.

| Requirement | Status | Evidence |
|---|---|---|
| initData HMAC, expiry, forged rejected | PASS (local) | HttpTests.test_auth_*, test_core |
| Tree create/persist/isolation, 12 unique questions | PASS | ServiceTests |
| Invite: self, duplicate, bad code, not ready, 8 parallel submits -> 1 | PASS | ServiceTests |
| Server-side scoring, rank, no answer leak | PASS | test_friend_flow_scoring_rank_no_leak |
| Rewards once; notification outbox respects setting + dedupe | PASS | tests |
| Wish lock on server time (Tashkent boundary: -1s / exact) | PASS | WishTimeTests |
| Admin RBAC + audit log + block (API only) | PASS | AdminTests |
| Rate limit, body size, path traversal | PASS | HttpTests |
| UZ/RU/EN completeness | PASS | tools/check_i18n.py |
| Mini App mobile layout 390x844 | PASS (screenshots) | 360px + long RU strings unchecked |
| Real Telegram (initData, startapp, share) | BLOCKED | needs BOT_TOKEN + HTTPS domain |
| FastAPI/SQLAlchemy/Alembic/PostgreSQL | NOT IMPLEMENTED | no network to install; Service is framework-free, SQL portable |
| aiogram bot | NOT IMPLEMENTED | Service.outbox()/mark_sent ready |
| Greeting card image (10 designs, picker, PNG download) | PASS (local) | tests/test_cards.py, e2e.py |
| Name toys on tree: 12/12 top, 1/12 bottom, linear, no overlap | PASS | tests/test_toys.py, e2e.py |
| 3D museum (walk-in ring, drag, tap-zoom; photos stay on device) | PASS (local, desktop Chromium) | e2e.py; real phone untested |
| Admin UI, question admin, reports UI | NOT IMPLEMENTED | |
| Docker, backup guide | NOT IMPLEMENTED | |
| Premium visual QA / custom illustrations | PARTIAL | SVG tree only |

| Card -> user's Telegram chat + 'Share with a friend' button (t.me/share) | PASS (fake Telegram API) | tests/test_share.py; real Telegram untested |
| In-chat greeting card builder (/tabrik, menu button): name -> who -> 12-design grid -> 5 wishes/own/signature -> 3 text styles -> card + Send/Edit/New/Download | PASS (fake Telegram API) | tests/test_cardflow.py (14); real Telegram untested |
| Reminders: 3 a day (11:00/16:00/20:00 Tashkent), once per user/slot, opt-out (/eslatma, button), blocked users auto-stopped, stop after 2 Jan | PASS (fake Telegram API) | tests/test_remind.py (8); /remtest (admin) previews them in real Telegram |
| Updates handled in 4 per-user ordered workers (a slow card render does not block others) | PASS (smoke) | run() loop check |
| Premium tiers / animated cards (video) | NOT IMPLEMENTED | all 12 designs are free, cards are still images |
