# Local Information Hub

## Operational purpose and my role

**Centralising scattered information for clearer operational follow-through.**

I defined how information from separate channels should be collected, structured and traced back to its source, then iterated on a local collection workflow with AI-assisted implementation. The aim is to give downstream reporting a consistent starting point and make related discussions easier to review.

**One operational subject can be discussed in a message thread, revisited by email and updated in a team channel. This project centralises those records while preserving their source and differences.**

A local, script-based collection layer with a shared output contract. It can feed a scripted dashboard or a separate, explicitly approved AI-assisted review workflow. It contains no dashboard and makes no model calls.

## Why this architecture

The underlying operating context used local desktop message access where an appropriate approved connector was unavailable. Reading selected local records avoids introducing an external message-processing service. This is a deployment decision, not a claim that all platforms lack APIs or that local storage alone guarantees security.

This repository is a fresh, simplified reconstruction for portfolio review, informed by inspected local read-only collector patterns. It is not a copy of the production system or proof of four live integrations.

## Run the complete fictional example

Python 3.9+; standard library only. Run from the repository root:

```sh
python3 make_demo.py work/input
python3 hub.py --config work/input/config.json --output work/output
python3 hub.py --config work/input/config.json --output work/output
python3 -m unittest discover -s tests -v
```

Use a new directory for `make_demo.py`; it refuses to overwrite a source database. No live application path is built in. The example creates its own small SQLite databases and CSV files.

First run: **4 messages, 3 candidate links, 4 insertions**.
Second run: **0 insertions, 4 unchanged messages**.

The fictional email says Wednesday while a message says Tuesday. Both remain in the output. A shared reference links them for review; the script does not decide which date is correct.

## Source adapters

| Source | Mechanism in this demonstration | Coverage |
| --- | --- | --- |
| iMessage | Read-only SQLite query, explicitly selected chat IDs | Text and Apple-epoch nanosecond dates from a documented schema subset |
| WhatsApp | Read-only SQLite query, explicitly selected conversation IDs | Text and Apple-epoch second dates from a documented schema subset |
| Email | Explicit local CSV export | Import contract; no live mailbox connection |
| Slack | Explicit local CSV export | Import contract; no live workspace connection |

Desktop schemas can change. This demo tests synthetic schema fixtures only. Rich-text decoding, attachments, reactions, edits with no text, deleted records and account discovery are outside the supported subset. Empty message text is flagged, not reconstructed.

## Pipeline

```mermaid
flowchart LR
    I[iMessage snapshot] --> A[Read-only adapters and allowlists]
    W[WhatsApp snapshot] --> A
    E[Email CSV export] --> A
    S[Slack CSV export] --> A
    A --> N[Canonical records and UTC dates]
    N --> D[SQLite identity-based upsert]
    D --> R[Cross-source candidate links]
    R --> J[bundle.json: records and evidence links]
    D --> C[records.csv: downstream compatibility]
    J --> H[Explicitly approved review workflow]
    C --> B[Separate scripted dashboard]
```

## What the code demonstrates

- **Scoped collection:** an empty allowlist reads no records. No conversation is implicitly authorised.
- **Source identity:** source, source instance, conversation and message ID form a stable key. Identical IDs from different sources remain separate.
- **Repeatable ingestion:** unchanged messages do not create new rows; changed content updates the existing record. This is current-state storage, not a complete revision-history archive.
- **Conservative recouping:** messages from different platforms sharing an explicit `CASE-123` reference receive candidate links. All links require review; there is no semantic or fuzzy matching claim.
- **Traceability:** records retain source IDs, timestamps, channel and quality flags. An undated message remains undated; timestamps without a timezone are rejected.
- **Independent consumers:** `bundle.json` preserves correlation evidence. `records.csv` can be consumed by the [operations dashboard](https://github.com/seleneza/local-operations-dashboard).

## Files to inspect

- [hub.py](hub.py): adapters, normalisation, upsert, candidate matching and exports.
- [make_demo.py](make_demo.py): four fictional sources, including conflicting updates.
- [tests/test_hub.py](tests/test_hub.py): functional and read-only checks.
- [examples/bundle.json](examples/bundle.json): inspect the canonical result without running code.
- [DATA_CONTRACT.md](DATA_CONTRACT.md): the shared interface and downstream boundary.
- [VERIFICATION.md](VERIFICATION.md): measured demo results and remaining limits.

## Privacy boundary

The demonstration has no network client, credentials or model dependency. It opens only the explicitly supplied files. SQLite inputs are opened in read-only/query-only mode; tests compare source hashes before and after ingestion.

Real local message databases remain sensitive, often decrypted and readable by authorised local processes. File permissions, device protection, retention and avoiding cloud-synchronised output folders are separate operational requirements. Exporting data to an AI service ends the local-only boundary and needs an explicit decision about permitted content. The sample does not perform that export.

The included dataset is entirely fictional. Source identifiers are preserved by design and would be sensitive on real inputs. Hashing identity keys is not anonymisation of message content. No actual contact names, messages, database copies, private links or computer paths are included.

No cost reduction, processing-speed improvement or production accuracy percentage is claimed.
