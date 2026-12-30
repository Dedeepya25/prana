# 02: Design and UI Spec (v4)

Images define layout and mood; **this file defines exact tokens, wording and behaviour**. If they conflict, this file wins. Placeholder names in the images (Sarah, Dedeepya, John Doe, Neha) are irrelevant.

## 1. Tokens (in `tailwind.config.js`; no hard-coded hex elsewhere)
| Token | Value | Use |
|---|---|---|
| `primary` | `#0E7490` | Buttons, links, active nav |
| `primary-dark` | `#155E75` | Hover |
| `primary-soft` | `#ECFEFF` | Selected rows, soft backgrounds |
| `bg` | `#F8FAFC` | App background |
| `surface` | `#FFFFFF` | Cards |
| `text` | `#0F172A` | Main text |
| `muted` | `#64748B` | Secondary text |
| `border` | `#E2E8F0` | Dividers |
| `success` / `success-soft` | `#16A34A` / `#F0FDF4` | Confirmed, normal, taken |
| `warning` / `warning-soft` | `#D97706` / `#FFFBEB` | Needs check, out of range, due |
| `danger` / `danger-soft` | `#B91C1C` / `#FEF2F2` | Emergency, errors |
| `navy` | `#1E3A5F` | Emergency-page secondary buttons |

Font Inter (self-hosted `@fontsource/inter`). Body 15px; small 13px; h1 28/700; h2 20/600; h3 16/600. Radius: cards 12px, buttons 8px, chips 999px. Icons: `lucide-react`. Touch targets ≥44px. WCAG AA contrast. Never rely on colour alone (add an icon or text to every status).

## 2. Layout
- **Desktop ≥1024px:** sidebar 240px (logo, six nav items, user menu at the bottom), content max-width 1100px, no decorative waveform graphics.
- **Mobile <1024px:** bottom tab bar with five items: Home, Upload Records, Lab Trends, Emergency QR, **More** (opens a sheet with Sharing Links, About, Notification settings, Log out).
- **Public pages** (`/e`, `/s`): no sidebar, single column, max-width 480px (emergency) or 880px (doctor).

## 3. Sidebar (exact labels and icons)
Home (`house`) · Upload Records (`cloud-upload`) · Lab Trends (`flask-conical`) · Sharing Links (`share-2`) · Emergency QR (`shield-plus`) · About (`info`). Active item: `primary-soft` background, `primary` text.

## 4. Routes
`/login`, `/register`, `/` Home, `/records` (`?tab=documents|timeline`), `/records/:id/review`, `/labs`, `/sharing` (`?tab=links|history`), `/emergency` (`?tab=profile|contacts|qr`), `/about`. Public: `/e/:token`, `/s/:token`.

## 5. Reference-image map (your 10 images)
Save as `/spec/reference/` using these names.

