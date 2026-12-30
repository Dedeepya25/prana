# 01: Product Spec (v4)

PRANA turns photos of prescriptions and lab reports (printed or handwritten) into a verified medical timeline, reminds the patient to take medicines, and works as an emergency tool: a QR that shows responders what to do and what matters, and emails family when it is scanned.

Prototype, synthetic data only, not a certified medical system. The disclaimer appears in the footer of every page and on About.

## 1. Users
| Persona | Access |
|---|---|
| **Patient (owner)** | Logged in; one account = one patient |
| **Responder / bystander** | Scans the QR; no login |
| **Doctor** | Opens a link the patient sent; no login |
| **Emergency contact** | Receives an email when the QR is scanned; no account |

## 2. Navigation (exactly these six, in this order)
**Home · Upload Records · Lab Trends · Sharing Links · Emergency QR · About**
- Upload Records has two tabs: **Documents** and **Timeline**.
- Sharing Links has two tabs: **Links** and **Access history** (the audit log).
- Review a document at `/records/:id/review` (opened from the Documents tab).
- The user menu (bottom of the sidebar) has: Notification settings, Log out.

## 3. Non-goals (do NOT build)
Non-English documents, payments, chat, appointments, doctor logins, family accounts, native mobile app, AI diagnosis or medical advice, ABDM integration, admin panel, social login, email verification, password reset by email, multi-language UI, email reminders, non-medication reminders (e.g. "drink water"), sex/gender, medical devices, advance directives, **GPS or any location feature (location sharing, live tracking, tracking page, hospitals map)**, SMS/WhatsApp alerts.

## 4. Flows

**F1 Register and onboard.** Register (name, email, password, DOB, optional phone, prototype-notice checkbox) → Home with an onboarding checklist: *Upload a document → Set up emergency profile → Add an emergency contact → Generate QR → Turn on reminders*.

**F2 Upload → check quality → OCR → review → confirm.**
1. Upload Records → drag/drop, browse, or camera. JPG, PNG, PDF; ≤10 MB; ≤10 pages. The patient picks the kind: **Auto-detect**, **Prescription**, **Lab report** or **Handwritten**. Printed documents are read locally. **Handwritten** documents need a consent tick ("I allow this image to be sent to Google Cloud Vision to read the handwriting") and are then read by Google Cloud Vision (see `05` section 10). If a printed read fails, the dialog offers **Try as handwritten** (consent again) or **Enter manually**.
2. **Quality pre-check** (before OCR): blur, darkness, glare, small size, cut-off page. If it fails: a dialog with the issue and tips, buttons **Retake / Choose another** and **Use anyway**.
3. The document shows "Reading your document…" and the status updates by polling.
4. **Review screen**: the original on the left, extracted fields on the right. Low-confidence fields are amber with a "Check this" badge; clicking a field highlights it on the image. Only the whitelisted fields are shown (see `05_OCR.md`); anything else on the page is discarded. **Handwritten documents: every field is amber, a banner says "Handwriting reading is less accurate. Please check every field.", and Confirm needs the tick "I checked every field against the original".** Any document can also be entered by hand: **Enter manually** shows the photo beside a form with drug-name autocomplete.
5. The patient fixes values and clicks **Confirm record**. Nothing is on the timeline, labs, reminders or emergency suggestions until confirmed.
6. After confirming a **prescription**, a dialog offers **"Set up reminders for these medicines?"** with default times (editable) → Save or Skip.
7. After confirming, the Home page may show **suggested emergency-profile updates** (see §5.7).

**F3 Medication reminders** (details in `07`). Reminders are generated only from confirmed prescriptions the patient accepts, or added manually. Each medicine has one or more dose times, each anchored to a meal (before/at/after breakfast, lunch, dinner, bedtime) or a custom time, and fully editable. They appear on Home and arrive by Web Push.

**F4 Emergency profile and QR.** Emergency QR page, three tabs: **Profile**, **Contacts & alerts**, **QR**.
- Profile: blood group, allergies, conditions (chips; selecting a known condition marks it "Guidance available"), a **headline condition** (shown in the red banner), medications (max 8), notes (≤200), and **Preview what responders see**.
- Contacts & alerts: 1–2 contacts, the notify toggle, **Send test alert**.
- QR: shows the QR (re-downloadable), Download PNG, Print card, Rotate QR, last scanned.

