"""
Phase 6 — FastAPI Main Application
Mounts all route modules and configures CORS.
Run: uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from api.routes import papers, recommendations, users, communities

app = FastAPI(
    title="Scientific Papers API",
    description="REST API for the BigData scientific publications analysis system.",
    version="1.0.0",
)

# Allow any browser frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(papers.router,          prefix="/papers",        tags=["Papers"])
app.include_router(recommendations.router, prefix="/recommend",     tags=["Recommendations"])
app.include_router(users.router,           prefix="/users",         tags=["Users"])
app.include_router(communities.router,     prefix="/communities",   tags=["Communities"])


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "Scientific Papers API is running"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