| Save as | Your image | Use for | Keep | Change |
|---|---|---|---|---|
| `s12-emergency-sheets.png` | 3 popups (alert sent / location sent / alert failed) | Emergency bottom sheet | Layout, button order, green/amber banners (use only the "alert sent" and "alert failed" popups) | **Delete** the "Share my location" button, the whole "Location sent" popup and the map; neutral pronouns ("their family"); add the states in §6 S12 |
| `s12-emergency-tabs.png` | Help now / Medical details | Public emergency page | Everything else | Remove "F" and "A+ (not for transfusion)" → "26 · A+ (patient-reported)" and put the transfusion note in Medical details; "her/she" → "they/the person"; **replace the Hospitals button** in the bottom bar with a second family contact (or Call 112 if only one contact) |
| `s9-emergency-qr.png` | Emergency QR (Profile tab) | Emergency QR settings | Tabs, chips, QR card on the right | Nav labels per §3; add headline condition, guided-condition ticks, up to 8 medications; the tab "QR" → "QR" stays; add the "Preview what responders see" button |
| `s8-sharing.png` | Shared links + create dialog | Sharing Links | Table, status badges | Nav labels; make the create dialog a modal; add the Links / Access history tabs |
| `s3-home.png` | Dashboard (Sarah) | Home | Greeting, 3 stat cards, Medication Schedule, Lab Insights, Quick Insights, Health Overview | Nav labels; remove "Other Reminders: drink water"; "as needed" medicines move to a separate "As needed" list without a reminder; add Due-now/Taken/Missed statuses and Taken/Snooze/Skip buttons; add "Turn on reminders" banner and "Suggested updates" card |
| `s7-labs.png` | Lab Trends, Hemoglobin | Lab Trends (main) | Test dropdown, range selector, chart with band, Quick insights, recent reports | Nav labels (the image says Home/Upload/Emergency/Activity); one test per chart |
| `s7-labs-summary.png` | Lab Trends, HbA1c big number | Summary card above the chart | The big value, change vs previous, reference range chip | Use neutral change colours (see §6 S7) |
| `s7-labs-empty.png` | "No Lab Reports Yet" | Lab Trends empty state | Everything | Nav labels |
| `s4-upload-list.png` | Upload Document (Apollo) | Upload Records, Documents tab | Dropzone, filter chips with counts, list rows, right quick-view drawer | The prescription shown may stay handwritten (handwriting is now supported, flagged as less accurate); add the **Handwritten** option to the document-kind radio; nav labels |
| `s5-review.png` | Upload & Manage Documents (John Doe) | Review screen | The centre (original + zoom) and right (extracted tables) panels, the bottom bar | Remove the left thumbnail column; add amber flagged fields; "Edit Values" → inline editing; add the "Next flagged field" button |
| *Do not use* | Iron Profile multi-line chart | | | Different units on one axis is misleading; one test per chart |

## 6. Screens

### S1 Login / S2 Register
Centered card 400px; logo PRANA with heart-pulse icon; tagline "Your medical history, ready when it matters." Register fields: Full name, Email, DOB, Phone (optional), Password (strength meter, ≥10 chars), Confirm, the required checkbox "I understand this is a prototype and not a medical system." No reference images; generate with §8 prompts.

### S3 Home (`s3-home.png`)
- Greeting "Good evening, {FirstName}" + subtitle; **Upload document** button (top right).
- Banner (dismissible only after a choice): **"Turn on reminders"** with button *Enable notifications* if push isn't set up; "Notifications are blocked in your browser. Allow them in the site settings." if denied.
- 3 stat cards: Documents Uploaded, Confirmed Records, Needs Review (amber if >0, clickable).
- **Medication Schedule** card (today): rows with time label ("Before breakfast · 8:00 AM"), medicine and dose, status chip, and buttons **Taken / Snooze / Skip** on due items. Statuses: Upcoming (grey), **Due now** (amber, emphasised), Taken (green, check), Skipped (grey), Missed (red outline), Snoozed (until 8:15 AM). Footer: "This week: 12 of 14 doses taken" and a link **Edit schedule** (opens S10). Separate small list "As needed" with no buttons. Empty state: "No reminders yet. Confirm a prescription or add a medicine."
- **Lab Insights** card: four key parameters with value, status chip and range; "View all".
- **Quick Insights**: up to 4 rule-based lines (see `07`).
- **Health Overview**: counts (within range / out of range / tests with history).
- **Suggested updates** card (only when pending): "2 suggested updates for your emergency profile" → opens the suggestion list, each with *Add* / *Dismiss*.
- **Emergency readiness** card with a ring (profile, contact, QR, medications).
- The Home page refreshes the schedule every 60 s while visible and on window focus. **No popups, toasts, sounds or banners when a dose becomes due**; the schedule simply updates.

