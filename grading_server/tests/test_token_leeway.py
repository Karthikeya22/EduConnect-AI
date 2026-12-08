"""A just-issued token must verify even when this machine's clock trails the auth server by a few seconds."""
import time

import jwt

import grading_server.utils.authz as authz


def test_small_clock_skew_is_tolerated(monkeypatch):
    monkeypatch.setattr(authz, "SUPABASE_JWT_SECRET", "s" * 32)
    now = int(time.time())
    token = jwt.encode(
        {"sub": "u1", "role": "authenticated", "aud": "authenticated", "iss": authz._issuer(),
         "iat": now + 5, "exp": now + 3600},
        "s" * 32, algorithm="HS256",
    )
    assert authz.verify_access_token(token).user_id == "u1"
