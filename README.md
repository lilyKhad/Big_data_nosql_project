# Academic Paper Graph — Big Data Pipeline

An end-to-end ETL pipeline that collects academic papers from **arXiv** and **Semantic Scholar**, stores them as a knowledge graph in **Neo4j**, and generates interactive network visualizations for citation analysis, author collaboration, and topic clustering.

---

## Overview

```
arXiv API  ──┐
              ├──► Extract ──► Transform ──► Load (Neo4j) ──► Visualize
Semantic   ──┘
Scholar API
```

The pipeline was built and demonstrated on the query **"graph neural networks"** (50 papers), but it works with any arXiv search query.

---

## Features

- **Resumable extraction** — arXiv results are saved after each paper so a crash mid-fetch picks up where it left off
- **Cross-source enrichment** — arXiv metadata is matched to Semantic Scholar records to add citation counts, citations, and references
- **Data cleaning** — deduplication by title, author validation, abstract normalization, and dual JSON/CSV output
- **Graph storage** — papers, authors, and categories modelled as nodes in Neo4j with `WROTE`, `HAS_CATEGORY`, and `CITES` relationships
- **Interactive visualizations** — three self-contained HTML network graphs (no server needed):
  - Author collaboration network
  - Citation network (directed)
  - Topic/category network
- **Cypher query suite** — ready-to-run queries for top-cited papers, most prolific authors, popular categories, co-authorship, and citation chains

---

## Project Structure

```
bigdata_project/
├── extract/
│   ├── arxiv_extractor.py       Fetch papers from arXiv with resume support
│   └── semantic_scholar.py      Enrich with citation data from Semantic Scholar
├── transform/
│   └── cleaner.py               Deduplicate, validate, and export JSON + CSV
├── load/
│   ├── neo4j_loader.py          Bulk-load cleaned data into Neo4j
│   └── queries.py               Sample Cypher analytics queries
├── visualize/
│   ├── graph_viz.py             Generate pyvis HTML network graphs
│   └── output/                  Generated HTML files (citations, collaboration, topics)
├── output/                      Intermediate and final data files
│   ├── arxiv_raw.json
│   ├── enriched_raw.json
│   ├── clean_papers.json
│   └── clean_papers.csv
├── run_pipeline.py              Run the full Extract → Transform pipeline
├── check.py                     Quick sanity-check on output data
├── fix_encoding.py              Utility to fix UTF-8 encoding issues
└── .env                         API keys (not committed)
```

---

## Prerequisites

- Python 3.9+
- A running **Neo4j** instance (local or cloud) — [Neo4j Desktop](https://neo4j.com/download/) is the easiest way to get started
- A **Semantic Scholar API key** (free — [request here](https://www.semanticscholar.org/product/api))

---

## Installation

```bash
git clone https://github.com/your-username/bigdata_project.git
cd bigdata_project
pip install arxiv requests tqdm pandas neo4j pyvis
```

---

## Configuration

### Environment variables

Create a `.env` file in the project root:

```env
SEMANTIC_SCHOLAR_API_KEY=your_key_here
```

> The Semantic Scholar enrichment step works without a key (public rate limit applies), but an API key gives higher throughput.

### Neo4j credentials

The Neo4j connection is configured directly in the loader and visualization scripts. Update these three values if your setup differs:

```python
URI      = "neo4j://127.0.0.1:7687"
USER     = "neo4j"
PASSWORD = "password123"        # ← change this
```

Files to update: `load/neo4j_loader.py`, `load/queries.py`, `visualize/graph_viz.py`.

---

## Usage

### 1. Run the full ETL pipeline

```bash
python run_pipeline.py
```

This runs the three stages in sequence and writes results to `output/`:

| Stage | Input | Output |
|---|---|---|
| Extract (arXiv) | search query | `output/arxiv_raw.json` |
| Enrich (Semantic Scholar) | `arxiv_raw.json` | `output/enriched_raw.json` |
| Clean | `enriched_raw.json` | `output/clean_papers.json`, `output/clean_papers.csv` |

To change the search query or result count, edit the top of `run_pipeline.py`:

```python
QUERY       = "graph neural networks"
MAX_RESULTS = 50
```

### 2. Load into Neo4j

Make sure your Neo4j instance is running, then:

```bash
python load/neo4j_loader.py
```

This creates the following graph schema:

```
(:Author)-[:WROTE]->(:Paper)-[:HAS_CATEGORY]->(:Category)
(:Paper)-[:CITES]->(:Paper)
```

### 3. Run analytics queries

```bash
python load/queries.py
```

Prints results for:
- Top 10 most-cited papers
- Top 10 most prolific authors
- Top 10 most popular categories
- Papers with the most co-authors
- Sample citation chains

### 4. Generate visualizations

```bash
python visualize/graph_viz.py
```

Writes three self-contained HTML files to `visualize/output/`. Open them directly in any browser — no server required:

| File | Description |
|---|---|
| `collaboration.html` | Author co-authorship network (undirected) |
| `citations.html` | Paper citation graph (directed) |
| `topics.html` | Paper-to-category topic graph |

---

## Graph Model

```
(Author) -[:WROTE]-> (Paper) -[:CITES]-> (Paper)
                        |
                 [:HAS_CATEGORY]
                        |
                        v
                   (Category)
```

**Paper** properties: `arxiv_id`, `title`, `abstract`, `published`, `url`, `citation_count`  
**Author** properties: `name`  
**Category** properties: `name` (arXiv category codes, e.g. `cs.LG`, `stat.ML`)

---

## Notes

- The arXiv extractor adds a 1-second delay between papers and 5 seconds between pages to stay within rate limits. Fetching 50 papers takes a few minutes.
- Semantic Scholar matching is done by title search. Papers with ambiguous or very short titles may not match correctly.
- The `fix_encoding.py` utility can repair JSON files that contain garbled characters from encoding errors.