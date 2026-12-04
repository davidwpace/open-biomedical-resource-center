#!/usr/bin/env python3
"""Verify exact deployed public review pages and acknowledge their source issues.

No model calls, paid services, or approval changes. Only the repository's
short-lived Actions token may write owner-authored issue receipts.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler

from sync_prepared_articles import OWNER, REPOSITORY, extract_story

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://davidwpace.github.io/open-biomedical-resource-center/"
API = "https://api.github.com/repos/" + REPOSITORY + "/issues/"
TITLE_PREFIX = "Published for open review · EDITORIAL DRAFT — "
RECEIPT_PREFIX = "**Verified reading link (public review draft, not approved):** "


def digest(data):
    return hashlib.sha256(data).hexdigest()


def story_digest(story):
    return digest(json.dumps(story, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")).encode("utf-8"))


def page_url(slug):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("Invalid draft slug")
    return BASE + "review-drafts/" + slug + ".html"


def check_page(body, record):
    if digest(body) != record["page_sha256"]:
        raise ValueError("Live page bytes differ from validated artifact")
    if (b"PUBLIC REVIEW DRAFT" not in body or b"UNAPPROVED" not in body
            or b"add a source-backed annotation" not in body
            or record["issue_url"].encode("utf-8") not in body):
        raise ValueError("Missing draft classification or annotation link")


def build_manifest(registry, dist):
    if registry["publication_class"] != "public_review_draft":
        raise ValueError("Not a public draft registry")
    records = []
    for item in registry["records"]:
        story = item["story"]
        slug = story["slug"]
        url = page_url(slug)
        number = item["issue_number"]
        if type(number) is not int or number <= 0 or story["editorial_status"] != "draft":
            raise ValueError("Invalid issue number or publication class")
        issue_url = f"https://github.com/{REPOSITORY}/issues/{number}"
        if item["issue_url"] != issue_url:
            raise ValueError("Unexpected source issue")
        body = (dist / "review-drafts" / (slug + ".html")).read_bytes()
        record = {"number": number, "slug": slug, "issue_url": issue_url,
                  "url": url, "page_sha256": digest(body),
                  "story_sha256": story_digest(story)}
        check_page(body, record)
        records.append(record)
    if len({x["number"] for x in records}) != len(records):
        raise ValueError("Duplicate source issue")
    return records


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def api_request(number, patch=None):
    if type(number) is not int or number <= 0:
        raise ValueError("Invalid issue number")
    headers = {"Accept": "application/vnd.github+json",
               "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
               "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "OBRC-publication-receipts"}
    data = None
    if patch is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(patch).encode()
    request = Request(API + str(number), data=data, headers=headers,
                      method="PATCH" if patch is not None else "GET")
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        return json.load(response)


def receipt_patch(issue, record):
    if (issue.get("state") != "open" or issue.get("pull_request")
            or issue.get("user", {}).get("login") != OWNER
            or issue.get("html_url") != record["issue_url"]
            or issue.get("number") != record["number"]
            or "EDITORIAL DRAFT" not in issue.get("title", "").upper()):
        return None, "source issue is no longer eligible"
    body = issue.get("body") or ""
    try:
        story = extract_story(body)
    except ValueError:
        return None, "source issue no longer contains one valid draft"
    if story_digest(story) != record["story_sha256"]:
        return None, "source draft differs from deployed snapshot; review required"
    url = page_url(story["slug"])
    if url != record["url"]:
        raise ValueError("Mismatched publication URL")
    title = TITLE_PREFIX + story["title"]
    line = RECEIPT_PREFIX + url
    if len(title) > 256:
        return None, "title exceeds GitHub limit"
    # Replace only our own prior leading receipt, preserving the complete draft.
    if body.startswith(RECEIPT_PREFIX):
        _, _, body = body.partition("\n\n")
    new_body = line + "\n\n" + body
    if len(new_body) > 65536:
        return None, "receipt exceeds GitHub body limit"
    if issue["title"] == title and issue["body"] == new_body:
        return None, "already acknowledged"
    return {"title": title, "body": new_body}, "verified"


def verify_all(records, getter, attempts=5, delay=10):
    pending = list(records)
    for attempt in range(attempts):
        failed = []
        for record in pending:
            try:
                if record["url"] != page_url(record["slug"]):
                    raise ValueError("Unexpected page URL")
                check_page(getter(record["url"]), record)
            except (OSError, ValueError, RuntimeError) as exc:
                print(f"Draft #{record['number']}: {type(exc).__name__}: {exc}")
                failed.append(record)
        if not failed:
            return
        pending = failed
        if attempt + 1 < attempts:
            time.sleep(delay)
    raise RuntimeError("Not all public draft pages match the validated release; no receipts written")


def get_public(url):
    query = urlencode({"obrc_verify": os.environ.get("GITHUB_RUN_ID", "local")})
    request = Request(url + "?" + query,
                      headers={"User-Agent": "OBRC-publication-receipts",
                               "Cache-Control": "no-cache"})
    with build_opener(NoRedirect()).open(request, timeout=12) as response:
        if response.status != 200:
            raise RuntimeError("Unexpected HTTP status")
        return response.read()


def reconcile(records):
    verify_all(records, get_public)
    held, acknowledged, errors = [], [], []
    for record in records:
        number = record["number"]
        try:
            issue = api_request(number)
            patch, reason = receipt_patch(issue, record)
            if patch is None:
                if reason == "already acknowledged":
                    acknowledged.append(number)
                else:
                    held.append({"issue": number, "reason": reason})
                continue
            # Avoid overwriting a concurrently edited source issue.
            latest = api_request(number)
            if any(latest.get(k) != issue.get(k) for k in
                   ("body", "title", "state", "updated_at")):
                held.append({"issue": number, "reason": "source issue changed during reconciliation"})
                continue
            result = api_request(number, patch)
            if result.get("title") != patch["title"] or result.get("body") != patch["body"]:
                raise RuntimeError("GitHub did not confirm the receipt")
            acknowledged.append(number)
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append({"issue": number, "reason": type(exc).__name__})
    summary = {"verified_public_pages": len(records), "acknowledged": acknowledged,
               "held": held, "errors": errors}
    print(json.dumps(summary, ensure_ascii=False))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as stream:
            stream.write("## Public review publication receipts\n\n")
            stream.write(f"Verified exact public pages: {len(records)}; acknowledged: {len(acknowledged)}.\n\n")
            for record in records:
                stream.write(f"- #{record['number']}: {record['url']}\n")
            for item in held + errors:
                stream.write(f"- Issue #{item['issue']}: {item['reason']}\n")
    return 1 if errors else 0


def main():
    if len(sys.argv) != 2:
        return 2
    if sys.argv[1] == "manifest":
        registry = json.loads((ROOT / "data/review_drafts.json").read_text())
        print("receipts=" + json.dumps(build_manifest(registry, ROOT / "dist"),
                                       separators=(",", ":")))
        return 0
    if sys.argv[1] == "reconcile":
        records = json.loads(os.environ["RECEIPTS"])
        return reconcile(records)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
