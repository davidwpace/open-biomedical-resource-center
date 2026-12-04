# Daily Discovery Stories — Automation and Editorial Controls

**Implemented:** November 7, 2026

## Two complementary automated processes

**1. Daily candidate research:** A recurring ChatGPT task named Discovery Story Research researches one historical or timely scientific discovery, compares original papers and trusted institutional sources, avoids duplicate topics, and prepares a clearly marked editorial draft. When connector access permits, it may create a GitHub Issue with public sources. It must not merge or publish unreviewed research.

**2. Daily published spotlight:** The existing validated GitHub Pages workflow now has a daily 8:17 AM America/Chicago schedule (plus existing push/PR/manual triggers). It renders a date-stamped [Today’s Discovery](https://davidwpace.github.io/open-biomedical-resource-center/today.html) page and machine-readable metadata from already published, source-linked stories. The generator has no model access, no API key, and no user data.

**Critical distinction:** Daily featured does NOT mean a breakthrough occurred that day, or that a NEW article will necessarily be published every morning. Initially, it rotates the two existing long-form landmark stories. The BRAF lab remains available in the library.

## Scientific approval gate

- New story candidates begin as clearly labeled drafts, preferably in GitHub Issues, not directly on public site pages.
- Verify original discoveries, dates, study designs, numerical claims, source accessibility, limitations and alternatives.
- Choose a public resource from the real catalog and provide one simple checkable task explaining why that tool fits.
- To publish: create a short story HTML page; include at least two official/original source URLs; add a matching entry in data/stories.json with editorial_status set to approved, reviewed_on, published_on, original_year, and the required chapter/tool fields.
- Do not add future stories to the static archive until their public pages are eligible; the release package intentionally excludes draft and future-dated story assets.
- A human owner/editor should review the research and merge through a tested GitHub pull request. A string reading approved in JSON cannot independently prove scientific credibility.
- Avoid private case data and PHI in GitHub or public stories.

## Automated release safety

- The daily GitHub Actions job executes catalog checks, source/story consistency checks, Python story tests and a strict allowlisted static-artifact build.
- The date-based feature rotates predictably among eligible stories and includes historical discovery and editorial-review dates.
- New entries with missing approval status fail; drafts and future-dated entries are excluded.
- The deployed website updates only after all required checks pass; a post-deploy HTTPS test checks published files.
- The manual GitHub Actions workflow_dispatch option remains available if a scheduled run is delayed.
- GitHub schedules are best-effort, can be delayed or occasionally dropped, and public-repository schedules can be disabled after 60 days of inactivity. See https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule.

## What is still needed for a genuinely new story EVERY day?

A **pre-reviewed publishing queue** containing enough stories for upcoming dates. The daily research task can help build that backlog; editors must validate sources before publication. Future work can render approved articles and their archive automatically from structured metadata and release them by scheduled date. Until then, the pipeline reliably provides a daily FEATURE from the existing library, not a guaranteed new independent breakthrough every day.

Other future enhancements: Atom/RSS feed, novice testing, source link monitoring, subject filters, and an explicit expert-review process. Evidence quality takes precedence over the publishing calendar.


## Scientific Review Panel (public pilot, November 7, 2026)

Newly approved articles must pass `scripts/review_gate.py`: record a named public human editor, an evidence-linked review Issue/PR, a review date, AI-use and conflicts declarations, and one source-located claim check per chapter. Clinical interpretation requires an additional independent expert-review record. Structural validation does **not** establish review authenticity, credentials, claim truth or external peer-review status. The open [review page](https://davidwpace.github.io/open-biomedical-resource-center/review.html) invites documented challenges and volunteer reviewers; see `docs/SCIENTIFIC_REVIEW_PANEL.md`. The AI review roles are currently templates, not operating independent model agents.


## November 7 — Interactive Discovery-to-Lesson Engine

Approved public story metadata now generates complete static, mobile-friendly interactive investigations (browse at [learn.html](https://davidwpace.github.io/open-biomedical-resource-center/learn.html)). Visitors follow original questions, select interpretations, see source-backed feedback, use a modern public research tool and save a local evidence-trail text file. Two preexisting historical articles and the previously published BRAF lab supply the first three examples. Optional source-checked scenario questions live in `data/lesson_activities.json`; newly approved stories without handcrafted activities still generate a basic reveal-evidence experience. No external AI calls, private-case information, or claim that a visitor has recreated a historical experiment.


## November 7 — Accessible dark mode and bring-your-own-AI guidance

Visitors can switch between dark and light display schemes (with automatic system preference on first visit), read larger supporting text and open interactive lessons directly from clickable headlines. Each generated lesson includes a prefilled, source-linked AI tutor prompt copied locally; the public [AI learning guide](https://davidwpace.github.io/open-biomedical-resource-center/ai-learning.html) supports tool selection, primary-evidence checks, sequential instruction and a public-data reproducibility workflow. An [AI workflow JSON](https://davidwpace.github.io/open-biomedical-resource-center/data/ai_research_workflows.json) provides read-only agent guidance. This does not connect AI model accounts, perform automated experiments, or imply a scientific publication was independently verified.


## November 7 — Ready for a pre-reviewed daily article queue

`scripts/generate_articles.py` now makes new approved source-backed articles, archive cards and sitemap URLs directly from the same `data/stories.json` record used by the interactive Discovery-to-Lesson Engine. Its publishing date gate excludes drafts and not-yet-due pages, while the GitHub Actions workflow runs `scripts/review_gate.py`, then builds the allowlisted artifact. A newly due article receives priority as that day's feature. The original two authored legacy historical pages are preserved.

**Required editorial input:** For a future story, add complete source-checked metadata and an `editorial_status: "approved"` record with documented claim-level evidence, public human editorial approval, AI/conflict disclosures and, for clinical interpretations, separate expert review; use an appropriate future `published_on` date. The approved article and interactive lesson will be generated on or after its publishing date without hand-authoring HTML. Keep drafts in public Issue review or unapproved records; source files in this public repository, including future-dated records, are *visible to anyone*, even if pages are not yet deployed. GitHub's scheduler is best-effort, not a hard publishing-time guarantee.

**Still missing for genuinely new daily lessons:** An advance supply of verified and human-approved scientific stories. Do not invent citations or automatically approve AI drafts.


## December 4 — Autonomous public-review publication and receipts

The existing GitHub Pages workflow is extended to react to owner-authored EDITORIAL DRAFT issue creation, reopening and owner edits, with the existing daily schedule retained as a fallback. Other users' issues do not enter the publication job. The validated build captures the exact SHA-256 fingerprints of every generated public review page and its structured source record. After deployment, a separate least-privilege job verifies each public page byte-for-byte, including the unapproved notice and source-backed annotation link, before adding an idempotent reading link and published-for-open-review title to matching open owner issues. Changed source records, closed issues or mismatched snapshots are held and reported; failures are retried by the existing schedule. A successful deployment alone is not a publication receipt. No human review or scientific truth is inferred from CI success. No automatic approval or changes to the approved collection or approved-story RSS are authorized. External newsletter/social assets remain draft-only. No new API subscriptions, keys, paid runners or external services are introduced. The research session still needs to submit a valid issue; the pipeline does not generate scientific research or independently adjudicate reader comments. A persistent seven-story research reserve and model cross-checks require an existing authorized no-additional-cost execution capability; no paid API is enabled.
