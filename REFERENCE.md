# Lead Extractor reference

Detailed information about duplicate handling, an example workflow, and stored data.

## How duplicate companies are merged

1. When an extraction is compared with existing companies, the app scores matches using configured signals such as email, phone, website domain, address, contact name, company name, and city.
2. If the same source is already linked to a company, it is matched back to that company. Otherwise, a score of 70 or more merges the extraction into the best match. A lower score creates a separate company, so a weak match can appear as a duplicate that needs manual review.
3. On a merge, emails, phones, addresses, locations, contacts, social links, opening hours, notes, and source filenames are combined, with duplicates removed. Existing company name and website are kept when already populated. A manually assigned non-unknown category is retained; extraction fills an unknown category and an empty subcategory when it has a matching value.
4. CRM follow-up information—status, rating, dates, and follow-up notes—is stored separately and is not replaced by an extraction merge. Company details you edit manually are saved in the company record; merges add list data and preserve populated names and websites.
5. Rebuild uses the same merge rules on saved extraction files. It does not make new discoveries from original sources; use a source retry to get a fresh extraction first.

### Example: two sources for a fictional UK publisher

The following example is fictional and uses a reserved `.example` domain.

1. You process a contact page for **North Pennine Books Ltd**, based in York. It yields the website `northpenninebooks.example`, the general email `hello@northpenninebooks.example`, and one contact, Alice Morgan. The app creates a company record and links the source file to it.
2. Later, you process a team page for the same publisher. It contains the same website and adds editor Ben Patel, `ben@northpenninebooks.example`, and the company's Leeds office address.
3. The shared website and email produce a strong match. The app merges the new extraction into the existing North Pennine Books Ltd record: Ben and his email and the Leeds address are added, while Alice and the original general email remain. Duplicate values are not added twice.
4. Your CRM status, such as **Contacted**, and your follow-up notes remain as they were. They are not part of the extracted company details.
5. If the second page has no matching website, email, phone, address, or other strong signal and scores below 70, it may become a separate company record. Check the duplicate-decision details in `LeadData/logs/application.log` and correct or merge records manually as needed.

<!-- Screenshot: merged UK example company record -->

## Review queue and rebuild

### Handle a source in Review queue

1. Open **Review queue** to see processing errors and extractions that need attention, such as a missing company name or low confidence.
2. Expand an item to read the error or proposed extraction. Check `LeadData/logs/application.log` for timestamped processing details and `LeadData/logs/llm_raw.jsonl` for the exact prompts and raw AI responses.
3. If you correct the source or want another extraction attempt, use the retry action with the selected model. Retrying calls the configured AI endpoint. The original source is retained under `LeadData/ingest/archived`.
4. Dismiss an item only when you no longer need to act on it. Dismissed review JSON is retained in `LeadData/review/dismissed` and excluded from company rebuilding.

<!-- Screenshot: Review queue with an expanded item -->

### Re-extract or rebuild

1. To ask the configured AI endpoint to extract an archived source again with the current prompt and selected model, open that company's **Original sources** section and choose the source to retry. This makes model calls; inspect the parsed HTML text first when the source is HTML.
2. To recreate company records from extraction JSON already saved in `LeadData/extracted`, use **Rebuild from saved data** in the setup panel. Rebuilding reads saved JSON only; it does not read incoming or archived source files and does not call the AI endpoint.
3. Rebuilding regenerates company records while CRM files, including follow-up status and notes, are kept separately. It cannot recover information that was never saved to an extraction JSON. Resolve sources still in Review queue by retrying them before rebuilding if you want them included.

<!-- Screenshot: rebuild controls and progress -->


## Contacts

Contacts are stored independently of companies, one JSON file per contact under `LeadData/contacts/`. `profile_urls`, `websites`, `emails`, and `phones` are each stored as a list; the first item of each list is mirrored into a singular field (`profile_url`, `website`, `email`, `phone`) for backward-compatible display and search. Manually entered values are kept as entered, including duplicates — the app does not deduplicate what you type by hand.

**AI extraction** (new contact draft, or an outreach history entry) calls the same configured AI endpoint used for companies, but as a single, unchunked request focused on one person: name, emails, phones, websites, profile URLs, mutual friends, an organization category/subcategory when clearly tied to a company, and a short general-info narrative (how/where you met, topics discussed — not a verbatim transcript). A profile URL is fetched server-side with the same headless-browser capture used for company sources; pasted text is used as-is. Values the AI returns are de-duplicated (case-insensitive) before merging.

