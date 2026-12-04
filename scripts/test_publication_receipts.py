import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from publication_receipts import (BASE, RECEIPT_PREFIX, TITLE_PREFIX,
    build_manifest, check_page, receipt_patch, verify_all, story_digest, digest)
from sync_prepared_articles import OWNER, REPOSITORY

STORY = {"slug": "example-draft", "title": "Example", "hook": "Hook",
         "intro": "Intro", "topic": "Example", "original_year": 1900,
         "editorial_status": "draft",
         "sources": [{"id": "original", "url": "https://example.org"}],
         "chapters": [{"title": "Chapter", "body": "Evidence",
                       "takeaway": "Limits", "source": "original"}]}
ISSUE_URL = f"https://github.com/{REPOSITORY}/issues/1"
PAGE = ("PUBLIC REVIEW DRAFT UNAPPROVED add a source-backed annotation "
        + ISSUE_URL).encode()
RECORD = {"number": 1, "slug": STORY["slug"], "issue_url": ISSUE_URL,
          "url": BASE + "review-drafts/example-draft.html",
          "page_sha256": digest(PAGE), "story_sha256": story_digest(STORY)}


def issue(story=STORY):
    return {"number": 1, "state": "open", "user": {"login": OWNER},
            "html_url": ISSUE_URL, "title": "EDITORIAL DRAFT — Example",
            "body": "Research draft\n\n" + chr(96)*3 + "json\n"
            + json.dumps(story) + "\n" + chr(96)*3}


class ReceiptTests(unittest.TestCase):
    def test_manifest_fingerprints_exact_built_page(self):
        with tempfile.TemporaryDirectory() as root:
            dist = Path(root)
            (dist / "review-drafts").mkdir()
            (dist / "review-drafts/example-draft.html").write_bytes(PAGE)
            registry = {"publication_class": "public_review_draft",
                        "records": [{"issue_number": 1, "issue_url": ISSUE_URL,
                                     "story": STORY}]}
            self.assertEqual(build_manifest(registry, dist), [RECORD])

    def test_receipt_preserves_draft_and_is_idempotent(self):
        original = issue()
        patch, _ = receipt_patch(original, RECORD)
        self.assertEqual(patch["title"], TITLE_PREFIX + STORY["title"])
        self.assertEqual(patch["body"], RECEIPT_PREFIX + RECORD["url"]
                         + "\n\n" + original["body"])
        self.assertEqual(receipt_patch(dict(original, **patch), RECORD),
                         (None, "already acknowledged"))

    def test_changed_or_nonowner_source_not_acknowledged(self):
        for invalid in (issue(dict(STORY, intro="Changed")),
                        dict(issue(), user={"login": "another-user"}),
                        dict(issue(), state="closed"),
                        dict(issue(), pull_request={"url": "example"})):
            self.assertIsNone(receipt_patch(invalid, RECORD)[0])

    def test_stale_page_and_missing_disclaimer_fail(self):
        with self.assertRaises(ValueError):
            check_page(PAGE + b"changed", RECORD)
        bad = b"Missing draft disclaimer"
        with self.assertRaises(ValueError):
            check_page(bad, dict(RECORD, page_sha256=digest(bad)))

    def test_verification_retries_and_fails_closed(self):
        getter = Mock(side_effect=[b"stale", PAGE])
        verify_all([RECORD], getter, attempts=2, delay=0)
        self.assertEqual(getter.call_count, 2)
        with self.assertRaises(RuntimeError):
            verify_all([RECORD], lambda url: b"stale", attempts=1, delay=0)

    def test_reject_unexpected_url(self):
        getter = Mock(return_value=PAGE)
        with self.assertRaises(RuntimeError):
            verify_all([dict(RECORD, url="https://example.com")],
                       getter, attempts=1, delay=0)
        getter.assert_not_called()


if __name__ == "__main__":
    unittest.main()
