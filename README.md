# social-post-scheduler

A zero-dependency Python library for planning social-media content at
volume: keep a multi-platform post queue, catch scheduling conflicts
before they ship, pick sensible posting slots, adapt one draft into
platform-ready variants, export a publishing calendar, and review
engagement to decide what to post next.

Supported platforms: X (Twitter), Instagram, TikTok, LinkedIn and
YouTube. Requires Python 3.11 or newer. No third-party dependencies.

## Use cases

- **Creators batching a week of content.** Draft Monday to Sunday in
  one sitting, spread posts across five platforms, and let conflict
  detection stop two posts landing 30 minutes apart on the same feed.
- **Content factories and AI UGC pipelines.** A production line that
  generates many ad or short-form variants needs a scheduling and
  review layer underneath: queue every asset, enforce per-platform
  spacing, adapt copy per platform, then feed engagement back into
  the next production round.
- **Small teams running a shared calendar.** Export the week as CSV
  for a spreadsheet or as Markdown for a wiki, so reviewers see
  exactly what ships and when.
- **Data-driven cadence tuning.** Import likes, comments and shares,
  then read a review report that names the best platform, the best
  time slot and concrete next actions instead of eyeballing charts.

## Installation

From a checkout of this repository:

```bash
pip install .
```

Or run without installing by putting `src` on the path:

```bash
PYTHONPATH=src python3 examples/demo.py
```

## Quickstart

```python
from datetime import date, datetime

from social_post_scheduler import (
    PostQueue, PostStatus, detect_conflicts,
    make_variants, suggest_best_times,
)

queue = PostQueue()
queue.create(
    "x", "Launch day: our new template pack is live.",
    scheduled_at=datetime(2026, 12, 7, 9, 0),
    status=PostStatus.SCHEDULED,
    hashtags=["buildinpublic"],
)

print(detect_conflicts(queue.list_all(), min_interval_minutes=60))
print(suggest_best_times("tiktok", date(2026, 12, 7)))

variants = make_variants(
    "Launch day: our new template pack is live.",
    hashtags=["buildinpublic", "creators"],
    link="https://example.com/pack",
)
print(variants["x"].text)
print(variants["instagram"].text)  # link becomes a "link in bio" CTA
```

## Real example: demo output

`examples/demo.py` runs the full workflow end to end: it builds a
five-post queue across four platforms, detects a spacing conflict,
asks for best posting times, generates platform variants of one long
draft, exports CSV and Markdown calendars, and reviews engagement.
The output below is the verbatim output of
`PYTHONPATH=src python3 examples/demo.py`:

