"""
Phase 7 — Spark Batch Processor
Reads clean_papers.json into a Spark DataFrame, applies cleaning transformations,
and loads results into Neo4j. Replaces manual run_pipeline for large-scale processing.
"""

import os, sys, json
# Fix for Java 18+ Security Manager crash in Hadoop
os.environ["JAVA_TOOL_OPTIONS"] = "-Djava.security.manager=allow"

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
load_dotenv()

DATA_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "output", "clean_papers.json")
)


def run_batch():
    """
    Read all clean papers, apply Spark transformations, load into Neo4j.
    """
    print("[Spark Batch] Starting batch processing...")

    spark = SparkSession.builder \
        .appName("BigData-PapersBatch") \
        .master("local[*]") \
        .getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")

    # Read JSON
    df = spark.read.option("multiline", "true").json(DATA_PATH)
    print(f"[Spark Batch] Loaded {df.count()} papers from {DATA_PATH}")

    # Transformations
    # 1. Filter out rows where authors array is empty or null
    df = df.filter(F.col("authors").isNotNull() & (F.size("authors") > 0))

    # 2. Drop duplicate titles (keep first occurrence)
    df = df.dropDuplicates(["title"])

    # 3. Fill null citation_count with 0
    df = df.withColumn(
        "citation_count",
        F.when(F.col("citation_count").isNull(), 0).otherwise(F.col("citation_count"))
    )

    total = df.count()
    print(f"[Spark Batch] After cleaning: {total} papers remain.")

    # Collect and load into Neo4j using existing loader
    from load.neo4j_loader import load_data
    from neo4j import GraphDatabase

    URI      = os.getenv("NEO4J_URI")
    USER     = os.getenv("NEO4J_USER")
    PASSWORD = os.getenv("NEO4J_PASSWORD")
    driver   = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

    papers_list = [row.asDict() for row in df.collect()]
    for i, paper in enumerate(papers_list):
        # Convert Spark Row arrays to plain Python lists
        paper["authors"]    = list(paper.get("authors") or [])
        paper["categories"] = list(paper.get("categories") or [])
        paper["references"] = list(paper.get("references") or [])
        paper["citations"]  = list(paper.get("citations") or [])
        paper["citation_count"] = int(paper.get("citation_count") or 0)

        with driver.session() as session:
            session.execute_write(load_data, paper)

        if (i + 1) % 10 == 0:
            print(f"[Spark Batch] Loaded {i+1}/{total} papers...")

    driver.close()
    spark.stop()
    print(f"[Spark Batch] Done! {total} papers processed and loaded into Neo4j.")


if __name__ == "__main__":
    run_batch()
