from neo4j import GraphDatabase
from pyvis.network import Network
import os

URI      = "neo4j://127.0.0.1:7687"
USER     = "neo4j"
PASSWORD = "password123"

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
os.makedirs("visualize/output", exist_ok=True)

def fix_title(filename, title):
    with open(filename, "r", encoding="utf-8") as f:
        content = f.read()
    # Remove the duplicate heading pyvis adds
    content = content.replace("<center><h1>", "<center style='display:none'><h1>")
    # Add our own clean title at the top of body
    content = content.replace("<body>", f"<body><h2 style='text-align:center;font-family:Arial;color:#333;margin:20px'>{title}</h2>")
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)

# 1. Author collaboration network
def author_collaboration():
    net = Network(height="700px", width="100%", bgcolor="#1a1a2e", font_color="white", directed=False)
    net.set_options('{"physics":{"forceAtlas2Based":{"gravitationalConstant":-50},"solver":"forceAtlas2Based"}}')

    with driver.session() as s:
        result = s.run("""
            MATCH (a1:Author)-[:WROTE]->(p:Paper)<-[:WROTE]-(a2:Author)
            WHERE elementId(a1) < elementId(a2)
            RETURN a1.name AS auth1, a2.name AS auth2, p.title AS paper
            LIMIT 100
        """)
        for rec in result:
            net.add_node(rec["auth1"], label=rec["auth1"], color="#00b4d8", size=20)
            net.add_node(rec["auth2"], label=rec["auth2"], color="#00b4d8", size=20)
            net.add_edge(rec["auth1"], rec["auth2"], title=rec["paper"])

    path = "visualize/output/collaboration.html"
    net.save_graph(path)
    fix_title(path, "Author Collaboration Network")
    print("Saved: " + path)

# 2. Citation network
def citation_network():
    net = Network(height="700px", width="100%", bgcolor="#1a1a2e", font_color="white", directed=True)

    with driver.session() as s:
        result = s.run("""
            MATCH (p1:Paper)-[:CITES]->(p2:Paper)
            RETURN p1.title AS from_p, p2.title AS to_p
            LIMIT 80
        """)
        for rec in result:
            net.add_node(rec["from_p"][:40], color="#e63946", size=15)
            net.add_node(rec["to_p"][:40],   color="#457b9d", size=15)
            net.add_edge(rec["from_p"][:40], rec["to_p"][:40])

    path = "visualize/output/citations.html"
    net.save_graph(path)
    fix_title(path, "Citation Network")
    print("Saved: " + path)

# 3. Topic network
def topic_network():
    net = Network(height="700px", width="100%", bgcolor="#1a1a2e", font_color="white", directed=False)

    with driver.session() as s:
        result = s.run("""
            MATCH (p:Paper)-[:HAS_CATEGORY]->(c:Category)
            RETURN p.title AS paper, c.name AS category
            LIMIT 100
        """)
        for rec in result:
            net.add_node(rec["category"], color="#f4a261", size=30, shape="diamond")
            net.add_node(rec["paper"][:40], color="#2a9d8f", size=15)
            net.add_edge(rec["paper"][:40], rec["category"])

    path = "visualize/output/topics.html"
    net.save_graph(path)
    fix_title(path, "Topics Network")
    print("Saved: " + path)

author_collaboration()
citation_network()
topic_network()
driver.close()
print("\nAll done!")