```text
=== Queue (time order) ===
p1 [x] 2026-12-07 09:00 (scheduled)
p2 [x] 2026-12-07 09:30 (scheduled)
p3 [instagram] 2026-12-07 19:00 (scheduled)
p4 [tiktok] 2026-12-08 21:00 (scheduled)
p5 [linkedin] unscheduled (draft)

=== Conflicts (min interval 60 minutes) ===
x: p1 vs p2, gap 30 min (too_close)

=== Best times ===
x on 2026-12-07: 09:00, 12:00, 17:00
tiktok on 2026-12-07: 07:00, 12:00, 19:00, 21:00
linkedin on 2026-12-07: 09:00, 12:00

=== Variants ===
[x] 273 chars, truncated=True, valid=True
We rebuilt our whole content pipeline this week: one brief in, a week of platform-ready posts out, with conflict checks, best-time slots and an engagement review at the end. Here is exactly how the workflow runs… #contentops #creators #buildinpublic https://example.com/pipeline
[instagram] 339 chars, truncated=False, valid=True
We rebuilt our whole content pipeline this week: one brief in, a week of platform-ready posts out, with conflict checks, best-time slots and an engagement review at the end. Here is exactly how the workflow runs, step by step, including the mistakes we made on the first attempt. #contentops #creators #buildinpublic #marketing Link in bio
[linkedin] 356 chars, truncated=False, valid=True
We rebuilt our whole content pipeline this week: one brief in, a week of platform-ready posts out, with conflict checks, best-time slots and an engagement review at the end. Here is exactly how the workflow runs, step by step, including the mistakes we made on the first attempt. #contentops #creators #buildinpublic #marketing https://example.com/pipeline

=== CSV calendar ===
id,platform,scheduled_at,status,content,hashtags,link
p1,x,2026-12-07T09:00:00,scheduled,We shipped a tiny tool that plans a week of posts in minutes.,#buildinpublic #creators,
p2,x,2026-12-07T09:30:00,scheduled,Second post squeezed too close to the first one.,,
p3,instagram,2026-12-07T19:00:00,scheduled,Behind the scenes: our content calendar wall.,#contentcreator #bts,
p4,tiktok,2026-12-08T21:00:00,scheduled,60-second tour of the new studio setup.,#studiotour,
p5,linkedin,,draft,Draft: quarterly lessons from running a content factory.,,

=== Markdown week ===
# Publishing calendar: 2026-12-07 to 2026-12-13

## Monday 2026-12-07

- 09:00 [x] (scheduled) We shipped a tiny tool that plans a wee…
- 09:30 [x] (scheduled) Second post squeezed too close to the f…
- 19:00 [instagram] (scheduled) Behind the scenes: our content calendar…

## Tuesday 2026-12-08

- 21:00 [tiktok] (scheduled) 60-second tour of the new studio setup.

## Wednesday 2026-12-09

- No posts scheduled.

## Thursday 2026-12-10

- No posts scheduled.

## Friday 2026-12-11

- No posts scheduled.

## Saturday 2026-12-12

- No posts scheduled.

## Sunday 2026-12-13

- No posts scheduled.

## Unscheduled drafts

- [linkedin] (draft) Draft: quarterly lessons from running a…

=== Engagement review ===
# Engagement review

Posts analysed: 6
Total engagement: 2137
Best platform: tiktok
Best time slot: evening
Best hour: 21:00

## By platform

| Platform | Posts | Likes | Comments | Shares | Avg weighted |
| --- | ---: | ---: | ---: | ---: | ---: |
| instagram | 1 | 340 | 42 | 15 | 469.0 |
| linkedin | 1 | 45 | 11 | 4 | 79.0 |
| tiktok | 2 | 1190 | 116 | 138 | 918.0 |
| x | 2 | 200 | 24 | 12 | 142.0 |

## By time slot

| Slot | Posts | Likes | Comments | Shares | Avg weighted |
| --- | ---: | ---: | ---: | ---: | ---: |
| night | 0 | 0 | 0 | 0 | 0.0 |
| morning | 2 | 165 | 29 | 13 | 131.0 |
| afternoon | 2 | 290 | 26 | 21 | 202.5 |
| evening | 2 | 1320 | 138 | 135 | 1000.5 |

## Suggestions

- Double down on tiktok: it averages 918.0 weighted engagement per post across 2 posts.
- Shift more posts into the evening slot, currently the strongest time band.
- Anchor flagship posts near 21:00, the best-performing publication hour.
```

## Feature matrix

| Capability | X | Instagram | TikTok | LinkedIn | YouTube |
| --- | --- | --- | --- | --- | --- |
| Queue with draft/scheduled/published | Yes | Yes | Yes | Yes | Yes |
| Conflict detection (min interval) | Yes | Yes | Yes | Yes | Yes |
| Best-time suggestions | Yes | Yes | Yes | Yes | Yes |
| Character limit enforced | 280 | 2200 | 2200 | 3000 | 5000 |
| Hashtag cap applied | 3 | 30 | 20 | 5 | 15 |
| Link handling | Flat 23-char cost | Link-in-bio CTA | Link-in-bio CTA | Raw link | Raw link |
| CSV calendar export | Yes | Yes | Yes | Yes | Yes |
| Markdown weekly calendar | Yes | Yes | Yes | Yes | Yes |
| Engagement review | Yes | Yes | Yes | Yes | Yes |

### Module map

