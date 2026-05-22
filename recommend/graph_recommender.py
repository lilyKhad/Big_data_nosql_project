"""
Phase 2 — Graph-based Recommendation System
Connects to Neo4j and provides 5 recommendation methods using Cypher queries.
"""

from neo4j import GraphDatabase
from dotenv import load_dotenv
import os

load_dotenv()

URI      = os.getenv("NEO4J_URI")
USER     = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")


def _get_driver():
    return GraphDatabase.driver(URI, auth=(USER, PASSWORD))


# ─────────────────────────────────────────────────────────────
# METHOD 1: Recommend by shared categories
# ─────────────────────────────────────────────────────────────
def recommend_by_category(arxiv_id: str, top_n: int = 5) -> list:
    """
    Find papers that share the most categories with the input paper.
    Returns list of {arxiv_id, title, citation_count, shared_categories}.
    """
    driver = _get_driver()
    query = """
        MATCH (p:Paper {arxiv_id: $arxiv_id})-[:HAS_CATEGORY]->(c:Category)
              <-[:HAS_CATEGORY]-(rec:Paper)
        WHERE rec.arxiv_id <> $arxiv_id
        RETURN rec.arxiv_id        AS arxiv_id,
               rec.title           AS title,
               rec.citation_count  AS citation_count,
               count(c)            AS shared_categories
        ORDER BY shared_categories DESC
        LIMIT $top_n
    """
    results = []
    with driver.session() as session:
        for rec in session.run(query, arxiv_id=arxiv_id, top_n=top_n):
            results.append({
                "arxiv_id":          rec["arxiv_id"],
                "title":             rec["title"],
                "citation_count":    rec["citation_count"],
                "shared_categories": rec["shared_categories"],
            })
    driver.close()
    return results


# ─────────────────────────────────────────────────────────────
# METHOD 2: Recommend by shared authors
# ─────────────────────────────────────────────────────────────
def recommend_by_author(arxiv_id: str, top_n: int = 5) -> list:
    """
    Find papers written by the same authors as the input paper.
    Returns list of {arxiv_id, title, citation_count, shared_authors}.
    """
    driver = _get_driver()
    query = """
        MATCH (a:Author)-[:WROTE]->(p:Paper {arxiv_id: $arxiv_id})
        MATCH (a)-[:WROTE]->(rec:Paper)
        WHERE rec.arxiv_id <> $arxiv_id
        RETURN rec.arxiv_id        AS arxiv_id,
               rec.title           AS title,
               rec.citation_count  AS citation_count,
               count(a)            AS shared_authors
        ORDER BY shared_authors DESC
        LIMIT $top_n
    """
    results = []
    with driver.session() as session:
        for rec in session.run(query, arxiv_id=arxiv_id, top_n=top_n):
            results.append({
                "arxiv_id":       rec["arxiv_id"],
                "title":          rec["title"],
                "citation_count": rec["citation_count"],
                "shared_authors": rec["shared_authors"],
            })
    driver.close()
    return results


# ─────────────────────────────────────────────────────────────
# METHOD 3: Recommend by citation co-occurrence
# ─────────────────────────────────────────────────────────────
def recommend_by_citations(arxiv_id: str, top_n: int = 5) -> list:
    """
    Find papers that are cited by papers that also cite the input paper
    ("papers also read by people who read this").
    Returns list of {arxiv_id, title, citation_count, connection_strength}.
    """
    driver = _get_driver()
    query = """
        MATCH (p:Paper {arxiv_id: $arxiv_id})<-[:CITES]-(shared:Paper)-[:CITES]->(rec:Paper)
        WHERE rec.arxiv_id <> $arxiv_id
        RETURN rec.arxiv_id        AS arxiv_id,
               rec.title           AS title,
               rec.citation_count  AS citation_count,
               count(shared)       AS connection_strength
        ORDER BY connection_strength DESC
        LIMIT $top_n
    """
    results = []
    with driver.session() as session:
        for rec in session.run(query, arxiv_id=arxiv_id, top_n=top_n):
            results.append({
                "arxiv_id":           rec["arxiv_id"],
                "title":              rec["title"],
                "citation_count":     rec["citation_count"],
                "connection_strength": rec["connection_strength"],
            })
    driver.close()
    return results


