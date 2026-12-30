# 03: Data Model, Auth and Security Rules (v4)

SQLAlchemy 2.x + Alembic. SQLite for dev, PostgreSQL for deploy. UUID primary keys (36-char strings). Timestamps UTC with timezone; shown in the user's timezone. Every table has `created_at`. **Only Member B writes migrations.** All tables below are created in B's first migration.

## 1. Tables

### users
id, email (unique, lowercase), password_hash (argon2id), full_name, date_of_birth, phone null, is_active, failed_logins, locked_until null, last_login_at null.

### user_settings (1:1 with users)
user_id PK/FK, timezone (default `Asia/Kolkata`), meal_times JSON `{"breakfast":"08:00","lunch":"13:00","dinner":"20:00","bedtime":"22:00"}`, push_show_names bool default false, lab_stale_months int default 6.

### refresh_tokens
id, user_id, token_hash, expires_at, revoked, replaced_by_id null, user_agent. Rotated on each use; reuse of a revoked token revokes the user's whole family.

### documents
id, user_id, doc_type enum(`prescription`,`lab_report`,`unknown`), original_filename, stored_path (random UUID, no user extension), mime_type, size_bytes, page_count, sha256, status enum(`processing`,`needs_review`,`confirmed`,`failed`), failure_reason null, quality_report JSON null, `is_handwritten` bool default false, `ocr_method` enum(`tesseract`,`cloud_vision`,`manual`), `handwriting_consent_at` null (set only when the patient ticked consent for this upload), original_retained bool default true, ocr_engine_version, ocr_debug_json null (**only when `DEBUG_OCR=true`**; never in normal operation), uploaded_at, processed_at.

### records
id, user_id, document_id, record_type enum(`prescription_item`,`lab_report`), record_date null, doctor_name null, clinic_name null, `fields` JSON (whitelisted fields only), `field_confidence` JSON, `field_boxes` JSON (page, x, y, w, h normalised 0–1), `flagged_fields` JSON, confirmed bool default false, confirmed_at null, edited_by_user bool.
`fields` for `prescription_item`: `{drug_name, strength, form, frequency_code, frequency_text, duration_text, timing}`; for `lab_report`: `{report_name, lab_name, sample_date}`.

### lab_values
id, user_id, record_id, document_id, test_name, test_key null, value_numeric null, value_text, unit, ref_low null, ref_high null, ref_text, flag enum(`normal`,`low`,`high`,`critical`,`unknown`), measured_on, confidence, confirmed, flagged. Index (user_id, test_key, measured_on).

