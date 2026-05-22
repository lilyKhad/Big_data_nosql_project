"""
Phase 6 — Recommendations Routes
Endpoints for paper-based and user-personalized recommendations.
Uses TF-IDF, graph, or hybrid methods with Redis caching.
"""

from fastapi import APIRouter, Query, HTTPException
from dotenv import load_dotenv
import os
import sys
import json
import redis as _redis

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from recommend.graph_recommender import (
    recommend_by_category,
    recommend_by_author,
    recommend_by_citations,
    recommend_combined_with_score,
)
from recommend.tfidf_recommender import recommend_by_tfidf, recommend_hybrid
from database.mongo_client import get_user_ratings
from database.redis_client import get_cached_recommendations, cache_recommendations

load_dotenv()

router = APIRouter()

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))


def _redis_client():
    return _redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


# ─────────────────────────────────────────────────────────────
# GET /recommend/{arxiv_id}
# ─────────────────────────────────────────────────────────────
@router.get("/{arxiv_id}")
def recommend_for_paper(
    arxiv_id: str,
    method: str = Query("hybrid", pattern="^(hybrid|graph|tfidf)$"),
    top_n: int = Query(5, ge=1, le=50),
):
    """
    Get recommendations for a paper.
    method: hybrid | graph | tfidf
    Redis-cached per arxiv_id + method for 1 hour.
    """
    r = _redis_client()
    cache_key = f"rec:{arxiv_id}:{method}"
    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)[:top_n]

    if method == "tfidf":
        results = recommend_by_tfidf(arxiv_id, top_n=top_n)
    elif method == "graph":
        results = recommend_combined_with_score(arxiv_id, top_n=top_n)
    else:  # hybrid
        results = recommend_hybrid(arxiv_id, recommend_combined_with_score, top_n=top_n)

    r.setex(cache_key, 3600, json.dumps(results))
    return results


# ─────────────────────────────────────────────────────────────
# GET /recommend/user/{user_id}
# ─────────────────────────────────────────────────────────────
@router.get("/user/{user_id}")
def recommend_for_user(user_id: str, top_n: int = Query(5, ge=1, le=50)):
    """
    Personalized recommendations based on user's highest-rated paper.
    Redis-cached per user_id for 1 hour.
    """
    cached = get_cached_recommendations(user_id)
    if cached:
        return cached[:top_n]

    # Get user's top-rated paper
    ratings = get_user_ratings(user_id)
    if not ratings:
        raise HTTPException(
            status_code=404,
            detail=f"No ratings found for user '{user_id}'. Rate some papers first.",
        )

    best = max(ratings, key=lambda r: r.get("score", 0))
    arxiv_id = best.get("arxiv_id")

    results = recommend_hybrid(arxiv_id, recommend_combined_with_score, top_n=top_n)
    cache_recommendations(user_id, results, ttl=3600)
    return results