### S4 Upload Records (`s4-upload-list.png`)
Two tabs: **Documents | Timeline**.
- Documents: large dropzone when the list is empty, compact one-line dropzone once documents exist; type radio (Auto-detect / Prescription / Lab report / Handwritten); filter chips with counts; search; list rows with thumbnail, title, upload date, status badge (Processing, Needs review, Confirmed, Failed). Clicking a row: Needs review → the review screen; Confirmed → the right-hand quick-view drawer (as in the image) with an **Open** button.
- **Quality dialog** after choosing a file when the pre-check fails: title "This photo may be hard to read", the issues list (e.g. "Looks blurry", "Too dark", "Part of the page is cut off"), the tips, buttons **Retake**, **Choose another**, **Use anyway**.
- **Handwriting consent dialog** (when "Handwritten" is chosen, or **Try as handwritten** is clicked after a failed printed read): title "Read this handwriting with Google Cloud Vision?"; text "To read handwriting, this photo is sent to Google's Vision service. Printed documents never leave PRANA. Only the photo is sent, and PRANA keeps just the fields you confirm."; required checkbox "I allow this image to be sent"; buttons **Send and read**, **Enter manually instead**, Cancel.
- **Assisted manual entry** (any document; the automatic fallback when handwriting reading fails, is over quota or offline): photo on the left with zoom; on the right a form with the same fields as the review screen, a drug-name autocomplete from the drug list, frequency presets (1-0-0, 1-0-1, 1-1-1, at night, as needed) and **Add medicine**. Message when used as fallback: "We couldn't read the handwriting. Enter it here with the photo beside it."
- Timeline tab: filter chips (All / Prescriptions / Labs), date range; vertical timeline with a date rail; prescription cards show medicine chips; lab cards show up to 3 key values with flag icons; expand for all fields + **View original** (if retained) + **Edit**. No reference image: generate with §8.

### S5 Review (`s5-review.png`, centre + right panels)
Two columns. Left: the original page with zoom in/out/reset, pan, multi-page switcher; field boxes overlaid (amber for flagged). Right: header card (type, date, doctor, clinic: editable) then items. Prescription: one card per medicine (Drug, Dose, Frequency, Duration, Timing) with a confidence dot per field; **flagged inputs: `warning-soft` background and an amber "Check this" badge**; "Did you mean **Metformin**? Accept / Keep mine". Lab: a table (Test, Result, Unit, Reference range, Status) with the same flagging. Top chip "3 fields need your check" and **Next flagged field**. Sticky footer: Discard, Add item manually, **Confirm record** (disabled until required fields are filled). Fields are edited inline (no separate edit mode).

**Handwritten documents on this screen:** a banner "Handwriting reading is less accurate. Please check every field." appears above the fields; **every** field is amber with the "Check this" badge whatever its confidence; drug names always show "Did you mean …?" suggestions when the drug list has a match; **Confirm record** stays disabled until the checkbox "I checked every field against the original" is ticked. The post-confirm reminder dialog adds the line "This came from handwriting. Please check the doses."

### S6 Reminder editor (modal; opened from Home → Edit schedule, and from the post-confirm dialog)
Header "Medication reminders". One card per medicine: name, dose, start and end date (end optional = ongoing), an **Active** toggle, and a list of dose times as editable rows:
`[Before ▾] [Breakfast ▾] (30 min)  → 7:30 AM   [Days: Every day ▾]  [🗑]`
Fields per time: **Relation** (Before / At / After), **Anchor** (Breakfast / Lunch / Dinner / Bedtime / Custom time), **Offset** minutes (0–120, hidden for At and Bedtime), **Custom time** picker (when Custom), **Days** (every day or pick days). The resolved clock time shows beside each row and updates live. **+ Add time** adds a row. **+ Add medicine** for manual entries (name, dose). Footer: Cancel, **Save reminders**. The default suggestion rows come pre-filled (see `07`). A note: "Times follow your meal times, set in Notification settings."

### S7 Lab Trends (`s7-labs.png`, `s7-labs-summary.png`, `s7-labs-empty.png`)
Top: test dropdown (only tests with ≥1 value) and range (3 months / 6 months / 1 year / All). Summary card: latest value (large), unit, date, **change vs previous** with an arrow and neutral wording ("0.4 lower than previous"), reference-range chip: "Within range" (green + check), "Above range" or "Below range" (amber + icon). Chart: Recharts line, reference band shaded, point markers, abnormal points amber with an "H"/"L" label, tooltip with date and value. Right column: Quick insights (rule-based). Below: Recent lab reports table (Date, Report, Key tests, Status, View). Empty state: "No Lab Reports Yet" with **Go to Upload Records**. One test per chart.

### S8 Sharing Links (`s8-sharing.png`)
Tabs **Links | Access history**. Links: table (Label, Records, Created, Expires, Views, Status badge, Revoke), **New share link** (top right) opens a modal wizard: records (grouped by date, checkboxes), expiry (24 hours / 7 days / 30 days), label (optional) → **Create link** → result dialog with the URL, copy button, "This link is shown only once." Revoke uses a confirm dialog. Access history: table (Time IST, Event icon + label, Actor, Details, partial IP, Result), filters, **Export CSV**, 25 per page.

