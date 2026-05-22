"""
Phase 4 — MongoDB User System
Stores all user interaction data: views, ratings, bookmarks, searches.
Collections: users, views, ratings, bookmarks, searches
"""

from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime
import os

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB  = os.getenv("MONGO_DB",  "bigdata_papers")

_client = None


def _get_db():
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
    return _client[MONGO_DB]


# ─────────────────────────────────────────────────────────────
# USER FUNCTIONS
# ─────────────────────────────────────────────────────────────
def create_user(name: str, email: str, interests: list = None, password: str = None) -> str | None:
    """
    Create a new user. Returns inserted user_id as string,
    or None if email already exists.
    """
    if interests is None:
        interests = []
    db = _get_db()
    if db.users.find_one({"email": email}):
        print(f"[MongoDB] User with email '{email}' already exists.")
        return None
    user_doc = {
        "name":       name,
        "email":      email,
        "interests":  interests,
        "created_at": datetime.utcnow(),
    }
    if password is not None:
        user_doc["password"] = password
    
    result = db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    print(f"[MongoDB] Created user '{name}' → id={user_id}")
    return user_id


def get_user(email: str) -> dict | None:
    """Find and return user by email."""
    db = _get_db()
    user = db.users.find_one({"email": email})
    if user:
        user["_id"] = str(user["_id"])
    return user

def authenticate_user(email: str, password: str) -> dict | None:
    """Check email and password and return user if correct."""
    db = _get_db()
    user = db.users.find_one({"email": email, "password": password})
    if user:
        user["_id"] = str(user["_id"])
    return user


# ─────────────────────────────────────────────────────────────
# VIEW FUNCTIONS
# ─────────────────────────────────────────────────────────────
def record_view(user_id: str, arxiv_id: str):
    """Record that a user viewed a paper (allows duplicates)."""
    db = _get_db()
    db.views.insert_one({
        "user_id":   user_id,
        "arxiv_id":  arxiv_id,
        "viewed_at": datetime.utcnow(),
    })
    print(f"[MongoDB] Recorded view: user={user_id}, paper={arxiv_id}")


def get_user_views(user_id: str, limit: int = 20) -> list:
    """Return last N views for user, sorted by viewed_at descending."""
    db = _get_db()
    cursor = db.views.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("viewed_at", -1).limit(limit)
    return list(cursor)


# ─────────────────────────────────────────────────────────────
# RATING FUNCTIONS
# ─────────────────────────────────────────────────────────────
def rate_paper(user_id: str, arxiv_id: str, score: int):
    """
    Rate a paper (score must be 1-5).
    Uses upsert: updates if rating exists, creates if not.
    """
    if score < 1 or score > 5:
        print(f"[MongoDB] Invalid score {score} — must be between 1 and 5.")
        return
    db = _get_db()
    db.ratings.update_one(
        {"user_id": user_id, "arxiv_id": arxiv_id},
        {"$set": {
            "score":    score,
            "rated_at": datetime.utcnow(),
        }},
        upsert=True,
    )
    print(f"[MongoDB] Rated paper={arxiv_id} with score={score} by user={user_id}")


def get_paper_rating(arxiv_id: str) -> dict:
    """Return average rating and count for a paper using aggregation."""
    db = _get_db()
    pipeline = [
        {"$match": {"arxiv_id": arxiv_id}},
        {"$group": {
            "_id":     "$arxiv_id",
            "average": {"$avg": "$score"},
            "count":   {"$sum": 1},
        }},
    ]
    result = list(db.ratings.aggregate(pipeline))
    if result:
        return {"average": round(result[0]["average"], 2), "count": result[0]["count"]}
    return {"average": None, "count": 0}


def get_user_ratings(user_id: str) -> list:
    """Return all ratings by a user."""
    db = _get_db()
    return list(db.ratings.find({"user_id": user_id}, {"_id": 0}))


# ─────────────────────────────────────────────────────────────
# BOOKMARK FUNCTIONS
# ─────────────────────────────────────────────────────────────
def bookmark_paper(user_id: str, arxiv_id: str):
    """Bookmark a paper for a user (no duplicates)."""
    db = _get_db()
    if db.bookmarks.find_one({"user_id": user_id, "arxiv_id": arxiv_id}):
        print(f"[MongoDB] Already bookmarked: user={user_id}, paper={arxiv_id}")
        return
    db.bookmarks.insert_one({
        "user_id":       user_id,
        "arxiv_id":      arxiv_id,
        "bookmarked_at": datetime.utcnow(),
    })
    print(f"[MongoDB] Bookmarked paper={arxiv_id} for user={user_id}")


def get_user_bookmarks(user_id: str) -> list:
    """Return all bookmarks for a user."""
    db = _get_db()
    return list(db.bookmarks.find({"user_id": user_id}, {"_id": 0}))


# ─────────────────────────────────────────────────────────────
# SEARCH FUNCTIONS
# ─────────────────────────────────────────────────────────────
def record_search(user_id: str, query: str):
    """Record a search query by a user."""
    db = _get_db()
    db.searches.insert_one({
        "user_id":     user_id,
        "query":       query,
        "searched_at": datetime.utcnow(),
    })
    print(f"[MongoDB] Recorded search: user={user_id}, query='{query}'")


def get_popular_searches(limit: int = 10) -> list:
    """Return top N most searched queries by frequency."""
    db = _get_db()
    pipeline = [
        {"$group": {"_id": "$query", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": limit},
        {"$project": {"_id": 0, "query": "$_id", "count": 1}},
    ]
    return list(db.searches.aggregate(pipeline))


# ─────────────────────────────────────────────────────────────
# STANDALONE TEST
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import json

    with open("output/clean_papers.json", "r", encoding="utf-8") as f:
        papers = json.load(f)

    first_paper = papers[0]["arxiv_id"] if papers else "test_paper_001"

    # Create test user
    uid = create_user("Alice Researcher", "alice@example.com", ["NLP", "graphs"])
    if uid is None:
        uid = str(get_user("alice@example.com")["_id"])

    # Record interactions
    record_view(uid, first_paper)
    rate_paper(uid, first_paper, 5)
    bookmark_paper(uid, first_paper)
    record_search(uid, "graph neural networks")

    # Retrieve and print
    print("\n--- Views ---")
    for v in get_user_views(uid):
        print(" ", v)

    print("\n--- Ratings ---")
    for r in get_user_ratings(uid):
        print(" ", r)

    print("\n--- Paper Rating Stats ---")
    print(" ", get_paper_rating(first_paper))

    print("\n--- Bookmarks ---")
    for b in get_user_bookmarks(uid):
        print(" ", b)

    print("\n--- Popular Searches ---")
    for s in get_popular_searches():
        print(" ", s)