| Module | Responsibility |
| --- | --- |
| `social_post_scheduler.models` | `Post`, `PostStatus`, `Conflict`, `EngagementRecord`, platform normalisation |
| `social_post_scheduler.queue` | `PostQueue`: create/read/update/delete, time ordering, upcoming posts |
| `social_post_scheduler.conflicts` | Minimum-interval and same-moment conflict detection |
| `social_post_scheduler.best_times` | Built-in per-platform posting-slot rules and queries |
| `social_post_scheduler.variants` | Per-platform truncation, hashtag caps, link rules, validation |
| `social_post_scheduler.exporters` | CSV export and Markdown weekly calendar |
| `social_post_scheduler.analytics` | Engagement aggregation and review reports with suggestions |

## How the pieces behave

- **Queue.** Posts carry platform, content, scheduled time, status
  (`draft`, `scheduled`, `published`), hashtags and an optional link.
  Scheduled and published posts must have a time. Listings sort timed
  posts first, earliest first, with untimed drafts last.
- **Conflicts.** Two posts on the same platform conflict when their
  gap is strictly below the configurable minimum interval (default
  60 minutes). Posts at the same moment always conflict. Drafts are
  ignored unless `include_drafts=True`.
- **Best times.** A built-in rules table encodes common creator
  guidance per platform and weekday. Query one day, a whole week, all
  platforms at once, or the next slot after a given moment.
- **Variants.** One base draft becomes a variant per platform:
  hashtags are capped, overlong text is truncated with an ellipsis so
  the result always fits, X links cost a flat 23 characters, and
  platforms without clickable caption links get a "link in bio" call
  to action. `validate_text` reports rule violations for any draft.
- **Export.** CSV gives one row per post for spreadsheets and
  automation. The Markdown week view groups posts by day and lists
  unscheduled drafts separately so nothing disappears.
- **Review.** Engagement records aggregate by platform, time slot
  (night/morning/afternoon/evening) and hour. Rankings use average
  weighted score per post (likes + 2 x comments + 3 x shares), so
  volume alone does not win. The report names the best platform,
  slot and hour, and suggests next actions.

## Monetization integration

This library is the scheduling and review base for a content
production service, for example an AI UGC ad gig or a content-factory
pipeline:

1. **Intake.** Each client brief becomes a set of queue entries with
   platform, copy, hashtags and target slots from the best-time
   rules.
2. **Production.** Generated variants are validated per platform
   before human review, so client-facing drafts never break a
   character or hashtag rule.
3. **Delivery.** CSV and Markdown calendars are the client-visible
   deliverable: what ships, where, and when, with conflicts already
   resolved.
4. **Retention loop.** After publication, engagement data feeds the
   review report. The best-platform and best-slot findings become
   the evidence base for the next content round and for upselling
   higher-volume packages.

Because the library has no dependencies and no network calls, it
drops into gig tooling, batch scripts and small services without
infrastructure work.

## Limitations

- Planning and analysis only: the library does not publish to any
  platform, hold credentials, or call platform APIs. Pair it with
  your own posting mechanism.
- The queue is in-memory. Persist posts yourself (for example by
  exporting CSV) if you need durability across runs.
- Best-time rules are a generic heuristic in local audience time,
  not a guarantee of reach. Time zones are the caller's
  responsibility: datetimes are used as given.
- Character counting is plain Unicode code-point counting, with
  X's flat link cost applied. It does not model every platform
  nuance such as weighted emoji counting on X.
- Engagement review ranks by average weighted score; with very few
  posts the "best" slot can be noise. Collect a couple of weeks of
  data before restructuring a cadence around it.

## Roadmap

- JSON import/export for queues and engagement records.
- Time-zone-aware scheduling with per-platform audience zones.
- Recurring post templates (weekly series with slot rules).
- Best-time personalisation: blend the built-in table with a
  creator's own engagement history.
- Optional SQLite persistence layer behind the same queue API.

## Running the tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The suite covers the queue, conflict detection, best-time rules,
variants, exporters and analytics, plus fixed-seed randomised oracle
tests that compare conflict detection, queue ordering, analytics
aggregation and variant rule compliance against brute-force
references.

## License

MIT. See [LICENSE](LICENSE).
