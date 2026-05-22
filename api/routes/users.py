"""
Phase 6 — Users Routes
Endpoints for user registration, history, views, ratings, bookmarks.
Connects to MongoDB (Phase 4) and Redis invalidation (Phase 5).
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import List, Optional
import sys, os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from database.mongo_client import (
    create_user, get_user, authenticate_user,
    record_view, get_user_views,
    rate_paper, get_user_ratings,
    bookmark_paper, get_user_bookmarks,
    record_search,
)
from database.redis_client import invalidate_user_cache

router = APIRouter()


class RegisterBody(BaseModel):
    name: str
    email: str
    password: str
    interests: Optional[List[str]] = []

class LoginBody(BaseModel):
    email: str
    password: str

class RateBody(BaseModel):
    score: int


# ─────────────────────────────────────────────────────────────
# POST /users/register
# ─────────────────────────────────────────────────────────────
@router.post("/register")
def register_user(body: RegisterBody):
    """Create a new user in MongoDB."""
    uid = create_user(body.name, body.email, body.interests, body.password)
    if uid is None:
        raise HTTPException(status_code=409, detail=f"Email '{body.email}' already registered.")
    
    # get user details to return them
    user = get_user(body.email)
    user.pop("password", None) # remove password before returning
    return {"user_id": uid, "user": user, "message": "User created successfully."}

# ─────────────────────────────────────────────────────────────
# POST /users/login
# ─────────────────────────────────────────────────────────────
@router.post("/login")
def login_user(body: LoginBody):
    """Authenticate a user."""
    user = authenticate_user(body.email, body.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    user.pop("password", None)
    return {"user_id": user["_id"], "user": user, "message": "Login successful."}


# ─────────────────────────────────────────────────────────────
# GET /users/{user_id}/history
# ─────────────────────────────────────────────────────────────
@router.get("/{user_id}/history")
def get_user_history(user_id: str):
    """Return combined views, ratings, bookmarks for a user."""
    return {
        "user_id":   user_id,
        "views":     get_user_views(user_id),
        "ratings":   get_user_ratings(user_id),
        "bookmarks": get_user_bookmarks(user_id),
    }


# ─────────────────────────────────────────────────────────────
# POST /users/{user_id}/view/{arxiv_id}
# ─────────────────────────────────────────────────────────────
@router.post("/{user_id}/view/{arxiv_id}")
def view_paper(user_id: str, arxiv_id: str):
    """Record a paper view and invalidate user recommendation cache."""
    record_view(user_id, arxiv_id)
    invalidate_user_cache(user_id)
    return {"success": True, "action": "view", "arxiv_id": arxiv_id}


# ─────────────────────────────────────────────────────────────
# POST /users/{user_id}/rate/{arxiv_id}
# ─────────────────────────────────────────────────────────────
@router.post("/{user_id}/rate/{arxiv_id}")
def rate_paper_endpoint(user_id: str, arxiv_id: str, body: RateBody):
    """Rate a paper (1-5) and invalidate user recommendation cache."""
    if not 1 <= body.score <= 5:
        raise HTTPException(status_code=422, detail="Score must be between 1 and 5.")
    rate_paper(user_id, arxiv_id, body.score)
    invalidate_user_cache(user_id)
    return {"success": True, "action": "rate", "arxiv_id": arxiv_id, "score": body.score}


# ─────────────────────────────────────────────────────────────
# POST /users/{user_id}/bookmark/{arxiv_id}
# ─────────────────────────────────────────────────────────────
@router.post("/{user_id}/bookmark/{arxiv_id}")
def bookmark_paper_endpoint(user_id: str, arxiv_id: str):
    """Bookmark a paper for a user."""
    bookmark_paper(user_id, arxiv_id)
    return {"success": True, "action": "bookmark", "arxiv_id": arxiv_id}