**F5 Emergency scan (public).** The responder scans the QR → `/e/<token>`.
1. The page loads the minimal profile and shows it at once, with a small bottom sheet titled **"Emergency profile opened"**.
2. The page's JavaScript calls the scan endpoint, which emails the contacts. The sheet shows the result: sending, sent (with the time), recently notified, failed (with **Try sending the alert again**), or no contacts set up.
3. The page has two tabs, **Help now** (look for, Do, Don't, Call 108 if) and **Medical details**, plus **Call 108 ambulance**, **Call 112** and tap-to-call buttons for the family.
4. **No location is requested, shared or tracked, and there is no map or hospitals list.** The ambulance service handles routing.

**F6 Doctor sharing.** Pick records → expiry (24 h / 7 d / 30 d) → label → link shown once. Doctor view is read-only; the patient can revoke at any time.

**F7 Access history.** The Sharing Links → Access history tab lists every access event; filter, export CSV.

**F8 Lab trends and insights.** Pick a test → chart with the reference band, a change-vs-previous card, a results table. Home shows rule-based insights (see `07`).

## 5. Feature specs and acceptance criteria

| # | Feature | Acceptance criteria |
|---|---|---|
| 1 | Upload | Magic-byte validation; ≤10 MB; encrypted at rest; returns id and `processing` in <1 s |
| 2 | Quality pre-check | Returns issues in <1.5 s; the user can override with "Use anyway" |
| 3 | OCR | See `05_OCR.md`; per-field confidence, boxes, whitelist only |
| 4 | Review | Flagged fields amber; required fields enforced; confirm sets `confirmed` |
| 5 | Timeline tab | Newest first; filter by type and date; expand for fields; "View original" (if retained) |
| 6 | Lab trends | Single test per chart; reference band; abnormal points marked with icon + colour; <2 points shows a "Only one result" note |
| 7 | Reminders | Editable slots; statuses Due/Upcoming/Taken/Skipped/Missed/Snoozed; Web Push delivery; no email, no in-page popups |
| 8 | Insights | Rule-based, neutral wording, each links to its source |
| 9 | Emergency profile | Validated; ≤8 medications; headline condition; preview |
| 10 | Suggestions | Created after confirmation; applied only on patient approval; dismissed ones don't reappear |
| 11 | QR | Random 32-byte token; QR encodes only the URL; re-downloadable; rotate invalidates the old one at once |
| 12 | Scan alert | Email within 10 s; cooldown 10 min per QR; failure of one channel doesn't block others; all attempts logged |
| 13 | Handwriting reading | Only with per-upload consent; sent to Google Cloud Vision; every handwritten field flagged; confirm needs "checked every field"; daily limit; falls back to assisted manual entry on failure, quota or no internet |
| 14 | Assisted manual entry | Photo beside a form with drug-name autocomplete and frequency presets; available for any document; the patient still presses Confirm |
| 15 | Sharing | Scope, expiry and revocation enforced server-side; token shown once |
| 16 | Access history | Every public/shared access written in the same transaction as the read |

## 6. Alert channels
- **Email (SMTP): the working channel.** Gmail App Password or Brevo/Mailtrap. Config in `.env`.
- **Telegram bot: optional second channel.**
- **SMS: not a real channel.** Twilio trial only texts verified numbers, and India needs DLT registration. Behind `ENABLE_TWILIO_SMS=false` for demos only.
- Family phone numbers are used for tap-to-call on the emergency page.
- Channels implement one interface `Notifier.send(contact, message)`.

Alert email (exact text):
> Subject: PRANA alert: {FirstName}'s emergency QR was scanned
> The emergency QR for **{FirstName}** was scanned at **{time} IST**. This is an automated notice; the reason for the scan is unknown. Please try to contact {FirstName}.

There is no location, map link or tracking link in any email.

## 7. Public emergency data (fixed model, nothing more)
`first_name`, `surname_initial`, `age`, `blood_group` (+ the note "patient-reported, not for transfusion decisions"), `headline` (condition + one-line warning), `allergies[]`, `conditions[]`, `medications[]` (≤8: name + dose), `guidance[]` (for the patient's guided conditions: look_for, do, dont, call_108_if), `contacts[]` (name, relation, phone; never email or Telegram id), `notes`, `emergency_numbers`, `updated_at`, `entered_by: "patient"`. Serialised through one Pydantic model so nothing else can leak.

## 8. Error and empty states (every screen)
Loading skeletons; empty states with one clear action; network errors with retry; invalid/expired token pages ("This link is no longer valid", no hint whether it ever existed); OCR failure ("We couldn't read this document" + retake tips + manual entry); push not supported/blocked messages; handwriting service unavailable or over quota ("We couldn't read the handwriting. Enter it here with the photo beside it.").

## 9. Limitations (shown on About)
Printed English documents are read locally; handwritten documents are read by Google Cloud Vision, which is less accurate, needs internet and needs the patient's consent; OCR can be wrong, so the patient confirms every record; the app has no GPS or location features; Web Push needs a browser that allows it (iPhone: add the site to the Home Screen first); first-aid guidance is general information, not medical advice; not ABDM/HIPAA compliant; synthetic data only.
