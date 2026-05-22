from neo4j import GraphDatabase

from dotenv import load_dotenv
import os
load_dotenv()

URI      = os.getenv("NEO4J_URI")
USER     = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")



driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

def run(title, query):
    print(f"\n{'='*50}")
    print(f" {title}")
    print('='*50)
    with driver.session() as s:
        for rec in s.run(query):
            print(dict(rec))

run("Top 10 most cited papers", """
    MATCH (p:Paper)
    WHERE p.citation_count > 0
    RETURN p.title AS title, p.citation_count AS citations
    ORDER BY citations DESC LIMIT 10
""")

run("Top 10 most prolific authors", """
    MATCH (a:Author)-[:WROTE]->(p:Paper)
    RETURN a.name AS author, count(p) AS papers
    ORDER BY papers DESC LIMIT 10
""")

run("Top 10 most popular categories", """
    MATCH (p:Paper)-[:HAS_CATEGORY]->(c:Category)
    RETURN c.name AS category, count(p) AS papers
    ORDER BY papers DESC LIMIT 10
""")

run("Papers with most co-authors", """
    MATCH (a:Author)-[:WROTE]->(p:Paper)
    RETURN p.title AS paper, count(a) AS num_authors
    ORDER BY num_authors DESC LIMIT 10
""")

run("Citation chains (paper cites paper)", """
    MATCH (p1:Paper)-[:CITES]->(p2:Paper)
    RETURN p1.title AS from_paper, p2.title AS to_paper
    LIMIT 10
""")

driver.close()
