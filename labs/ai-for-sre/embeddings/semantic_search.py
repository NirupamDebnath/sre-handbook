"""Semantic search over synthetic SRE runbooks using Sentence Transformers."""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Sequence


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass(frozen=True)
class Runbook:
    """One synthetic runbook document."""

    runbook_id: str
    title: str
    text: str


RUNBOOKS = [
    Runbook(
        "RB-DB-001",
        "Database connection pool exhaustion",
        (
            "When the database connection pool is exhausted, application workers "
            "wait for a free connection and requests may time out. Check active "
            "connections, configured pool maximum, connection acquisition latency, "
            "database saturation, and whether connections are being returned."
        ),
    ),
    Runbook(
        "RB-MEM-002",
        "Container OOMKilled troubleshooting",
        (
            "A container may be terminated with OOMKilled when its memory use "
            "exceeds the configured container memory limit. Inspect memory working "
            "set, container limits, recent traffic changes, memory leaks, and restart "
            "events before changing resource requests or limits."
        ),
    ),
    Runbook(
        "RB-HPA-003",
        "Horizontal Pod Autoscaler not scaling",
        (
            "When a Kubernetes workload does not scale out, inspect HPA conditions, "
            "metrics availability, target utilization, resource requests, deployment "
            "replica limits, and pending pod scheduling events."
        ),
    ),
    Runbook(
        "RB-TLS-004",
        "Ingress TLS certificate expiration",
        (
            "If clients receive certificate validity or TLS handshake errors, inspect "
            "the certificate expiration date, certificate chain, ingress secret "
            "reference, certificate automation status, and host name coverage."
        ),
    ),
    Runbook(
        "RB-KAFKA-005",
        "Kafka consumer lag",
        (
            "High Kafka consumer lag means consumers are not keeping up with incoming "
            "messages. Check partition assignment, consumer throughput, processing "
            "latency, broker health, rebalances, and downstream dependencies."
        ),
    ),
]


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    """Return cosine similarity for two non-empty, non-zero vectors."""
    if len(left) != len(right):
        raise ValueError("vectors must have the same dimensions")
    if not left:
        raise ValueError("vectors must not be empty")

    dot_product = sum(float(a) * float(b) for a, b in zip(left, right))
    left_norm = math.sqrt(sum(float(value) ** 2 for value in left))
    right_norm = math.sqrt(sum(float(value) ** 2 for value in right))

    if left_norm == 0.0 or right_norm == 0.0:
        raise ValueError("cosine similarity is undefined for a zero vector")

    return dot_product / (left_norm * right_norm)


def rank_documents(
    query_vector: Sequence[float],
    document_vectors: Sequence[Sequence[float]],
    documents: Sequence[Runbook],
    top_k: int = 3,
) -> list[tuple[Runbook, float]]:
    """Rank runbooks by cosine similarity to a query embedding."""
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    if len(document_vectors) != len(documents):
        raise ValueError("each document must have exactly one embedding")

    scored = [
        (document, cosine_similarity(query_vector, vector))
        for document, vector in zip(documents, document_vectors)
    ]
    return sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]


def run_search(query: str, top_k: int, model_name: str = MODEL_NAME) -> None:
    """Generate embeddings locally and print the most similar runbooks."""
    if not query.strip():
        raise ValueError("query must not be blank")

    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise SystemExit(
            "sentence-transformers is not installed. Run: "
            "python -m pip install -r "
            "labs/ai-for-sre/embeddings/requirements.txt"
        ) from exc

    print(f"Loading embedding model on CPU: {model_name}")
    print("The first run may download model files from Hugging Face.")
    model = SentenceTransformer(model_name, device="cpu")

    document_texts = [f"{doc.title}. {doc.text}" for doc in RUNBOOKS]
    document_vectors_raw = model.encode(
        document_texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    query_vector_raw = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0]

    document_vectors = document_vectors_raw.tolist()
    query_vector = query_vector_raw.tolist()
    embedding_dimension = len(query_vector)

    results = rank_documents(query_vector, document_vectors, RUNBOOKS, top_k)

    print()
    print(f"Query: {query}")
    print(f"Model: {model_name}")
    print(f"Embedding dimension: {embedding_dimension}")
    print(f"Runbooks indexed: {len(RUNBOOKS)}")
    print()
    print(f"Top {len(results)} results:")

    for rank, (document, score) in enumerate(results, start=1):
        print(f"{rank}. [{document.runbook_id}] {document.title}")
        print(f"   Cosine similarity: {score:.4f}")

    print()
    print("Similarity scores are ranking signals, not confidence probabilities.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Semantic search over a small synthetic SRE runbook collection."
    )
    parser.add_argument(
        "--query",
        default=(
            "Payment requests are waiting and timing out while opening "
            "database connections"
        ),
        help="Natural-language incident or troubleshooting question.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
        help="Number of highest-scoring runbooks to display (default: 3).",
    )
    parser.add_argument(
        "--model",
        default=MODEL_NAME,
        help="Sentence Transformers model ID.",
    )
    args = parser.parse_args()

    try:
        run_search(args.query, args.top_k, args.model)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
