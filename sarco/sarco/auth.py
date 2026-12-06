"""Telegram Mini App initData validation (HMAC-SHA256, per Telegram docs)."""
import hashlib, hmac, json, time
from urllib.parse import parse_qsl

class AuthError(Exception):
    pass

def build_init_data(fields: dict, bot_token: str) -> str:
    """Test helper: sign fields the way Telegram does."""
    from urllib.parse import urlencode
    check = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    h = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode({**fields, "hash": h})

def validate_init_data(init_data: str, bot_token: str, max_age: int = 86400, now: float | None = None) -> dict:
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    got = pairs.pop("hash", None)
    if not got:
        raise AuthError("missing hash")
    check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    want = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(want, got):
        raise AuthError("bad signature")
    try:
        auth_date = int(pairs.get("auth_date", "0"))
    except ValueError:
        raise AuthError("bad auth_date")
    if (now if now is not None else time.time()) - auth_date > max_age:
        raise AuthError("initData expired")
    try:
        user = json.loads(pairs["user"])
        return {"id": int(user["id"]), "first_name": user.get("first_name", ""),
                "username": user.get("username"), "language_code": user.get("language_code")}
    except (KeyError, ValueError, TypeError):
        raise AuthError("bad user")
