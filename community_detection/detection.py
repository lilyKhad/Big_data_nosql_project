"""
Phase 3 — Community Detection
Builds co-authorship graph from Neo4j, runs Louvain algorithm,
saves community assignments back to Neo4j and to JSON.
"""

import json
import os
import networkx as nx
import community as community_louvain   # python-louvain package
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()

URI      = os.getenv("NEO4J_URI")
USER     = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "output", "communities.json")


def _get_driver():
    return GraphDatabase.driver(URI, auth=(USER, PASSWORD))


# ─────────────────────────────────────────────────────────────
# STEP 1: Build co-authorship graph from Neo4j
# ─────────────────────────────────────────────────────────────
def build_coauthor_graph() -> nx.Graph:
    """
    Query Neo4j for co-authorship pairs, build a weighted NetworkX graph.
    Nodes = authors, edges = co-authored papers (weight = # shared papers).
    """
    driver = _get_driver()
    query = """
        MATCH (a1:Author)-[:WROTE]->(p:Paper)<-[:WROTE]-(a2:Author)
        WHERE a1.name < a2.name
        RETURN a1.name AS author1, a2.name AS author2, count(p) AS collaborations
    """
    G = nx.Graph()
    with driver.session() as session:
        results = list(session.run(query))

    driver.close()

    for rec in results:
        a1   = rec["author1"]
        a2   = rec["author2"]
        collab = rec["collaborations"]
        G.add_node(a1)
        G.add_node(a2)
        if G.has_edge(a1, a2):
            G[a1][a2]["weight"] += collab
        else:
            G.add_edge(a1, a2, weight=collab)

    print(f"[Community] Co-authorship graph built: "
          f"{G.number_of_nodes()} authors, {G.number_of_edges()} collaborations")
    return G


# ─────────────────────────────────────────────────────────────
# STEP 2: Run Louvain community detection
# ─────────────────────────────────────────────────────────────
def detect_communities(G: nx.Graph) -> dict:
    """
    Run Louvain algorithm on the graph.
    Returns partition dict: {author_name: community_id}
    """
    if G.number_of_nodes() == 0:
        print("[Community] Graph is empty — no communities to detect.")
        return {}

    partition = community_louvain.best_partition(G, weight="weight")

    # Count community sizes
    community_sizes: dict = {}
    for cid in partition.values():
        community_sizes[cid] = community_sizes.get(cid, 0) + 1

    num_communities = len(community_sizes)
    print(f"[Community] Detected {num_communities} communities:")
    for cid in sorted(community_sizes.keys()):
        print(f"  Community {cid}: {community_sizes[cid]} members")

    return partition


# ─────────────────────────────────────────────────────────────
# STEP 3a: Save communities back to Neo4j
# ─────────────────────────────────────────────────────────────
def save_communities_to_neo4j(partition: dict):
    """
    Delete old Community nodes, create new ones, set community_id on authors,
    and create (Author)-[:BELONGS_TO]->(Community) relationships.
    """
    if not partition:
        print("[Community] Empty partition — nothing to save to Neo4j.")
        return

    driver = _get_driver()
    unique_communities = sorted(set(partition.values()))

    with driver.session() as session:
        # Clear old Community nodes
        session.run("MATCH (c:Community) DETACH DELETE c")
        print("[Community] Cleared existing Community nodes.")

        # Create Community nodes
        for cid in unique_communities:
            session.run(
                "MERGE (c:Community {community_id: $cid}) SET c.name = $name",
                cid=cid, name=f"Community {cid}"
            )

        # Assign community_id to each Author and link to Community node
        for author, cid in partition.items():
            session.run("""
                MATCH (a:Author {name: $name})
                SET a.community_id = $cid
                WITH a
                MATCH (c:Community {community_id: $cid})
                MERGE (a)-[:BELONGS_TO]->(c)
            """, name=author, cid=cid)

    driver.close()
    print(f"[Community] Saved {len(unique_communities)} communities to Neo4j.")


# ─────────────────────────────────────────────────────────────
# STEP 3b: Save communities to JSON
# ─────────────────────────────────────────────────────────────
def save_communities_to_json(partition: dict):
    """
    Group authors by community_id and save to output/communities.json.
    """
    if not partition:
        print("[Community] Empty partition — nothing to save.")
        return

    groups: dict = {}
    for author, cid in partition.items():
        groups.setdefault(cid, []).append(author)

    output = [
        {
            "community_id": cid,
            "size":         len(members),
            "members":      sorted(members),
        }
        for cid, members in sorted(groups.items())
    ]

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"[Community] Saved {len(output)} communities to {OUTPUT_PATH}")


# ─────────────────────────────────────────────────────────────
# STEP 4: Print community statistics
# ─────────────────────────────────────────────────────────────
def get_community_stats(partition: dict):
    """Print summary statistics about the detected communities."""
    if not partition:
        print("[Community] No partition data.")
        return

    groups: dict = {}
    for author, cid in partition.items():
        groups.setdefault(cid, []).append(author)

    sizes = [len(m) for m in groups.values()]
    total_authors      = sum(sizes)
    total_communities  = len(sizes)
    largest_community  = max(sizes)
    smallest_community = min(sizes)
    avg_size           = total_authors / total_communities if total_communities else 0

    print(f"\n{'='*60}")
    print("  COMMUNITY DETECTION STATISTICS")
    print(f"{'='*60}")
    print(f"  Total authors:      {total_authors}")
    print(f"  Total communities:  {total_communities}")
    print(f"  Largest community:  {largest_community} members")
    print(f"  Smallest community: {smallest_community} members")
    print(f"  Average size:       {avg_size:.1f} members")

    print("\n  Top 5 largest communities:")
    top5 = sorted(groups.items(), key=lambda x: len(x[1]), reverse=True)[:5]
    for cid, members in top5:
        preview = ", ".join(members[:3])
        print(f"    Community {cid}: {len(members)} members  [{preview}{'...' if len(members)>3 else ''}]")
    print(f"{'='*60}\n")


# ─────────────────────────────────────────────────────────────
# STANDALONE TEST
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    G         = build_coauthor_graph()
    partition = detect_communities(G)
    save_communities_to_neo4j(partition)
    save_communities_to_json(partition)
    get_community_stats(partition)
