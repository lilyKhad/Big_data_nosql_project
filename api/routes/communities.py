"""
Phase 6 — Communities Routes
Endpoints for community data read from output/communities.json and Neo4j.
"""

from fastapi import APIRouter, HTTPException
from neo4j import GraphDatabase
from dotenv import load_dotenv
import json, os, sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
load_dotenv()

URI      = os.getenv("NEO4J_URI")
USER     = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")

COMMUNITIES_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "output", "communities.json")
)

router = APIRouter()


def _get_driver():
    return GraphDatabase.driver(URI, auth=(USER, PASSWORD))


def _load_communities() -> list:
    if not os.path.exists(COMMUNITIES_FILE):
        raise HTTPException(
            status_code=503,
            detail="communities.json not found. Run Phase 3 community detection first.",
        )
    with open(COMMUNITIES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


# ─────────────────────────────────────────────────────────────
# GET /communities
# ─────────────────────────────────────────────────────────────
@router.get("/")
def list_communities():
    """Return all communities with their members from communities.json."""
    return _load_communities()


# ─────────────────────────────────────────────────────────────
# GET /communities/stats
# ─────────────────────────────────────────────────────────────
@router.get("/stats")
def community_stats():
    """Return summary statistics about all communities."""
    data = _load_communities()
    sizes = [c["size"] for c in data]
    return {
        "total_communities": len(data),
        "total_authors":     sum(sizes),
        "largest":           max(sizes) if sizes else 0,
        "smallest":          min(sizes) if sizes else 0,
        "average_size":      round(sum(sizes) / len(sizes), 2) if sizes else 0,
        "top_5": sorted(data, key=lambda x: x["size"], reverse=True)[:5],
    }


# ─────────────────────────────────────────────────────────────
# GET /communities/{community_id}
# ─────────────────────────────────────────────────────────────
@router.get("/{community_id}")
def get_community(community_id: int):
    """Return community members and their papers from Neo4j."""
    driver = _get_driver()
    members_data = []
    with driver.session() as session:
        rows = session.run("""
            MATCH (a:Author {community_id: $cid})-[:WROTE]->(p:Paper)
            RETURN a.name AS author, collect(p.title)[..5] AS papers
            ORDER BY a.name
        """, cid=community_id)
        for rec in rows:
            members_data.append({"author": rec["author"], "papers": rec["papers"]})
    driver.close()

    if not members_data:
        raise HTTPException(status_code=404, detail=f"Community {community_id} not found.")

    return {
        "community_id": community_id,
        "name":         f"Community {community_id}",
        "member_count": len(members_data),
        "members":      members_data,
    }