### S9 Emergency QR (`s9-emergency-qr.png`)
Tabs **Profile | Contacts & alerts | QR**; the QR card stays in the right column on desktop on all tabs (Download PNG, Print card).
- **Profile:** Blood group select; Allergies chips; Conditions chips (autocomplete from the guidance list; recognised ones show a "Guidance available" tick; others are allowed as free text); **Headline condition** select (from the recognised conditions; default: the first); Medications (max 8) multi-select from confirmed prescriptions + free text; Notes (200-char counter); **Preview what responders see** (opens a modal rendering S12 with the real data); the **Suggested updates** panel at the top when pending.
- **Contacts & alerts:** contact list (max 2): Name, Relation, Email (required), Phone (for tap-to-call), Telegram chat id; toggle "Notify contacts when the QR is scanned"; **Send test alert** (the email says TEST).
- **QR:** large QR, URL, **Download PNG**, **Print card** (wallet-size front/back preview), **Rotate QR** (danger; confirm dialog "The old QR will stop working immediately"), last scanned, scan count.

### S10 Notification settings (modal from the user menu)
- **Browser notifications:** status (On / Off / Blocked), **Turn on** (asks the browser permission only after this click), **Send test notification**, **Turn off**.
- Toggle "Show medicine names in notifications" (default off; helper: "Off keeps your lock screen private").
- **Meal times:** Breakfast (08:00), Lunch (13:00), Dinner (20:00), Bedtime (22:00); helper "Reminders move with these times."
- Timezone (default Asia/Kolkata).
- Helper for iPhone: "On iPhone, add PRANA to your Home Screen first."

### S11 About
What PRANA is, limitations (see `01` §9), privacy notes, disclaimer, credits.

### S12 Public Emergency Page (`s12-emergency-tabs.png` + `s12-emergency-sheets.png`), mobile-first 390px
**Page body (always visible):**
1. Top row: **Call 108 ambulance** (red `danger`, left) and **Call 112** (`navy`, right).
2. Name line: "Neha K." (first name + surname initial) and "26 · A+ (patient-reported)".
3. **Headline banner** (`danger-soft`, red title in caps): e.g. **EPILEPSY**, with the one-line warning from the guidance library.
4. Summary line: **Allergies:** none known · **Meds:** levetiracetam 500 mg (first 3, then "+N more").
5. Alert status line (green): "Alert sent to 2 contacts at 14:22". Variants: "Contacts were recently notified." (cooldown), "Sending alert…", "We could not alert family" (amber), "No contacts set".
6. Segmented control **Help now | Medical details**.
7. **Help now:** "Look for: …"; two cards **DO** (green ticks) and **DON'T** (red crosses); a red-outlined **CALL 108 IF** card. If the patient has several guided conditions, the headline condition is shown first and the others appear below as collapsible sections ("Also: Diabetes ▸").
8. **Medical details:** a table: Allergies; Medication; Conditions; Blood group ("Patient-reported. Not for transfusion decisions."); Family (name, relation, **Call**); each patient-entered row carries a "Confirmed by patient" badge; footer "Updated 12 Nov 2026 · Entered by patient". If no guidance exists for any condition, Help now shows: "No specific guidance on file. If the person is unresponsive or not breathing normally, call 108 and start CPR if you are trained."
9. Sticky bottom bar: **Call {Contact} ({Relation})** and **Call {second contact}** (or **Call 112** if only one contact).
10. Footer: "Information entered by the patient. Not a medical record."

**There is no location button, map, hospitals list or tracking anywhere on this page.**

**Bottom sheet "Emergency profile opened"** (opens on load over the page; drag handle; dismissible; reopens by tapping the status line). States:
- **A. Alert sent** (green banner "Alert sent to 2 family contacts at 14:22"; text "Family has been told this QR was scanned."; buttons **Call 108 ambulance**, **Call {Father}**; link **View profile**)
- **A0. Sending** (spinner "Alerting family…", same buttons)
- **A1. Recently notified** (neutral banner "Family was notified a few minutes ago."; same buttons)
- **C. Alert failed** (amber banner "We could not alert their family. Please call them directly."; **Call 108 ambulance**, **Call {Father}**, **Call {Mother}**; link **Try sending the alert again**; small print "This can happen with no signal. The profile below still works.")
- **E. No contacts** (amber "No family contacts are set up. Call 108 or 112."; **Call 108 ambulance**, **Call 112**)
Load under 2 s on 4G. No map or location libraries on this page.

