"""
Phase 2 — TF-IDF Text-based Recommendation + Hybrid Recommender
Uses scikit-learn TfidfVectorizer on paper title + abstract.
"""

import json
import os
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "output", "clean_papers.json")


def load_papers() -> list:
    """Read and return output/clean_papers.json as a list."""
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_tfidf_matrix(papers: list):
    """
    Combine title + abstract for each paper, build TF-IDF matrix.
    Returns (matrix, vectorizer, corpus).
    """
    corpus = [
        (p.get("title", "") + " " + p.get("abstract", "")).strip()
        for p in papers
    ]
    vectorizer = TfidfVectorizer(
        stop_words="english",
        max_features=5000,
        ngram_range=(1, 2),
    )
    matrix = vectorizer.fit_transform(corpus)
    return matrix, vectorizer, corpus


def recommend_by_tfidf(arxiv_id: str, top_n: int = 5) -> list:
    """
    Compute cosine similarity between target paper and all others.
    Returns list of {arxiv_id, title, similarity}.
    """
    papers = load_papers()
    id_to_idx = {p["arxiv_id"]: i for i, p in enumerate(papers)}

    if arxiv_id not in id_to_idx:
        print(f"[TF-IDF] Paper '{arxiv_id}' not found in clean_papers.json")
        return []

    idx = id_to_idx[arxiv_id]
    matrix, _, _ = build_tfidf_matrix(papers)

    target_vec = matrix[idx]
    sims = cosine_similarity(target_vec, matrix).flatten()
    sims[idx] = -1  # exclude the paper itself

    top_indices = np.argsort(sims)[::-1][:top_n]
    results = []
    for i in top_indices:
        results.append({
            "arxiv_id":  papers[i]["arxiv_id"],
            "title":     papers[i]["title"],
            "similarity": float(sims[i]),
        })
    return results


def recommend_hybrid(arxiv_id: str, graph_recommender_fn, top_n: int = 5) -> list:
    """
    Combine TF-IDF scores (40%) and graph scores (60%) into a final score.
    graph_recommender_fn should be recommend_combined_with_score from graph_recommender.py.
    Returns list of {arxiv_id, title, tfidf_score, graph_score, final_score}.
    """
    tfidf_results = recommend_by_tfidf(arxiv_id, top_n=20)
    graph_results = graph_recommender_fn(arxiv_id, top_n=20)

    # Build lookup dicts
    tfidf_map = {r["arxiv_id"]: r["similarity"] for r in tfidf_results if r["arxiv_id"]}
    graph_map  = {r["arxiv_id"]: r["score"]      for r in graph_results  if r["arxiv_id"]}
    title_map  = {r["arxiv_id"]: r["title"]       for r in tfidf_results if r["arxiv_id"]}
    title_map.update({r["arxiv_id"]: r["title"]   for r in graph_results  if r["arxiv_id"]})

    # Normalize graph scores to 0-1
    max_graph = max(graph_map.values(), default=1) or 1
    graph_map = {aid: sc / max_graph for aid, sc in graph_map.items()}

    # Normalize tfidf scores to 0-1 (already 0-1 but ensure)
    max_tfidf = max(tfidf_map.values(), default=1) or 1
    tfidf_map = {aid: sc / max_tfidf for aid, sc in tfidf_map.items()}

    # Union of all paper IDs
    all_ids = set(tfidf_map.keys()) | set(graph_map.keys())
    all_ids.discard(arxiv_id)

    scored = []
    for aid in all_ids:
        ts = tfidf_map.get(aid, 0.0)
        gs = graph_map.get(aid, 0.0)
        fs = 0.4 * ts + 0.6 * gs
        scored.append({
            "arxiv_id":    aid,
            "title":       title_map.get(aid, ""),
            "tfidf_score": round(ts, 4),
            "graph_score": round(gs, 4),
            "final_score": round(fs, 4),
        })

    scored.sort(key=lambda x: x["final_score"], reverse=True)
    return scored[:top_n]


def print_tfidf_recommendations(arxiv_id: str):
    """Print formatted TF-IDF results to console."""
    print(f"\n{'='*60}")
    print(f"  TF-IDF RECOMMENDATIONS FOR: {arxiv_id}")
    print(f"{'='*60}")
    recs = recommend_by_tfidf(arxiv_id, top_n=5)
    if recs:
        for i, r in enumerate(recs, 1):
            print(f"  {i}. [{r['similarity']:.4f}] {r['title'][:60]}...")
    else:
        print("  No results found.")
    print()


# ─────────────────────────────────────────────────────────────
# STANDALONE TEST
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    from recommend.graph_recommender import recommend_combined_with_score

    papers = load_papers()
    if not papers:
        print("No papers found.")
    else:
        test_id = papers[0]["arxiv_id"]
        print(f"Testing TF-IDF for: {test_id}")
        print_tfidf_recommendations(test_id)

        print(f"\n{'='*60}")
        print("  HYBRID RECOMMENDATIONS")
        print(f"{'='*60}")
        hybrid = recommend_hybrid(test_id, recommend_combined_with_score, top_n=5)
        for i, r in enumerate(hybrid, 1):
            print(f"  {i}. final={r['final_score']:.4f} "
                  f"(tfidf={r['tfidf_score']:.4f}, graph={r['graph_score']:.4f}) "
                  f"| {r['title'][:55]}...")
