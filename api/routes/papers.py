"""
Phase 6 — Papers Routes
Endpoints for searching, fetching, and listing top papers via Neo4j + Redis cache.
"""

from fastapi import APIRouter, Query
from neo4j import GraphDatabase
from dotenv import load_dotenv
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from database.redis_client import get_cached_paper, cache_paper, get_cached_top_papers, cache_top_papers

load_dotenv()

URI      = os.getenv("NEO4J_URI")
USER     = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")

router = APIRouter()


def _get_driver():
    return GraphDatabase.driver(URI, auth=(USER, PASSWORD))


# ─────────────────────────────────────────────────────────────
# GET /papers/top
# ─────────────────────────────────────────────────────────────
@router.get("/top")
def get_top_papers(limit: int = Query(10, ge=1, le=100)):
    """Return top papers sorted by citation_count. Redis-cached for 15 min."""
    cached = get_cached_top_papers()
    if cached:
        return cached[:limit]

    driver = _get_driver()
    results = []
    with driver.session() as session:
        rows = session.run("""
            MATCH (p:Paper)
            WHERE p.citation_count IS NOT NULL
            OPTIONAL MATCH (a:Author)-[:WROTE]->(p)
            OPTIONAL MATCH (p)-[:HAS_CATEGORY]->(c:Category)
            RETURN p.arxiv_id       AS arxiv_id,
                   p.title          AS title,
                   p.published      AS published,
                   p.citation_count AS citation_count,
                   p.url            AS url,
                   collect(DISTINCT a.name) AS authors,
                   collect(DISTINCT c.name) AS categories
            ORDER BY p.citation_count DESC
            LIMIT $limit
        """, limit=limit)
        for rec in rows:
            results.append(dict(rec))
    driver.close()

    cache_top_papers(results, ttl=900)
    return results


# ─────────────────────────────────────────────────────────────
# GET /papers/search
# ─────────────────────────────────────────────────────────────
@router.get("/search")
def search_papers(query: str = Query(..., min_length=1), limit: int = Query(10, ge=1, le=100)):
    """Search papers by title keyword. Redis-cached for 15 min per query."""
    import redis as _redis
    r = _redis.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", 6379)),
        decode_responses=True,
    )
    import json
    cache_key = f"search:{query.lower()}"
    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)[:limit]

    driver = _get_driver()
    results = []
    with driver.session() as session:
        rows = session.run("""
            MATCH (p:Paper)
            WHERE toLower(p.title) CONTAINS toLower($q)
            OPTIONAL MATCH (a:Author)-[:WROTE]->(p)
            OPTIONAL MATCH (p)-[:HAS_CATEGORY]->(c:Category)
            RETURN p.arxiv_id       AS arxiv_id,
                   p.title          AS title,
                   p.published      AS published,
                   p.citation_count AS citation_count,
                   p.url            AS url,
                   collect(DISTINCT a.name) AS authors,
                   collect(DISTINCT c.name) AS categories
            ORDER BY p.citation_count DESC
            LIMIT $limit
        """, q=query, limit=limit)
        for rec in rows:
            results.append(dict(rec))
    driver.close()

    r.setex(cache_key, 900, json.dumps(results))
    return results


# ─────────────────────────────────────────────────────────────
# GET /papers/{arxiv_id}
# ─────────────────────────────────────────────────────────────
@router.get("/{arxiv_id}")
def get_paper(arxiv_id: str):
    """Return full paper details including authors and categories. Redis-cached 1 hr."""
    cached = get_cached_paper(arxiv_id)
    if cached:
        return cached

    driver = _get_driver()
    paper = None
    with driver.session() as session:
        row = session.run("""
            MATCH (p:Paper {arxiv_id: $arxiv_id})
            OPTIONAL MATCH (a:Author)-[:WROTE]->(p)
            OPTIONAL MATCH (p)-[:HAS_CATEGORY]->(c:Category)
            RETURN p.arxiv_id       AS arxiv_id,
                   p.title          AS title,
                   p.abstract       AS abstract,
                   p.published      AS published,
                   p.citation_count AS citation_count,
                   p.url            AS url,
                   collect(DISTINCT a.name) AS authors,
                   collect(DISTINCT c.name) AS categories
        """, arxiv_id=arxiv_id).single()
        if row:
            paper = dict(row)

    driver.close()
    if not paper:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Paper '{arxiv_id}' not found")

    cache_paper(arxiv_id, paper, ttl=3600)
    return paper
