"""Small cache-backed attempt counters for sign-in, sign-up and password reset.

Limits are keyed by client IP and, for login, also by the email being tried,
so a forged X-Forwarded-For header cannot bypass the per-account limit.
"""

import hashlib

from django.core.cache import cache


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def _key(scope, ident):
    return f"rl:{scope}:{hashlib.sha256(ident.encode()).hexdigest()[:32]}"


def is_limited(scope, ident, limit):
    return cache.get(_key(scope, ident), 0) >= limit


def hit(scope, ident, window):
    key = _key(scope, ident)
    if cache.add(key, 1, window):
        return
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, window)


def reset(scope, ident):
    cache.delete(_key(scope, ident))
