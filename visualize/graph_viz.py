from neo4j import GraphDatabase
from pyvis.network import Network
from dotenv import load_dotenv
import os
load_dotenv()


URI      = os.getenv("NEO4J_URI")
USER     = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")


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


# 4. Community network  ← NEW (Phase 3)
def community_network():
    """
    Build a PyVis network colored by community_id.
    Reads authors and their community_id from Neo4j.
    """
    COMMUNITY_COLORS = [
        "#e63946", "#2a9d8f", "#e9c46a", "#f4a261", "#264653",
        "#a8dadc", "#457b9d", "#f77f00", "#d62828", "#023e8a",
        "#8338ec", "#06d6a0", "#ffb703", "#fb8500", "#3a86ff",
    ]

    net = Network(height="750px", width="100%", bgcolor="#0d1117",
                  font_color="white", directed=False)
    net.set_options('{"physics":{"forceAtlas2Based":{"gravitationalConstant":-60},"solver":"forceAtlas2Based"}}')

    with driver.session() as s:
        # Nodes: authors with their community_id
        authors_result = s.run("""
            MATCH (a:Author)
            WHERE a.community_id IS NOT NULL
            RETURN a.name AS name, a.community_id AS community_id
            LIMIT 200
        """)
        for rec in authors_result:
            cid   = int(rec["community_id"])
            color = COMMUNITY_COLORS[cid % len(COMMUNITY_COLORS)]
            net.add_node(
                rec["name"],
                label=rec["name"],
                color=color,
                size=18,
                title=f"Community {cid}",
            )

        # Edges: co-authorship
        edges_result = s.run("""
            MATCH (a1:Author)-[:WROTE]->(p:Paper)<-[:WROTE]-(a2:Author)
            WHERE a1.community_id IS NOT NULL AND a2.community_id IS NOT NULL
              AND elementId(a1) < elementId(a2)
            RETURN a1.name AS auth1, a2.name AS auth2, p.title AS paper
            LIMIT 300
        """)
        for rec in edges_result:
            if net.get_node(rec["auth1"]) and net.get_node(rec["auth2"]):
                net.add_edge(rec["auth1"], rec["auth2"], title=rec["paper"])

    path = "visualize/output/communities.html"
    net.save_graph(path)
    fix_title(path, "Author Community Network")
    print("Saved: " + path)


author_collaboration()
citation_network()
topic_network()
community_network()
driver.close()
print("\nAll done!")