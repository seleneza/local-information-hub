# Output contract v1

`bundle.json` contains `schema_version`, `messages`, and `candidate_links`.

Each message has `id`, `source`, `instance`, `source_id`, `channel`, `timestamp` (UTC ISO 8601 or null), `subject`, `text`, and `quality`. `id` hashes a structured tuple of source, instance, channel and source ID. Payload text remains unchanged; this hash is not a privacy filter.

A candidate link has `left`, `right`, `reason`, `references` and `review_required: true`. Neither conflicts nor ownership are inferred. Message deletions and historical revisions are not reconciled by v1. A missing source fails the run rather than silently reporting complete coverage. Collection is completed before ingestion begins.

`records.csv` is a compatibility view for the separate dashboard. Columns:

```text
id,date,source,site,channel,sender,subject,text,thread_id,topic_hint,category,url
```

Unsupported values remain blank. Candidate links are deliberately not converted into native thread IDs: unreviewed matches must not become confirmed dashboard topics. Site, owner and business category are downstream concerns. The dashboard may independently group or classify this CSV; its inferred states are not collection facts.

Email/Slack input exports use `id,channel,timestamp,subject,text`. The script does not parse arbitrary native exports; adapt such exports to this documented shape before importing. SQLite input schemas are illustrated in `make_demo.py`, not promised as universally compatible with all desktop versions.

Operational limitations: pairwise matching is quadratic in message count and intended for a small demonstration; it requires indexing/windowing before large-scale use. Writes to the output files are not an atomic multi-file publication and the runner is not a concurrent service. Exported CSV is for programmatic use; untrusted formula-like message text must not be opened in a spreadsheet without appropriate handling.
