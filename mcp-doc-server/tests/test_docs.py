import unittest
from unittest.mock import patch

import docs


class SearchDocsTests(unittest.TestCase):
    def test_no_matches_return_a_nonempty_explanation(self):
        with patch.object(docs, "docs", {"https://example.com/guide": "content"}):
            result = docs.search_docs("no-such-topic")

        self.assertEqual(len(result), 1)
        self.assertIn("No documentation pages matched", result[0])

    def test_blank_query_returns_a_nonempty_explanation(self):
        with patch.object(docs, "docs", {"https://example.com/guide": "content"}):
            result = docs.search_docs("   ")

        self.assertEqual(len(result), 1)
        self.assertIn("Enter a keyword", result[0])

    def test_matching_query_returns_urls(self):
        url = "https://example.com/python/langchain/mcp"
        with patch.object(docs, "docs", {url: "content"}):
            result = docs.search_docs("python/langchain/mcp")

        self.assertEqual(result, [url])


if __name__ == "__main__":
    unittest.main()
