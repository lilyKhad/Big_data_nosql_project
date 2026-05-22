from extract.arxiv_extractor import fetch_arxiv_papers
from extract.semantic_scholar import enrich_papers
from transform.cleaner import clean_papers
import json, os

QUERY       = "graph neural networks"
MAX_RESULTS = 50

os.makedirs("output", exist_ok=True)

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

print("\n Pipeline complete! Clean data ready for Neo4j.")