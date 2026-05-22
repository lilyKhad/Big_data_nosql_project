"""
Main Pipeline Orchestrator
Runs all phases in order: Extract → Enrich → Clean → Load → Recommend → Community → DB → Cache
"""

import json
import os

os.makedirs("output", exist_ok=True)

# ═══════════════════════════════════════════════════════════════
# PHASE 1 — EXTRACT, ENRICH, CLEAN, LOAD (existing)
# ═══════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  PHASE 1 — DATA PIPELINE")
print("="*60)

from extract.arxiv_extractor import fetch_arxiv_papers
from extract.semantic_scholar import enrich_papers
from transform.cleaner import clean_papers

QUERY       = "graph neural networks"
MAX_RESULTS = 50

# Step 1: Extract from arXiv
papers = fetch_arxiv_papers(QUERY, MAX_RESULTS)
with open("output/arxiv_raw.json", "w", encoding="utf-8") as f:
    json.dump(papers, f, indent=2, ensure_ascii=False)

# Step 2: Enrich with Semantic Scholar
enriched = enrich_papers(papers)
with open("output/enriched_raw.json", "w", encoding="utf-8") as f:
    json.dump(enriched, f, indent=2, ensure_ascii=False)

# Step 3: Clean
clean_papers("output/enriched_raw.json", "output/clean_papers.json")

print("\n Pipeline Phase 1 complete! Clean data ready for Neo4j.")

# Load clean papers for use in later phases
with open("output/clean_papers.json", "r", encoding="utf-8") as f:
    all_papers = json.load(f)

# Step 4: Load into Neo4j
from load.neo4j_loader import load_to_neo4j
load_to_neo4j(all_papers)

print("\n" + "="*60)
print("  PHASE 6 — GRAPH VISUALIZATIONS (HTML Generation)")
print("="*60)
import subprocess
try:
    print("Generating author_collaboration, citation_network, topic_network, and community_network...")
    subprocess.run(["python", "visualize/graph_viz.py"], check=True)
except Exception as e:
    print(f"Error generating visualizations: {e}")

first_paper_id = all_papers[0]["arxiv_id"] if all_papers else None
print(f"\n First paper arxiv_id: {first_paper_id}")

# ═══════════════════════════════════════════════════════════════
# PHASE 2 — RECOMMENDATION SYSTEM
# ═══════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  PHASE 2 — RECOMMENDATION SYSTEM")
print("="*60)

if first_paper_id:
    from recommend.graph_recommender import (
        print_recommendations,
        recommend_combined_with_score,
    )
    from recommend.tfidf_recommender import (
        print_tfidf_recommendations,
        recommend_hybrid,
    )

    # Graph-based recommendations (all 4 methods printed)
    print_recommendations(first_paper_id)

    # TF-IDF recommendations
    print_tfidf_recommendations(first_paper_id)

    # Hybrid recommendations
    print(f"\n{'='*60}")
    print("  HYBRID RECOMMENDATIONS (TF-IDF 40% + Graph 60%)")
    print(f"{'='*60}")
    hybrid_results = recommend_hybrid(
        first_paper_id,
        recommend_combined_with_score,
        top_n=5,
    )
    for i, r in enumerate(hybrid_results, 1):
        print(
            f"  {i}. final={r['final_score']:.4f} "
            f"(tfidf={r['tfidf_score']:.4f}, graph={r['graph_score']:.4f}) "
            f"| {r['title'][:55]}..."
        )
else:
    print("  Skipping Phase 2 — no papers found.")

# ═══════════════════════════════════════════════════════════════
# PHASE 3 — COMMUNITY DETECTION
# ═══════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  PHASE 3 — COMMUNITY DETECTION")
print("="*60)

from community_detection.detection import (
    build_coauthor_graph,
    detect_communities,
    save_communities_to_neo4j,
    save_communities_to_json,
    get_community_stats,
)

G         = build_coauthor_graph()
partition = detect_communities(G)
save_communities_to_neo4j(partition)
save_communities_to_json(partition)
get_community_stats(partition)

# ═══════════════════════════════════════════════════════════════
# PHASE 4 — MONGODB USER SYSTEM
# ═══════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  PHASE 4 — MONGODB USER SYSTEM")
print("="*60)

from database.mongo_client import (
    create_user, get_user,
    record_view, get_user_views,
    rate_paper, get_user_ratings, get_paper_rating,
    bookmark_paper, get_user_bookmarks,
    record_search, get_popular_searches,
)

# Create test user
mongo_uid = create_user("Alice Researcher", "alice@pipeline.com", ["NLP", "graphs"])
if mongo_uid is None:
    user_doc = get_user("alice@pipeline.com")
    mongo_uid = str(user_doc["_id"]) if user_doc else "unknown"

if first_paper_id and mongo_uid:
    record_view(mongo_uid, first_paper_id)
    rate_paper(mongo_uid, first_paper_id, 5)
    bookmark_paper(mongo_uid, first_paper_id)
    record_search(mongo_uid, "graph neural networks")

    print("\n  --- User Views ---")
    for v in get_user_views(mongo_uid, limit=3):
        print("   ", v)

    print("\n  --- User Ratings ---")
    for r in get_user_ratings(mongo_uid):
        print("   ", r)

    print("\n  --- Paper Rating Stats ---")
    print("   ", get_paper_rating(first_paper_id))

    print("\n  --- User Bookmarks ---")
    for b in get_user_bookmarks(mongo_uid):
        print("   ", b)

    print("\n  --- Popular Searches ---")
    for s in get_popular_searches(limit=5):
        print("   ", s)

# ═══════════════════════════════════════════════════════════════
# PHASE 5 — REDIS CACHING
# ═══════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("  PHASE 5 — REDIS CACHING")
print("="*60)

from database.redis_client import (
    cache_recommendations,
    get_cached_recommendations,
    cache_top_papers,
    get_cached_top_papers,
)
import redis as _redis_pkg

try:
    _r = _redis_pkg.Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", 6379)),
        decode_responses=True,
    )
    ping_result = _r.ping()
    print(f"  Redis connection: {'OK' if ping_result else 'FAILED'}")

    # Cache fake recommendations for test_user
    fake_recs = [
        {"arxiv_id": "2301.00001", "title": "Paper A", "score": 0.95},
        {"arxiv_id": "2301.00002", "title": "Paper B", "score": 0.87},
    ]
    cache_recommendations("test_pipeline_user", fake_recs)
    retrieved = get_cached_recommendations("test_pipeline_user")
    print(f"  Retrieved from cache: {[r['arxiv_id'] for r in (retrieved or [])]}")

    # Cache top 5 papers
    top5 = [
        {"arxiv_id": p["arxiv_id"], "title": p["title"],
         "citation_count": p.get("citation_count", 0)}
        for p in sorted(all_papers, key=lambda x: x.get("citation_count", 0), reverse=True)[:5]
    ]
    cache_top_papers(top5)
    cached_top = get_cached_top_papers()
    print(f"  Top papers cached: {[p['arxiv_id'] for p in (cached_top or [])]}")

except Exception as e:
    print(f"  [Phase 5] Redis not available: {e}")

print("\n" + "="*60)
print("  ALL PHASES COMPLETE")
print("="*60)
print("""
  To start the API server, run:
    uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

  API docs available at:
    http://localhost:8000/docs

  To start Kafka consumers, run:
    python kafka/consumer.py

  To run Kafka arXiv producer:
    python kafka/producer_arxiv.py

  To run Spark batch processor:
    python spark/batch_processor.py

  To run Spark streaming processor:
    python spark/stream_processor.py
""")