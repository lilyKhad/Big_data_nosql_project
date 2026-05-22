from neo4j import GraphDatabase
import json

URI      = "neo4j://127.0.0.1:7687"
USER     = "neo4j"
PASSWORD = "password123"

def load_data(tx, paper):
    tx.run("""
        MERGE (p:Paper {arxiv_id: $arxiv_id})
        SET p.title          = $title,
            p.abstract       = $abstract,
            p.published      = $published,
            p.url            = $url,
            p.citation_count = $citation_count
    """, **{k: paper[k] for k in
            ['arxiv_id','title','abstract','published','url','citation_count']})

    for author_name in paper['authors']:
        tx.run("""
            MERGE (a:Author {name: $name})
            MERGE (p:Paper  {arxiv_id: $arxiv_id})
            MERGE (a)-[:WROTE]->(p)
        """, name=author_name, arxiv_id=paper['arxiv_id'])

    for cat in paper['categories']:
        tx.run("""
            MERGE (c:Category {name: $name})
            MERGE (p:Paper    {arxiv_id: $arxiv_id})
            MERGE (p)-[:HAS_CATEGORY]->(c)
        """, name=cat, arxiv_id=paper['arxiv_id'])

    for ref in paper.get('references', []):
        cited = ref.get('citedPaper') or ref
        title = cited.get('title', '')
        pid   = cited.get('paperId', '')
        if title:
            tx.run("""
                MERGE (p:Paper {arxiv_id: $arxiv_id})
                MERGE (r:Paper {title: $title})
                ON CREATE SET r.semantic_id = $pid
                MERGE (p)-[:CITES]->(r)
            """, arxiv_id=paper['arxiv_id'], title=title, pid=pid)

with open('output/clean_papers.json', 'r', encoding='utf-8') as f:
    papers = json.load(f)

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
print(f'Loading {len(papers)} papers into Neo4j...')

for i, paper in enumerate(papers):
    with driver.session() as session:
        session.execute_write(load_data, paper)
    print(f'  [{i+1}/{len(papers)}] {paper["title"][:60]}...')

driver.close()
print('Done! All data loaded into Neo4j.')