**Mutual friends** (`mutual_friends`) is extracted only when the source text explicitly indicates a shared connection (phrasing like "mutual friend", "we both know X", "introduced by X") — the model is instructed not to guess one from a name that merely appears in the text. It's just another multi-value field under the hood (same additive merge, same dedup), so it behaves exactly like emails or websites server-side; the frontend's distinction is purely presentational — a highlighted panel on the contact page that only renders when the list is non-empty, with no manual add/edit control (it's a surfaced insight, not a hand-maintained field).

**Outreach history** entries are always logged as raw timestamped text, independent of whether AI enrichment succeeds. If the AI endpoint is unreachable or returns an error, the entry is still saved and the request reports no new fields added — nothing is lost, and the enrichment can be retried by adding another entry later. On success, new emails/websites/URLs/topics are merged directly into the contact's fields (duplicates skipped) with no separate confirmation step.

**Contact Notes** are a chronological, editable log stored directly on the contact record (`notes`, same shape as a company's CRM follow-up notes) — add, edit, or delete an entry in place; there's no AI involved.

**Background processing queue.** "Add to queue" (on new-contact extraction and on outreach) returns immediately instead of waiting for the AI call, via `POST /api/contacts/queue/extract` and `POST /api/contacts/{id}/outreach/queue`. For a brand-new contact, the record is written to disk immediately — with `name_pending: true` and a placeholder empty name if none was typed — so it can be saved and left before AI ever runs; the queued job then edits that same contact once it finishes, filling in the name the first time `name_pending` is true, in addition to the usual additive merge of multi-value fields and general info. There is no separate "draft to review" step — every queued job already targets a real, saved contact.

`organization_category`/`subcategory` are filled in by any merge — not just the first one on a `name_pending` contact — as long as the record doesn't already have a category set. This applies the same whether the contact was named from the start (typed by hand, or already past its first merge) or is still a placeholder, so a later outreach entry that's the first to reveal the person's organization still gets mapped into the existing category taxonomy.

Jobs are tracked in memory only (not persisted — a server restart drops anything still queued; the outreach raw-text log and the placeholder contact itself are unaffected, since those are written to disk synchronously before the job is even queued) and run one at a time through a single `asyncio.Lock`, so queuing several items doesn't flood the configured AI endpoint. `GET /api/contacts/queue` (or `/queue/{job_id}`) polls status, and `DELETE /api/contacts/queue/{job_id}` dismisses a job from that list — including one still queued, which simply discards its result when it eventually finishes; the contact itself is never deleted by dismissing a job. A job keeps running, and merges into its target contact, regardless of what the browser later navigates to; the frontend polls every 4 seconds and only touches the visible form if the user is still looking at the same contact.

The contact detail view offers two save buttons wired to the same `saveContact(goBack)` function: **Save** (`goBack = false`) saves and stays on the contact, **Save and go back** (`goBack = true`) saves and then calls `closeContactDetail()`. The return to the list only happens if the contact you were viewing when the save started is still the one being viewed when it finishes (the usual `contactRef` stale-navigation guard) — otherwise the save still lands, but nothing navigates.

**Category backfill.** `POST /api/contacts/categories/backfill` starts a one-off global job (tracked in `_contact_category_backfill_job`, a single dict rather than the per-contact `_contact_jobs` map, since it spans many contacts at once) that scans every contact on disk for `organization_category` empty but *some* existing text to infer from (`general_info` and/or stored `outreach` entry text, concatenated by `_contact_backfill_source_text`). For each candidate it re-runs `extract_contact` against that existing text under `_contact_llm_lock` — the same serialization used by the regular job queue, so the two never compete for the AI endpoint — and applies only `organization_category`/`subcategory` via `_apply_contact_category_if_missing`, re-checking under `_contact_file_lock` that the contact still has no category before writing (another job or a manual edit may have set one in the meantime). It deliberately does not merge `general_info` or multi-value fields the way `_merge_contact_extraction` does for a normal queued job — there's no new source text here, so re-merging the same text would just duplicate it a little more on every re-run. `GET /api/contacts/categories/backfill` polls `{status, total, processed, updated, error}`; only one backfill can run at a time (a second `POST` while one is `running` returns 409).

The **Add history entry** and **Add to queue** buttons on the Outreach history card are one shared pair of DOM elements reused for whichever contact is open, not one pair per contact. The frontend tracks which contacts have a submission in flight in a `contactOutreachBusyIds` set, keyed by `contact_id`, and only disables/relabels those buttons when the *currently open* contact is in that set (`refreshContactOutreachButtonsUI`, called after `openContact` and after either submission settles). Without this, submitting a synchronous (non-queued) entry for one contact — which blocks on the full AI call before its `fetch` resolves — would leave the shared button disabled for every other contact you switched to in the meantime, even though the backend itself runs that extraction without any lock and was never actually blocking them.

The Outreach history text/URL inputs are the same shared-element situation: `openContact` now clears both before rendering the newly opened contact's own history, so pasted text left over from whatever contact you were just looking at can't get submitted as a new entry on this one.

The underlying class of bug is any "compose a new entry" box: a field with no corresponding value on the record itself, so nothing already overwrites it the way `contact-first-name` or `contact-general-info` get overwritten from the freshly fetched record on every open. Those get missed unless someone remembers to clear them by hand. Auditing every field on both the contact and company detail views for this turned up two more instances, now also cleared on open: `new-contact-note-text` (the Contact Notes composer) in `openContact`, and `new-note-text` (the company's Follow-up Notes composer) in `openCompanyDetail`. `contact-extract-url`/`contact-extract-text` (the Extract-with-AI panel) got the same treatment in `openContact` even though that panel is hidden once a contact has a name — it costs nothing and removes a trap for whoever touches that visibility rule next. Every other field on both detail views is set directly from the fetched record (or rendered fresh into a container via `innerHTML`) on every open, so this class of bug doesn't apply to them.

A second lock (`_contact_file_lock`) separately guards every read-modify-write of a contact's JSON file — covering manual saves, notes, and the outreach/merge paths — so a manual "Save contact" can never race a background merge job for the same contact and silently overwrite its result (or vice versa). Saving an existing contact also pulls the latest saved values for its multi-value fields (emails, phones, websites, profile URLs) and unions in anything a background merge already added, so saving a form that's gone slightly stale can't erase background work.

Browser back/forward (including a mouse's side buttons) navigates between tabs and detail views. This is implemented with hash-based client-side routing (`pushState`/`popstate` against `location.hash`) rather than real paths, since the backend only serves one route (`GET /`) and has no catch-all handler for arbitrary paths.

`config/settings.json` controls `data_path`. The default is `~/LeadData`, outside this repository. The application creates this structure automatically:

```text
LeadData/
  ingest/incoming/   # manually saved source files and pasted text
  ingest/archived/   # original source files retained after processing
  ingest/parsed/     # parsed TXT files waiting in the extraction queue
  extracted/         # successful extraction JSON, before company merging
  companies/         # extracted company records
  crm/               # manually maintained CRM records
  contacts/          # individual contact records
  review/            # errors and low-confidence extractions
  logs/              # rotating application and raw AI request logs
  backups/
  categories.json    # user-managed category and subcategory taxonomy
```

Keep `data_path` outside the Git checkout. `.gitignore` excludes common local data folders and logs as a safety net. Never put lead or customer records in this public repository.

`logs/application.log` records ISO timestamps with the local UTC offset, source preparation duration, the selected model, extraction duration, per-candidate duplicate scores, decisions, and errors. `logs/llm_raw.jsonl` records each AI prompt and exact generated response, including source filename and chunk number. The raw log rotates at 10 MB and keeps five backups by default; `raw_llm_log_max_bytes` and `raw_llm_log_backups` in `config/settings.json` control its size. Raw logs contain the prepared source text sent to the AI endpoint and remain in the configured Lead data folder.

Duplicate weights, AI API URL, minimum extraction confidence, and custom CRM statuses can be configured in `config/settings.json`. New source files are parsed on a half-second polling cycle, regardless of current model activity. Parsed text is queued in `ingest/parsed`; a shared limiter caps model requests at 40 per rolling minute. The default merge threshold is 70. Processing decisions and errors are recorded in the rotating application log.

## Hosting online (login, Docker, backups)

`services/auth.py` implements an opt-in login: every route goes through `_AuthMiddleware` in `server.py`, which is a no-op whenever `LEAD_EXTRACTOR_AUTH_PASSWORD` is unset (the default — unchanged local/LAN behavior). When set, the middleware checks `request.cookies` for a signed session token (`issued_at.hmac_sha256(issued_at)`, no external dependency like itsdangerous) on every path except `/login`, `/api/login`, and `/api/auth/status`; an API request without a valid token gets a bare 401, a page request gets redirected to `/login`. There's one shared password, not per-user accounts, since this is a single-user app — a per-user system would need a user store this app has no other reason to have.

`services/storage.py`'s `load_settings()` lets three environment variables override what's otherwise read from disk, specifically so a container doesn't need a writable place for `config/secrets.json` or a first-run trip through the Settings UI: `LEAD_EXTRACTOR_API_KEY` (overrides the secrets file), `LEAD_EXTRACTOR_DATA_PATH` (overrides the `data_path` setting), and (read directly in `services/auth.py` and `server.py`) `LEAD_EXTRACTOR_AUTH_PASSWORD`/`LEAD_EXTRACTOR_SESSION_SECRET`/`LEAD_EXTRACTOR_DOMAIN`. `LEAD_EXTRACTOR_DOMAIN` additionally narrows the CORS `allow_origins` in `server.py` from the permissive `["*"]` default to that one domain — needed once login cookies are in play, since wildcard origins plus `allow_credentials=True` would otherwise let any site a logged-in user visits read this app's API responses cross-origin.

`scripts/backup.py` and `scripts/backup_scheduler.py` reuse `services/backups.create_data_archive` directly (the same function `GET /api/data/archive` calls) rather than going over HTTP, so a backup works the same whether or not login is enabled and produces a zip restorable from Settings → Data archive. The scheduler is a plain sleep-loop, not cron/systemd, specifically so it has no OS-level dependency and logs to stdout, which is what the `backup` Docker Compose service (under the `prod` profile) runs. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for the full walkthrough, including `Dockerfile`/`docker-compose.yml`/`deploy/Caddyfile` for automatic Let's Encrypt via Caddy.