### emergency_profiles (1:1)
user_id unique, blood_group enum, allergies JSON list[str] (≤20), conditions JSON list of `{label, guidance_key|null}` (≤20), headline_condition_key null (must be one of the conditions' guidance_key), critical_medications JSON list of `{name, dose}` (**max 8**), notes str(200), notify_on_scan bool default true, `profile_updated_at`.

### emergency_contacts
id, user_id, name, relation, email, phone null, telegram_chat_id null, position (1 or 2). Max 2 per user.

### qr_tokens
id, user_id, token_hash (sha256 hex, unique index, used for lookup), **token_encrypted** (Fernet with `FILE_ENCRYPTION_KEY`; lets the owner re-download the QR), is_active, created_at, rotated_at null, last_scanned_at null, scan_count. One active token per user. Rotating sets the old row inactive and deletes its `token_encrypted`.

### share_links
id, user_id, token_hash unique, label, record_ids JSON, expires_at, revoked, revoked_at null, view_count, last_viewed_at null. **Token shown once** (not stored in plaintext).

### alert_events
id, user_id, qr_token_id, kind enum(`scan`,`test`), status enum(`sent`,`partial`,`failed`,`suppressed_cooldown`,`disabled`,`no_contacts`), per_channel_results JSON, created_at.

### reminder_plans
id, user_id, record_id null (source prescription item), drug_name, dose_text, start_date, end_date null (null = ongoing), as_needed bool default false, active bool default true, source enum(`prescription`,`manual`).

### reminder_times
id, plan_id, anchor enum(`breakfast`,`lunch`,`dinner`,`bedtime`,`custom`), relation enum(`before`,`at`,`after`), offset_minutes int (0–120), custom_time `HH:MM` null, days_of_week JSON list[0–6] null (null = every day), enabled bool.

### dose_logs
id, plan_id, reminder_time_id, user_id, scheduled_for (UTC), status enum(`pending`,`taken`,`skipped`,`missed`,`snoozed`), acted_at null, snoozed_until null, snooze_count int default 0, push_sent_at null, late bool default false. Unique (reminder_time_id, scheduled_for). Index (user_id, scheduled_for).

### push_subscriptions
id, user_id, endpoint (unique), p256dh, auth, user_agent, last_success_at null, failed_count int default 0.

### emergency_suggestions
id, user_id, kind enum(`add_medication`,`remove_medication`,`add_condition`), payload JSON, source_record_id null, status enum(`pending`,`approved`,`dismissed`), resolved_at null. Unique (user_id, kind, payload_hash) so dismissed items don't reappear.

### audit_logs
id, user_id, event_type, actor_type enum(`owner`,`public_qr`,`doctor_link`,`system`), actor_ref null, ip_prefix (IPv4 first 2 octets; IPv6 first 3 hextets), user_agent_short, details JSON (no medical data), result enum(`success`,`denied`,`error`), created_at. Index (user_id, created_at desc). **Append-only.**
Event types: `login_success`, `login_failed`, `logout`, `document_uploaded`, `document_original_viewed`, `document_original_deleted`, `record_confirmed`, `record_deleted`, `profile_updated`, `suggestion_approved`, `suggestion_dismissed`, `contact_changed`, `qr_generated`, `qr_downloaded`, `qr_rotated`, `emergency_viewed`, `emergency_scan_alert`, `handwriting_sent`, `share_created`, `share_revoked`, `share_viewed`, `share_denied`, `push_enabled`, `push_disabled`, `reminder_plan_changed`.

### Reference data (CSV/JSON loaded at startup)
`drugs.csv`, `lab_tests.csv` (see `05`), `first_aid_guidance.json` and `drug_condition_hints.csv` (see `07`), `common_passwords.txt`.

## 2. Auth
**Register:** email format; password 10–128 chars and not in the common-passwords list; DOB not in the future, age ≥13; `accepted_prototype_notice=true`. argon2id. Duplicate email → generic 409. Creates a `user_settings` row.
**Login:** 5/min per IP; 5 failures → locked 15 min; a generic error "Invalid email or password"; a dummy hash verify when the email is unknown (timing).
**Access token:** JWT HS256 (≥32-byte secret), 15 min, claims `sub, iat, exp, jti, type=access`; kept in memory only in the frontend.
**Refresh token:** random 32 bytes, stored hashed, 7 days, `HttpOnly; Secure (prod); SameSite=Lax; Path=/api/auth` cookie; rotated on use. On a 401 the frontend refreshes once, then redirects to login.
**CORS:** only the configured origin with credentials; in dev use the Vite proxy.
**The rule that matters:** every owner query filters on `user_id == current_user.id`, through a shared dependency/repository layer. A resource owned by someone else returns **404**, never 403.

## 3. Public tokens (QR and share links)
- `secrets.token_urlsafe(32)`. Lookup by `sha256(token)`.
- QR tokens are additionally stored encrypted so the owner can re-download; share-link tokens are never recoverable.
- Invalid, rotated, expired or revoked → the same 404 body `{"detail":"Not found"}`.
- Rate limits: public endpoints 30/min per IP; after 20 failures/min from one IP, block for 5 min.

## 4. Access rules (write a pytest for each)
| # | Rule | Expected |
|---|---|---|
| 1 | Owner A requests owner B's document/record/plan/share/suggestion | 404 |
| 2 | Owner route with no/expired/invalid access token | 401 |
| 3 | `GET /public/emergency/{token}` keys equal the allowed set exactly | Pass |
| 4 | Public response never has email, Telegram id, full surname, DOB, address, document ids | Pass |
| 5 | Rotated QR token on any public endpoint | 404 |
| 6 | Share link after expiry / revoke | 404, `share_denied` audit |
| 7 | Share link returns only scoped records and their lab values | Pass |
| 8 | Share link cannot fetch originals | 404 |
| 9 | Second scan within 10 minutes | `suppressed_cooldown`, no email, still audited |
| 10 | The scan alert email contains no location, map link or tracking link | Pass |
| 11 | Every public view writes an audit row in the same transaction | Pass |
| 12 | Upload with the wrong magic bytes | 415; >10 MB → 413 |
| 13 | 6th failed login | Locked, generic error |
| 14 | Reuse of a rotated refresh token | The family is revoked |
| 15 | Unconfirmed records never appear in timeline, labs, share, public, reminders or insights | Pass |
| 16 | `POST /documents` with `handwritten=true` but no `handwriting_consent=true` | 400; nothing is sent to Cloud Vision |
| 17 | Confirming a handwritten document without `checked_all=true`; and a handwritten result where any field is not flagged | 400; the flag-everything rule holds |
| 18 | Handwriting daily limit exceeded, or Cloud Vision unavailable | 429 `quota` / fallback to `ocr_method=manual`; the user is never blocked |
| 19 | Suggestions are never applied without an approve call | Pass |
| 20 | A push subscription is returned/removed only for its owner | 404 for others |
| 21 | Dose actions are limited to the owner's own doses | 404 for others |
| 22 | The whitelist: the stored `records.fields` contain only the whitelisted keys | Pass |

## 5. Files and encryption
- `data/uploads/<user_id>/<uuid>.bin`; never served statically.
- Fernet-encrypt every file with `FILE_ENCRYPTION_KEY`. Decrypt in memory only for OCR or the authenticated stream `GET /api/documents/{id}/file`.
- OCR temp files go in a per-request temp dir removed in `finally`.
- Strip EXIF (including GPS) on store; re-encode images with Pillow.
- Originals are retained by default; `DELETE /documents/{id}/original` removes the encrypted file, sets `original_retained=false` and keeps the confirmed records.
- Original responses: `Cache-Control: no-store`.

## 6. Other security requirements
- Headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` (tokens are in URLs), CSP allowing self, OSM tiles, and the API origin.
- Logs never contain tokens, passwords, push endpoints or medical values (redaction filter).
- Secrets only in `.env`; ship `.env.example`.
- Pydantic response models on every route.
- Limits: JSON body ≤1 MB; chip lists ≤20 items × ≤60 chars; notes ≤200.
- Cloud Vision (handwriting only): credentials via `GOOGLE_APPLICATION_CREDENTIALS` in `.env`, never committed; images are sent only after consent for that upload, with EXIF stripped and nothing else attached; never log the image, the filename or the returned text; per-user daily cap `HANDWRITING_DAILY_LIMIT` plus a global monthly cap to stay inside the free allowance; `ENABLE_HANDWRITING=false` switches the feature off and uses manual entry.
- Alerts run in background tasks; the result is written to `alert_events`.
- Web Push uses VAPID keys from `.env`; payloads are generic by default (see `07`). Delete a subscription after a 404/410 response from the push service.
- **Run uvicorn with a single worker** (the scheduler lives in-process); the duplicate-send guard is the conditional update on `push_sent_at`.
- HTTPS in deployment. Locally, Web Push needs `localhost` or HTTPS; for phone tests use a tunnel (`cloudflared` / `ngrok`).