# ─────────────────────────────────────────────────────────────
# METHOD 4: Combined weighted recommendation
# ─────────────────────────────────────────────────────────────
def recommend_combined(arxiv_id: str, top_n: int = 5) -> list:
    """
    Merge results from all 3 methods with weighted scoring:
      category match  = 3 pts per shared category
      author match    = 2 pts per shared author
      citation match  = 1 pt  per connection
    Returns list of {arxiv_id, title, score}.
    """
    scores: dict = {}
    titles: dict = {}

    for item in recommend_by_category(arxiv_id, top_n=20):
        aid = item["arxiv_id"]
        if aid:
            scores[aid] = scores.get(aid, 0) + 3 * item["shared_categories"]
            titles[aid] = item["title"]

    for item in recommend_by_author(arxiv_id, top_n=20):
        aid = item["arxiv_id"]
        if aid:
            scores[aid] = scores.get(aid, 0) + 2 * item["shared_authors"]
            titles[aid] = item["title"]

    for item in recommend_by_citations(arxiv_id, top_n=20):
        aid = item["arxiv_id"]
        if aid:
            scores[aid] = scores.get(aid, 0) + 1 * item["connection_strength"]
            titles[aid] = item["title"]

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
    return [{"arxiv_id": aid, "title": titles[aid], "score": sc} for aid, sc in ranked]


# ─────────────────────────────────────────────────────────────
# METHOD 5: Combined with score — used as input for hybrid recommender
# ─────────────────────────────────────────────────────────────
def recommend_combined_with_score(arxiv_id: str, top_n: int = 20) -> list:
    """
    Same as recommend_combined but always returns top 20.
    Used as graph_recommender_fn in tfidf_recommender.recommend_hybrid().
    """
    return recommend_combined(arxiv_id, top_n=top_n)


# ─────────────────────────────────────────────────────────────
# PRINT HELPER
# ─────────────────────────────────────────────────────────────
def print_recommendations(arxiv_id: str):
    """Print all 4 recommendation methods results in formatted way."""
    print(f"\n{'='*60}")
    print(f"  GRAPH RECOMMENDATIONS FOR: {arxiv_id}")
    print(f"{'='*60}")

    print("\n[Method 1] By Shared Categories:")
    recs = recommend_by_category(arxiv_id)
    if recs:
        for i, r in enumerate(recs, 1):
            print(f"  {i}. {r['title'][:60]}... | shared_categories={r['shared_categories']}")
    else:
        print("  No results found.")

    print("\n[Method 2] By Shared Authors:")
    recs = recommend_by_author(arxiv_id)
    if recs:
        for i, r in enumerate(recs, 1):
            print(f"  {i}. {r['title'][:60]}... | shared_authors={r['shared_authors']}")
    else:
        print("  No results found.")

    print("\n[Method 3] By Citation Co-occurrence:")
    recs = recommend_by_citations(arxiv_id)
    if recs:
        for i, r in enumerate(recs, 1):
            print(f"  {i}. {r['title'][:60]}... | connection_strength={r['connection_strength']}")
    else:
        print("  No results found.")

    print("\n[Method 4] Combined Weighted Score:")
    recs = recommend_combined(arxiv_id)
    if recs:
        for i, r in enumerate(recs, 1):
            print(f"  {i}. {r['title'][:60]}... | score={r['score']}")
    else:
        print("  No results found.")

    print(f"\n{'='*60}\n")


# ─────────────────────────────────────────────────────────────
# STANDALONE TEST
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json
    with open("output/clean_papers.json", "r", encoding="utf-8") as f:
        papers = json.load(f)

    if papers:
        test_id = papers[0]["arxiv_id"]
        print(f"Testing recommendations for paper: {test_id}")
        print_recommendations(test_id)
    else:
        print("No papers found in clean_papers.json")
