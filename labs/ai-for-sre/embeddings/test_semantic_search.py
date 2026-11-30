"""Unit tests for cosine similarity and document ranking."""

from __future__ import annotations

import unittest

from semantic_search import Runbook, cosine_similarity, rank_documents


class CosineSimilarityTests(unittest.TestCase):
    def test_identical_direction_is_one(self) -> None:
        self.assertAlmostEqual(cosine_similarity([1, 0], [2, 0]), 1.0)

    def test_orthogonal_vectors_are_zero(self) -> None:
        self.assertAlmostEqual(cosine_similarity([1, 0], [0, 1]), 0.0)

    def test_opposite_direction_is_negative_one(self) -> None:
        self.assertAlmostEqual(cosine_similarity([1, 0], [-1, 0]), -1.0)

    def test_different_dimensions_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            cosine_similarity([1, 2], [1])

    def test_zero_vector_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            cosine_similarity([0, 0], [1, 0])

    def test_empty_vector_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            cosine_similarity([], [])

    def test_rank_documents_orders_by_similarity(self) -> None:
        docs = [
            Runbook("A", "Along x", "synthetic"),
            Runbook("B", "Along y", "synthetic"),
            Runbook("C", "Opposite x", "synthetic"),
        ]
        vectors = [[1, 0], [0, 1], [-1, 0]]

        ranked = rank_documents([1, 0], vectors, docs, top_k=2)

        self.assertEqual([item[0].runbook_id for item in ranked], ["A", "B"])
        self.assertAlmostEqual(ranked[0][1], 1.0)
        self.assertAlmostEqual(ranked[1][1], 0.0)

    def test_rank_rejects_mismatched_document_count(self) -> None:
        docs = [Runbook("A", "Only one", "synthetic")]
        with self.assertRaises(ValueError):
            rank_documents([1, 0], [[1, 0], [0, 1]], docs)

    def test_rank_rejects_invalid_top_k(self) -> None:
        docs = [Runbook("A", "Only one", "synthetic")]
        with self.assertRaises(ValueError):
            rank_documents([1, 0], [[1, 0]], docs, top_k=0)


if __name__ == "__main__":
    unittest.main()
