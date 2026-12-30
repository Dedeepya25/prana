# 07: Reminders, Web Push, Insights, Suggestions, First-aid Guidance

> v4: the live location and tracking section was removed (no GPS anywhere). The filename keeps "LOCATION" only so that existing references still work.

## A. Medication reminders

### A1. Where they come from
- After a prescription is confirmed, the API returns `reminder_defaults` (one per medicine). The frontend shows "Set up reminders for these medicines?" using the reminder editor, pre-filled and editable. The patient saves or skips. **Nothing is scheduled without the patient saving.**
- Manual add: Home → Edit schedule → **+ Add medicine**.
- Medicines marked **as needed** (SOS/PRN) are saved as plans with `as_needed=true` and **no times**; they appear in the "As needed" list only.

### A2. Default dose times
Meal anchors come from `user_settings.meal_times` (defaults: breakfast 08:00, lunch 13:00, dinner 20:00, bedtime 22:00).
| Frequency (parsed) | Default dose times |
|---|---|
| `1-0-0`, OD, QD, "once daily" | Breakfast |
| `0-1-0` | Lunch |
| `0-0-1` | Dinner (if timing says "bedtime"/HS → Bedtime) |
| `1-0-1`, BD, BID, "twice daily" | Breakfast + Dinner |
| `1-1-1`, TDS, TID | Breakfast + Lunch + Dinner |
| `1-1-1-1`, QID | 08:00, 12:00, 16:00, 20:00 as custom times |
| HS | Bedtime |
| SOS, PRN, "if needed" | As needed (no times) |
| Unknown / unparsed | No times; the editor shows "Add dose times" |
Relation and offset from the prescription timing: "before food" → **Before, 30 min**; "after food" → **After, 30 min**; "with food" → **At, 0**; no timing → **At, 0**. The patient can change any of them. Example: `1-0-1`, after food → "After Breakfast 30 min → 8:30 AM" and "After Dinner 30 min → 8:30 PM".

### A3. Editing (the patient can do all of this)
Per dose time: Relation (Before/At/After), Anchor (Breakfast/Lunch/Dinner/Bedtime/Custom), Offset 0–120 min, Custom clock time, Days of week, enabled toggle; add or delete times; so "before breakfast and after dinner", "after lunch", extra afternoon doses, etc. are all possible. Per plan: start date, end date (or ongoing), active toggle, drug name, dose text. Editing a plan regenerates its **future pending** dose logs only; history is untouched. `resolved_time = anchor_time ± offset` (custom: the custom time); the editor shows it live.

### A4. Dates
Start = today if the prescription date is in the past, else the prescription date. End = prescription date + duration (if a duration was parsed); if that end date is already past, no plan is offered and the dialog says so. No duration → ongoing.

### A5. Dose generation and statuses
- A scheduler job (APScheduler, every 60 s, in-process, single worker) ensures `dose_logs` exist for today and tomorrow (user timezone) for every active plan time that applies that day.
- Statuses: `pending` → shown as **Upcoming** until `scheduled_for`, then **Due now**; `taken`; `skipped`; `snoozed` (until `snoozed_until`); `missed` (no action 2 hours after `scheduled_for`; the job sets it).
- Taken is allowed on a missed dose (sets `late=true`, status `taken`).
- Snooze = +15 min, max 3 times, then the dose stays due until missed.
- Adherence (7 days) = taken ÷ doses whose time has passed (taken, skipped, missed). Skipped counts as not taken. Wording stays neutral ("12 of 14 doses taken").
- Changing meal times in settings re-resolves future pending doses.

### A6. Display rule (important)
Reminders are **shown on the Home page** (the Medication Schedule card, which refreshes every 60 s while the tab is visible and on window focus) and **delivered by Web Push**. There are **no in-page popups, toasts, banners, sounds, or Notification-API timers** for reminders. Ordinary action feedback toasts ("Saved") are fine.

