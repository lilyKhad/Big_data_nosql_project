import requests
import json
import time
import os
from tqdm import tqdm

BASE_URL = "https://api.semanticscholar.org/graph/v1"

def search_paper_by_title(title):
    """Find a paper on Semantic Scholar by its title."""
    url = f"{BASE_URL}/paper/search"
    params = {
        "query": title,
        "limit": 1,
        "fields": "paperId,title,year,citationCount,authors"
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        if data.get("data"):
            return data["data"][0]
    except Exception as e:
        print(f"  Error searching '{title[:40]}...': {e}")
    return None

def fetch_citations(paper_id, limit=10):
    """Get papers that cite this paper."""
    url = f"{BASE_URL}/paper/{paper_id}/citations"
    params = {"fields": "paperId,title,year,authors", "limit": limit}
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        return r.json().get("data", [])
    except:
        return []

def fetch_references(paper_id, limit=10):
    """Get papers this paper references."""
    url = f"{BASE_URL}/paper/{paper_id}/references"
    params = {"fields": "paperId,title,year,authors", "limit": limit}
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        return r.json().get("data", [])
    except:
        return []

def enrich_papers(arxiv_papers):
    """Add Semantic Scholar data to arXiv papers."""
    enriched = []
    
    print(f"\n Enriching {len(arxiv_papers)} papers with Semantic Scholar...")
    
    for paper in tqdm(arxiv_papers):
        result = search_paper_by_title(paper["title"])
        
        if result:
            ss_id = result.get("paperId")
            paper["semantic_scholar_id"] = ss_id
            paper["citation_count"] = result.get("citationCount", 0)
            
            # Fetch citations and references
            paper["citations"]  = fetch_citations(ss_id, limit=5)
            paper["references"] = fetch_references(ss_id, limit=5)
        else:
            paper["semantic_scholar_id"] = None
            paper["citation_count"] = 0
            paper["citations"]  = []
            paper["references"] = []
        
        enriched.append(paper)
        time.sleep(0.5)  # polite delay to avoid rate limiting
    
    return enriched

if __name__ == "__main__":
    # Load arXiv data first
    with open("output/arxiv_raw.json", "r", encoding="utf-8") as f:
        arxiv_papers = json.load(f)
    
    enriched = enrich_papers(arxiv_papers)
    
    with open("output/enriched_raw.json", "w", encoding="utf-8") as f:
        json.dump(enriched, f, indent=2, ensure_ascii=False)
    
    print(f"\n Saved to output/enriched_raw.json")