# Changelog

All notable changes to this project are documented in this file.

The format follows Keep a Changelog, and this project adheres to
Semantic Versioning.

## [1.0.0] - 2026-12-09

### Added

- Multi-platform post queue with draft/scheduled/published statuses,
  create/read/update/delete operations and time-ordered listing.
- Scheduling conflict detection with a configurable minimum interval
  per platform, including same-moment collisions.
- Built-in best-posting-time rules table for X, Instagram, TikTok,
  LinkedIn and YouTube, with per-day, per-week and next-slot queries.
- Per-platform post variants: character-limit truncation, hashtag
  capping, link handling (including X's flat 23-character link cost and
  "link in bio" calls to action) and rule validation.
- Publishing calendar export to CSV and Markdown weekly views.
- Engagement aggregation by platform, time slot and hour, plus a
  review report naming the best platform, best slot and next actions.
- Unit test suite including fixed-seed randomised oracle tests that
  compare the optimised implementations against brute-force references.
- Runnable demo in `examples/demo.py`.