## B. Web Push
Stack: `pywebpush` (backend), VAPID keys in `.env` (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT=mailto:...`; generate with a one-off script), a service worker `frontend/public/sw.js`, the browser Push API.

**Subscription flow:**
1. The Home banner or Notification settings has a button **Enable notifications**. The permission is requested **only on that click**.
2. On "granted": register `sw.js`, `pushManager.subscribe({userVisibleOnly:true, applicationServerKey})`, POST the subscription to `/push/subscribe`.
3. Settings shows On/Off/Blocked; **Send test notification** calls `/push/test`; **Turn off** unsubscribes locally and calls `DELETE /push/subscribe`.
4. Multiple devices are allowed (one subscription each).

**Sending:** the scheduler, for each dose with `scheduled_for <= now`, `status in (pending, snoozed with snoozed_until <= now)` and `push_sent_at IS NULL` (or re-send after a snooze), does a conditional `UPDATE ... SET push_sent_at=now WHERE id=? AND push_sent_at IS NULL` (so only one sender wins) and then pushes to all the user's subscriptions. On HTTP 404/410 delete the subscription; on other failures increment `failed_count` and delete after 5.

**Payload (default, private):** title `PRANA reminder`, body `A medicine dose is due. Open PRANA.` If `push_show_names=true`: body `Time for Metformin 500 mg.` (several due at once are grouped: `3 doses are due.`). `tag` = the dose id (replaces duplicates), `data.url="/"`.
**Click:** the service worker focuses an existing PRANA tab or opens `/`.
**Stretch (only after everything else works):** action buttons *Taken* / *Snooze* that call the dose action with a short-lived signed dose-action token carried in the payload, since the service worker has no access token.

**Limits to show in the UI and the report:** push needs HTTPS (localhost is fine for development); desktop browsers must be running; on iPhone the site must be added to the Home Screen first; the user can block notifications in the browser; a closed laptop won't receive pushes.

## C. Insights (rule-based; no AI)
Computed on request by pure functions (unit-test each rule). Wording is neutral: use "higher/lower than", "within/above/below the reference range printed on the report". **Never** use "improved", "worsened", "good", "bad", "you should", diagnosis words, or medical advice. Rank: attention first, then newest; return at most 5; each links to its source (a lab trend or record).
| Rule | Text template | Severity |
|---|---|---|
| Latest value above/below the printed range | "{Test} is {above|below} the reference range ({value} {unit}; range {low}–{high})." | attention |
| Latest value within range | "{Test} is within the reference range." | info |
| Change vs previous (≥5% difference) | "{Test} is {higher|lower} than your previous report ({new} vs {old})." | info |
| Stable (<5% change) | "{Test} is similar to your previous report." | info |
| Stale test | "Your last {Test} result is from {N} months ago." (N ≥ `lab_stale_months`) | info |
| Adherence | "{taken} of {due} doses taken this week." | info |
| Needs review | "{n} documents are waiting for your review." | attention |
| Pending suggestions | "{n} suggested updates for your emergency profile." | attention |
| Emergency readiness | "Your emergency profile is missing: {items}." | attention |
Health Overview counts use each test's latest value against its printed range (default range only when none is printed, and then labelled "default range").

## D. Emergency-profile suggestions (suggest, then approve)
Created when a prescription is confirmed or a plan ends. **Nothing is ever applied automatically.**
- **add_medication:** a confirmed, non-as-needed medicine that appears in `drug_condition_hints.csv` and isn't in the profile's medications. Text: "Add {drug dose} to your emergency medications?"
- **add_condition:** the hints file maps that medicine to a condition that isn't in the profile. Text: "{Drug} is commonly used for {condition}. Add {condition} to your conditions? Only you know your diagnosis."
- **remove_medication:** a medication in the profile whose plan ended more than 7 days ago. Text: "Your reminder plan for {drug} ended on {date}. Remove it from your emergency medications?"
Approve applies the change, sets `profile_updated_at`, audits `suggestion_approved`. Dismiss audits `suggestion_dismissed` and is remembered (unique constraint), so it doesn't reappear. The suggestions show on Home (card) and at the top of Emergency QR → Profile.

`data/drug_condition_hints.csv` columns: `drug_alias`, `condition_label`, `guidance_key`, `reviewed`. Starter rows (**mark `reviewed=false` until a person checks them; many drugs have several uses, so the text always says "commonly used for"**): levetiracetam, valproate/valproic acid, carbamazepine, lamotrigine → epilepsy; metformin, glimepiride, gliclazide, insulin (glargine, aspart, human) → diabetes; salbutamol/albuterol, budesonide-formoterol → asthma; tiotropium → copd; warfarin, apixaban, rivaroxaban → blood_thinners; adrenaline/epinephrine auto-injector → severe_allergy; hydroxyurea → sickle_cell.

## E. Live location and tracking: REMOVED in v4
There is no location sharing, live tracking, tracking page, location table or hospitals map. The scan alert is a plain email ("the QR was scanned at {time}") and the emergency page shows the condition, Do/Don't, medicines, call buttons and family contacts. Do not add any geolocation code. Reason (for the report): a web page can only report the location of the device it runs on, so it cannot track an unconscious patient's phone, and the ambulance service handles routing.

## F. First-aid guidance library
File: `backend/data/first_aid_guidance.json` (provided). Keys: `epilepsy`, `diabetes`, `asthma`, `copd`, `heart_disease`, `stroke_history`, `severe_allergy`, `blood_thinners`, `dialysis`, `sickle_cell`. Each entry: `display_name`, `headline`, `look_for`, `do[4]`, `dont[3]`, `call_108_if[3]`, `sources[]`, `reviewed`, `reviewed_by`, `reviewed_on`.
- **The text is drafted, not clinically approved.** Every entry ships with `reviewed:false`. A qualified person (e.g. a medical student or doctor) must compare each entry with current Red Cross, St John or NHS first-aid pages, edit it, and then set `reviewed:true`, with their name and the date.
- The app shows only `reviewed:true` entries, unless `SHOW_UNREVIEWED_GUIDANCE=true` (demo mode); in that mode the public page footer adds "Guidance not yet clinically reviewed (prototype)".
- Language is gender-neutral ("they", "the person"). The guidance is general information, not advice for a specific person, and the page footer says so.
- A condition without a library entry shows only its name, with the fallback text in `02` S12.
- Optional later entries: adrenal insufficiency, chemotherapy/low immunity, pregnancy, hearing or speech difficulty, recurrent fainting.

## G. Seed additions (see also `06`)
- **Neha Kulkarni** (`demo.neha@example.com`): epilepsy as the headline condition, levetiracetam 500 mg `1-0-1` after food, contacts Suresh (Father) and Lakshmi (Mother) with your team's real inboxes; QR active.
- **Rohan Verma** keeps the diabetes/hypertension story with lab trends; has 3 reminder plans (Metformin after breakfast and dinner, Telmisartan after breakfast, a vitamin as needed) and 7 days of dose logs (about 85% taken), 2 pending suggestions, and one push subscription row removed (the demo registers a real one live).
