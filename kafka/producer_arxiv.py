"""
Phase 7 — Kafka Producer: arXiv Papers
Fetches papers from arXiv and sends each one as a JSON message to Kafka topic "arxiv-papers".
Designed to run on a schedule (cron / APScheduler).
"""

import json, os, sys
from datetime import datetime
from kafka import KafkaProducer
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
load_dotenv()

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
TOPIC        = "arxiv-papers"


def send_papers_to_kafka(query: str, max_results: int = 10):
    """
    Fetch papers from arXiv and send each one to the Kafka topic "arxiv-papers".
    """
    from extract.arxiv_extractor import fetch_arxiv_papers

    papers = fetch_arxiv_papers(query, max_results=max_results)

    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    sent = 0
    for paper in papers:
        paper["_kafka_timestamp"] = datetime.utcnow().isoformat()
        producer.send(TOPIC, value=paper)
        print(f"[Kafka Producer] Sent → {TOPIC}: {paper['arxiv_id']} | {paper['title'][:50]}")
        sent += 1

    producer.flush()
    producer.close()
    print(f"[Kafka Producer] Done. {sent} papers sent to topic '{TOPIC}'.")
    return sent


if __name__ == "__main__":
    send_papers_to_kafka("graph neural networks", max_results=10)
