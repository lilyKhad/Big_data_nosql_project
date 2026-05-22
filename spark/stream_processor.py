"""
Phase 7 — Spark Structured Streaming Processor
Reads user-events from Kafka in real-time, processes micro-batches,
updates MongoDB and invalidates Redis per affected user.

FIX: Uses local JARs instead of spark.jars.packages to avoid Maven
     download failures (slf4j-api not found in local-m2-cache).
"""

import os, sys, json, glob

# Fix for Java 18+ Security Manager crash in Hadoop
os.environ["JAVA_TOOL_OPTIONS"] = "-Djava.security.manager=allow"

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StructField, StringType
from dotenv import load_dotenv

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
load_dotenv()

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
JARS_DIR     = os.path.join(PROJECT_ROOT, "jars")

def _get_local_jars() -> str:
    """Return comma-separated absolute paths of all JARs in the jars/ directory."""
    jars = glob.glob(os.path.join(JARS_DIR, "*.jar"))
    if not jars:
        raise FileNotFoundError(
            f"No JARs found in '{JARS_DIR}'.\n"
            "Please download the required JARs — see the README or the comments above."
        )
    jar_paths = ",".join(jars)
    print(f"[Spark Stream] Using local JARs:\n  " + "\n  ".join(jars))
    return jar_paths

# ─── Event Schema ─────────────────────────────────────────────────────────────

EVENT_SCHEMA = StructType([
    StructField("user_id",   StringType(), True),
    StructField("action",    StringType(), True),
    StructField("arxiv_id",  StringType(), True),
    StructField("timestamp", StringType(), True),
])


# ─── Batch Processor ──────────────────────────────────────────────────────────

def _process_batch(batch_df, batch_id):
    """
    Called for each micro-batch of streaming events.
    Routes to MongoDB and invalidates Redis cache.
    """
    from database.mongo_client import (
        record_view, rate_paper, bookmark_paper, record_search
    )
    from database.redis_client import invalidate_user_cache

    rows = batch_df.collect()
    print(f"[Spark Stream] Batch {batch_id}: {len(rows)} events")

    for row in rows:
        user_id  = row["user_id"]
        action   = row["action"]
        arxiv_id = row["arxiv_id"]

        try:
            if action == "view":
                record_view(user_id, arxiv_id)
            elif action == "rate":
                rate_paper(user_id, arxiv_id, 3)   # default score from stream
            elif action == "bookmark":
                bookmark_paper(user_id, arxiv_id)
            elif action == "search":
                record_search(user_id, arxiv_id)

            invalidate_user_cache(user_id)
            print(f"[Spark Stream] Processed: user={user_id} action={action}")

        except Exception as e:
            print(f"[Spark Stream] Error processing row (user={user_id}, action={action}): {e}")


# ─── Main Stream Entry Point ──────────────────────────────────────────────────

def run_stream():
    """
    Start Spark Structured Streaming job reading from Kafka topic 'user-events'.
    Uses locally pre-downloaded JARs — no Maven/internet access required at runtime.
    """
    local_jars = _get_local_jars()

    spark = (
        SparkSession.builder
        .appName("BigData-UserEventsStream")
        .master("local[2]")
        # Use pre-downloaded local JARs — avoids Maven Central download failures
        .config("spark.jars", local_jars)
        # Tell Ivy NOT to try resolving anything online
        .config("spark.jars.packages", "")
        .config("spark.jars.repositories", "")
        # Prevent Ivy from hitting Maven at all
        .config("spark.driver.extraJavaOptions",
                "-Divy.home=/tmp/.ivy2 -Divy.cache.dir=/tmp/.ivy2/cache")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    print(f"[Spark Stream] Connecting to Kafka broker: {KAFKA_BROKER}")

    raw_stream = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BROKER)
        .option("subscribe", "user-events")
        .option("startingOffsets", "latest")
        # Prevent stream from failing if Kafka is temporarily unavailable
        .option("failOnDataLoss", "false")
        .load()
    )

    # Parse JSON payload from Kafka message value
    events_df = raw_stream.select(
        F.from_json(
            F.col("value").cast("string"),
            EVENT_SCHEMA
        ).alias("data")
    ).select("data.*")

    # Filter out malformed rows (null user_id means JSON parse failed)
    events_df = events_df.filter(F.col("user_id").isNotNull())

    query = (
        events_df.writeStream
        .foreachBatch(_process_batch)
        .trigger(processingTime="10 seconds")
        .option("checkpointLocation", "/tmp/spark_checkpoint_user_events")
        .start()
    )

    print("[Spark Stream] Streaming started. Listening on topic 'user-events'...")
    query.awaitTermination()


if __name__ == "__main__":
    run_stream()