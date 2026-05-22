"""
Phase 7 — Kafka Consumer
Reads from "arxiv-papers" and "user-events" topics.
Routes paper messages to Neo4j, user events to MongoDB.
"""

import json, os, sys, threading
from kafka import KafkaConsumer
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
load_dotenv()

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")


def consume_papers():
    """
    Subscribe to 'arxiv-papers' topic, clean and load each paper into Neo4j.
    Runs in an infinite loop.
    """
    from transform.cleaner import clean_papers as _clean_fn
    from neo4j import GraphDatabase
    from load.neo4j_loader import load_data

    URI      = os.getenv("NEO4J_URI")
    USER     = os.getenv("NEO4J_USER")
    PASSWORD = os.getenv("NEO4J_PASSWORD")
    driver   = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

    consumer = KafkaConsumer(
        "arxiv-papers",
        bootstrap_servers=KAFKA_BROKER,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
        group_id="papers-consumer-group",
    )

    print("[Kafka Consumer] Listening on 'arxiv-papers'...")
    for message in consumer:
        paper = message.value
        print(f"[Kafka Consumer] Received paper: {paper.get('arxiv_id', '?')} | {paper.get('title','?')[:50]}")

        # Apply minimal cleaning inline
        if not paper.get("authors"):
            print("[Kafka Consumer] Skipping — no authors.")
            continue
        paper.setdefault("citation_count", 0)
        paper.setdefault("citations", [])
        paper.setdefault("references", [])

        try:
            with driver.session() as session:
                session.execute_write(load_data, paper)
            print(f"[Kafka Consumer] Loaded paper into Neo4j: {paper.get('arxiv_id')}")
        except Exception as e:
            print(f"[Kafka Consumer] Error loading paper: {e}")


def consume_user_events():
    """
    Subscribe to 'user-events' topic, route actions to MongoDB and invalidate Redis.
    Runs in an infinite loop.
    """
    from database.mongo_client import (
        record_view, rate_paper, bookmark_paper, record_search
    )
    from database.redis_client import invalidate_user_cache

    consumer = KafkaConsumer(
        "user-events",
        bootstrap_servers=KAFKA_BROKER,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
        group_id="events-consumer-group",
    )

    print("[Kafka Consumer] Listening on 'user-events'...")
    for message in consumer:
        event = message.value
        user_id  = event.get("user_id")
        action   = event.get("action")
        arxiv_id = event.get("arxiv_id", "")

        print(f"[Kafka Consumer] Event: user={user_id} action={action} paper={arxiv_id}")

        try:
            if action == "view":
                record_view(user_id, arxiv_id)
            elif action == "rate":
                score = event.get("score", 3)
                rate_paper(user_id, arxiv_id, score)
            elif action == "bookmark":
                bookmark_paper(user_id, arxiv_id)
            elif action == "search":
                record_search(user_id, arxiv_id)  # arxiv_id field holds search query
            else:
                print(f"[Kafka Consumer] Unknown action: {action}")
                continue

            invalidate_user_cache(user_id)
        except Exception as e:
            print(f"[Kafka Consumer] Error processing event: {e}")


if __name__ == "__main__":
    # Run both consumers in parallel threads
    t1 = threading.Thread(target=consume_papers,      daemon=True)
    t2 = threading.Thread(target=consume_user_events, daemon=True)
    t1.start()
    t2.start()
    print("[Kafka Consumer] Both consumers started. Press Ctrl+C to stop.")
    t1.join()
    t2.join()
