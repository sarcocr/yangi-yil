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
| Greeting card image export | NOT IMPLEMENTED in app | renderer exists, unwired |
| 3D museum + uploads | NOT IMPLEMENTED | UI shows "soon" |
| Admin UI, question admin, reports UI | NOT IMPLEMENTED | |
| Docker, backup guide | NOT IMPLEMENTED | |
| Premium visual QA / custom illustrations | PARTIAL | SVG tree only |