### S13 (removed in v4)
The live tracking page no longer exists. The number is kept so that S14 keeps its name.

### S14 Doctor view `/s/:token`
Header "Shared medical records for {FirstName}, {age}", expiry countdown, disclaimer; record cards (read-only); lab charts for the shared tests only; **Print / Save as PDF** with a print stylesheet.

## 7. Components (build once)
`Button`, `Input`, `Select`, `ChipInput`, `Badge`, `Card`, `Modal`, `BottomSheet`, `Tabs`, `Toast` (action feedback only, never for reminders), `Skeleton`, `EmptyState`, `ConfirmDialog`, `StatusBadge`, `ImageViewer`, `FieldWithConfidence`, `QRCard`, `LabChart`, `Timeline`, `DoseRow`, `ReminderEditor`, `HandwritingConsentDialog`, `AssistedEntryForm`, `InsightRow`, `SidebarLayout`, `PublicLayout`.

## 8. Interaction rules
Inline validation on blur; submit disabled while pending; destructive actions use `ConfirmDialog`; keyboard accessible with a visible 2px `primary` focus ring; alt text on images and the QR; all times shown in IST by default using the user's timezone setting.

## 9. Image prompts (only for screens you don't have, or must regenerate)
**Shared preamble:** *High-fidelity UI screen for a web app called PRANA (personal medical records, medication reminders and emergency QR). Clean clinical light theme: white cards on #F8FAFC, teal-blue primary #0E7490, Inter font, 12px rounded cards, subtle shadows, lucide-style line icons. Red only for emergency elements. Sidebar with exactly: Home, Upload Records, Lab Trends, Sharing Links, Emergency QR, About. Realistic Indian placeholder names, no lorem ipsum. Flat front-on view, no device mockup.*
1. **Login (1440×900):** split layout; the card on the left; teal gradient panel with three benefits on the right.
2. **Register (1440×900):** the form fields listed in S2 with a password strength meter.
3. **Upload Records – Documents tab with a PRINTED prescription** (regenerate of your Apollo image): same layout, the right drawer showing a clearly **printed** prescription page (typed text, Tab Metformin 500 mg 1-0-1 x 30 days).
4. **Upload Records – Timeline tab:** the date rail with prescription and lab cards, filter chips.
5. **Review screen with flagged fields:** your s5 centre and right panels, but two fields with amber backgrounds and a "Check this" badge, a "Did you mean Metformin?" suggestion, the chip "3 fields need your check", the "Next flagged field" button.
6. **Reminder editor modal:** a medicine card with 2 dose rows ("Before Breakfast 30 min → 7:30 AM", "After Dinner 30 min → 8:30 PM"), the Days dropdown, "+ Add time", "+ Add medicine", Save reminders.
7. **Notification settings modal:** push status, a toggle, four meal-time inputs, a timezone select.
8. **Quality dialog:** "This photo may be hard to read" with issue bullets and three buttons.
9. **Handwriting consent dialog (1440×900):** the Upload Records page dimmed behind a centred dialog titled "Read this handwriting with Google Cloud Vision?", an explanatory paragraph, a required checkbox, and three buttons (Send and read, Enter manually instead, Cancel).
10. **Doctor view (1024 wide):** per S14.
11. **Emergency sheet "No contacts" state (mobile 390px):** the same style as your sheet images, with an amber banner "No family contacts are set up. Call 108 or 112." and two call buttons.
12. **Home with the Suggested updates card and push banner:** your Home image plus those two elements.
13. **Assisted manual entry (1440×900):** a handwritten prescription photo on the left with zoom controls; on the right a form with two medicine cards (drug autocomplete open showing "Metformin", dose, frequency presets, duration), Add medicine, and Confirm record.
After generating, save into `/spec/reference/` using the names in §5 (`s1-login.png`, `s2-register.png`, etc.).
