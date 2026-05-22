"""
Phase 5 — Redis Caching Layer
Provides cache functions for recommendations, top papers, paper details, sessions.
Cache pattern: check → HIT return / MISS compute → store → return
"""

import json
import os
import redis
from dotenv import load_dotenv

load_dotenv()

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

_redis_client = None


def _get_redis() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            decode_responses=True,
        )
    return _redis_client


# ─────────────────────────────────────────────────────────────
# RECOMMENDATION CACHE  (TTL = 1 hour)
# ─────────────────────────────────────────────────────────────
def cache_recommendations(user_id: str, recommendations: list, ttl: int = 3600):
    """Store recommendations list for a user. Key: rec:{user_id}"""
    r = _get_redis()
    key = f"rec:{user_id}"
    r.setex(key, ttl, json.dumps(recommendations))
    print(f"[Redis] Cached recommendations for user={user_id} (TTL={ttl}s)")


def get_cached_recommendations(user_id: str) -> list | None:
    """Return cached recommendations or None. Prints HIT/MISS."""
    r = _get_redis()
    key = f"rec:{user_id}"
    data = r.get(key)
    if data:
        print(f"[Redis] Cache HIT — recommendations for user={user_id}")
        return json.loads(data)
    print(f"[Redis] Cache MISS — recommendations for user={user_id}")
    return None


# ─────────────────────────────────────────────────────────────
# TOP PAPERS CACHE  (TTL = 15 minutes)
# ─────────────────────────────────────────────────────────────
def cache_top_papers(papers: list, ttl: int = 900):
    """Store top papers list. Key: top:papers"""
    r = _get_redis()
    r.setex("top:papers", ttl, json.dumps(papers))
    print(f"[Redis] Cached top papers (TTL={ttl}s)")


def get_cached_top_papers() -> list | None:
    """Return cached top papers list or None."""
    r = _get_redis()
    data = r.get("top:papers")
    if data:
        print("[Redis] Cache HIT — top papers")
        return json.loads(data)
    print("[Redis] Cache MISS — top papers")
    return None


# ─────────────────────────────────────────────────────────────
# PAPER DETAIL CACHE  (TTL = 1 hour)
# ─────────────────────────────────────────────────────────────
def cache_paper(arxiv_id: str, paper_data: dict, ttl: int = 3600):
    """Store a single paper dict. Key: paper:{arxiv_id}"""
    r = _get_redis()
    key = f"paper:{arxiv_id}"
    r.setex(key, ttl, json.dumps(paper_data))
    print(f"[Redis] Cached paper={arxiv_id} (TTL={ttl}s)")


def get_cached_paper(arxiv_id: str) -> dict | None:
    """Return cached paper dict or None."""
    r = _get_redis()
    key = f"paper:{arxiv_id}"
    data = r.get(key)
    if data:
        print(f"[Redis] Cache HIT — paper={arxiv_id}")
        return json.loads(data)
    print(f"[Redis] Cache MISS — paper={arxiv_id}")
    return None


# ─────────────────────────────────────────────────────────────
# SESSION CACHE  (TTL = 24 hours)
# ─────────────────────────────────────────────────────────────
def create_session(token: str, user_data: dict, ttl: int = 86400):
    """Store user session data. Key: session:{token}"""
    r = _get_redis()
    key = f"session:{token}"
    r.setex(key, ttl, json.dumps(user_data))
    print(f"[Redis] Session created for token={token[:8]}... (TTL={ttl}s)")


def get_session(token: str) -> dict | None:
    """Return session user data dict or None."""
    r = _get_redis()
    key = f"session:{token}"
    data = r.get(key)
    if data:
        return json.loads(data)
    return None


def delete_session(token: str):
    """Delete a session (logout)."""
    r = _get_redis()
    r.delete(f"session:{token}")
    print(f"[Redis] Session deleted for token={token[:8]}...")


# ─────────────────────────────────────────────────────────────
# CACHE INVALIDATION
# ─────────────────────────────────────────────────────────────
def invalidate_user_cache(user_id: str):
    """
    Delete recommendation cache for a user.
    Called when user rates or views a paper so recommendations refresh.
    """
    r = _get_redis()
    deleted = r.delete(f"rec:{user_id}")
    if deleted:
        print(f"[Redis] Invalidated recommendation cache for user={user_id}")
    else:
        print(f"[Redis] No cache to invalidate for user={user_id}")


def clear_all_cache():
    """Flush entire Redis database. Use only for testing."""
    r = _get_redis()
    r.flushdb()
    print("[Redis] All cache cleared (flushdb).")


# ─────────────────────────────────────────────────────────────
# STANDALONE TEST
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json as _json

    r = _get_redis()
    print("[Redis] Ping:", r.ping())

    # Test recommendation cache
    fake_recs = [
        {"arxiv_id": "2301.00001", "title": "Paper A", "score": 0.95},
        {"arxiv_id": "2301.00002", "title": "Paper B", "score": 0.87},
    ]
    cache_recommendations("test_user", fake_recs)
    result = get_cached_recommendations("test_user")
    print("[Redis] Retrieved recommendations:", result)

    # Test top papers cache
    with open("output/clean_papers.json", "r", encoding="utf-8") as f:
        papers = _json.load(f)

    top5 = [{"arxiv_id": p["arxiv_id"], "title": p["title"]} for p in papers[:5]]
    cache_top_papers(top5)
    retrieved = get_cached_top_papers()
    print("[Redis] Retrieved top papers:", [p["arxiv_id"] for p in (retrieved or [])])

    # Test invalidation
    invalidate_user_cache("test_user")
    print("[Redis] After invalidation:", get_cached_recommendations("test_user"))
