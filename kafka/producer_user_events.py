"""
Phase 7 — Kafka Producer: User Events
Sends user interaction events to Kafka topic "user-events".
Called by the FastAPI layer (Phase 6) whenever a user views/rates/bookmarks.
"""

import json, os, sys
from datetime import datetime
from kafka import KafkaProducer
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
load_dotenv()

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
TOPIC        = "user-events"

_producer = None


def _get_producer() -> KafkaProducer:
    global _producer
    if _producer is None:
        _producer = KafkaProducer(
            bootstrap_servers=KAFKA_BROKER,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
    return _producer


def send_user_event(user_id: str, action: str, arxiv_id: str):
    """
    Send a user interaction event to Kafka topic "user-events".
    action must be one of: view, rate, bookmark, search
    """
    valid_actions = {"view", "rate", "bookmark", "search"}
    if action not in valid_actions:
        print(f"[Kafka UserEvents] Invalid action '{action}'. Must be one of {valid_actions}.")
        return

    event = {
        "user_id":   user_id,
        "action":    action,
        "arxiv_id":  arxiv_id,
        "timestamp": datetime.utcnow().isoformat(),
    }

    producer = _get_producer()
    producer.send(TOPIC, value=event)
    producer.flush()
    print(f"[Kafka UserEvents] Sent → {TOPIC}: {event}")


if __name__ == "__main__":
    # Standalone test — send a few sample events
    send_user_event("user_001", "view",     "2301.00123")
    send_user_event("user_001", "rate",     "2301.00123")
    send_user_event("user_001", "bookmark", "2301.00456")
    send_user_event("user_002", "search",   "graph attention")
    print("Test events sent.")
