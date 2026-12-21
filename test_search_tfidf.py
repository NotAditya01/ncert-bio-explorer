from pathlib import Path
import unittest

from search_tfidf import build_index, search_question


class SearchTfidfTests(unittest.TestCase):
    def setUp(self) -> None:
        self.passages = [
            {
                "passage_id": "p-001",
                "document_id": "kebo101",
                "text": "Leaf cells contain chloroplasts for photosynthesis.",
                "source_page_ids": ["page-1"],
            },
            {
                "passage_id": "p-002",
                "document_id": "kebo101",
                "text": "Mitochondria make ATP during aerobic respiration.",
                "source_page_ids": ["page-2"],
            },
            {
                "passage_id": "p-003",
                "document_id": "kebo101",
                "text": "Leaf cells also use mitochondria for respiration.",
                "source_page_ids": ["page-2", "page-3"],
            },
        ]
        self.index = build_index(self.passages)

    def test_ranks_best_keyword_match_first(self) -> None:
        hits = search_question(self.index, "chloroplasts in leaf cells", k=2)
        self.assertEqual(hits[0][1]["passage_id"], "p-001")
        self.assertGreater(hits[0][0], hits[1][0])

    def test_unfamiliar_word_returns_empty(self) -> None:
        hits = search_question(self.index, "xylophoniquartz", k=3)
        self.assertEqual(hits, [])

    def test_tie_breaks_by_passage_id(self) -> None:
        tied = [
            {"passage_id": "b", "document_id": "d", "text": "alpha beta", "source_page_ids": ["p1"]},
            {"passage_id": "a", "document_id": "d", "text": "alpha beta", "source_page_ids": ["p1"]},
        ]
        idx = build_index(tied)
        hits = search_question(idx, "alpha", k=2)
        self.assertEqual([h[1]["passage_id"] for h in hits], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
