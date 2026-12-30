# 06: Mock Data, Repo Layout, Build Plan, Demo

## 1. Repo layout
```
prana/
  spec/                      # these files + reference/*.png
  backend/
    app/
      main.py, config.py, deps.py, security.py
      models/ (SQLAlchemy), schemas/ (Pydantic), routers/, services/
      services/: auth, documents, records, labs, emergency, alerts, sharing, audit, storage
      notifiers/: base.py, email_smtp.py, telegram.py, twilio_sms.py
      ocr/ (see 05_OCR.md; includes handwriting.py) + eval/
    alembic/
    data/ (drugs.csv, lab_tests.csv, first_aid_guidance.json, drug_condition_hints.csv, common_passwords.txt)
    scripts/ (seed.py, make_synthetic_docs.py, reset_demo.py)
    tests/
    requirements.txt, .env.example
  frontend/
    src/ (pages/, components/, api/, hooks/, lib/, styles/)
    package.json, tailwind.config.js, vite.config.js
  samples_private/           # git-ignored real samples
  samples_synthetic/         # generated
  README.md                  # run instructions (how to run in 5 commands)
```

## 2. Environment variables (`.env.example`)
`DATABASE_URL`, `JWT_SECRET`, `FILE_ENCRYPTION_KEY`, `FRONTEND_ORIGIN`, `PUBLIC_BASE_URL` (the URL encoded in QR codes, must be reachable from a phone), `TESSERACT_CMD`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `TELEGRAM_BOT_TOKEN` (optional), `ENABLE_TWILIO_SMS=false`, `TWILIO_*`, `TWILIO_VERIFIED_NUMBERS`, `ALERT_COOLDOWN_MINUTES=10`, `FLAG_THRESHOLD=0.80`, `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`, `SHOW_UNREVIEWED_GUIDANCE=true` (demo only), `DEBUG_OCR=false`, `ENABLE_HANDWRITING=true`, `HANDWRITING_DAILY_LIMIT=20`, `GOOGLE_APPLICATION_CREDENTIALS` (path to the service-account JSON, never committed).

## 3. Seed data (`scripts/seed.py`, idempotent, `--reset` option)
All synthetic. Prefix emails with `demo.`; use fake phone numbers like `+91 90000 00001`; use your own email addresses for contacts so the alerts really arrive in the demo.

**User 1: Rohan Verma** (`demo.rohan@example.com`, password `Demo@Prana2026!`, DOB 1992-03-14)
- Emergency profile: blood group O+, allergies: Penicillin, Peanuts; conditions: Type 2 Diabetes, Hypertension; critical medications: Metformin 500 mg, Telmisartan 40 mg; notes "Check blood sugar first".
- Contacts: Meera Verma (Mother) email = a team inbox; Arjun Verma (Brother) email = another team inbox.
- QR: active (print the URL and PNG into `scripts/out/demo_qr.png` on seed so you have it).
- 6 confirmed prescription documents over 12 months (1 item each to 4 items) and 5 lab reports (confirmed).
- Lab series (dates spaced about 2–3 months apart):
  - HbA1c %: 8.1, 7.8, 7.4, 7.1, 6.8 (ref 4.0–5.6) → the downward trend as the story.
  - Haemoglobin g/dL: 12.9, 13.4, 13.1, 13.8, 14.0 (ref 13.0–17.0, the first two low).
  - Fasting glucose mg/dL: 156, 148, 139, 128, 121 (ref 70–100).
  - LDL mg/dL: 142, 131, 118, 109, 98 (ref <100).
  - Creatinine mg/dL: 0.9, 0.9, 1.0, 0.9, 1.0 (ref 0.7–1.3).
- 1 document in `needs_review` with 3 flagged fields (for the live review demo).
- 1 **handwritten** prescription already read and confirmed (`ocr_method=cloud_vision`, `is_handwritten=true`), so the timeline shows the handwritten badge even if the API is unavailable on demo day.
- A few share links: 1 active, 1 expired, 1 revoked; ~15 audit rows covering all event types.

**User 2: Neha Kulkarni** (`demo.neha@example.com`): the epilepsy emergency demo (see `07` section G). **User 3: Ananya Rao** (`demo.ananya@example.com`): an empty account for testing empty states and the cross-account 404 tests. Rohan also gets 3 reminder plans and 7 days of dose logs (about 85% taken) and 2 pending emergency suggestions.

## 4. Synthetic documents (`scripts/make_synthetic_docs.py`)
Purpose: create unlimited test inputs **with known correct answers** for the OCR evaluation.
- Generate with ReportLab or Pillow HTML→image: 3+ prescription templates (clinic header, patient block, numbered Tab/Cap lines with dose and frequency, advice, doctor name and reg. no.) and 3+ lab-report templates (a table with test/result/unit/reference/flag; one with a coloured header; one two-column).
- Randomise: names, dates, 1–6 medicines from `drugs.csv`, 4–15 lab tests with plausible values and ranges.
- Write `<name>.truth.json` next to each output.
- Degrade copies to simulate phone photos: random rotation ±8°, perspective skew, gaussian blur, brightness gradient/shadow, JPEG compression 40–80, gaussian noise, a slight crease line. Produce 3 degradation levels (`clean`, `mild`, `hard`).
- Generate 60 docs (30 prescription, 30 lab) × 3 levels. Fonts: use 3–4 different open fonts (e.g., Noto Sans, Roboto, Liberation Serif, DejaVu Sans) so OCR isn't tuned to one font.
- Use the synthetic set for regression testing and quick iteration; use the **real samples as the final judge**.
- **Handwriting cannot be generated synthetically in a useful way.** For `samples_handwritten/` use real handwritten prescriptions (or ones your team writes by hand in a few different styles), de-identified.

## 5. Tests and checks before demo
- Backend: pytest for every row of the "Access rules" table in `03`, OCR unit tests for each regex with positive and negative cases, and an end-to-end test (upload synthetic → review → confirm → appears in timeline and labs).
- Frontend: smoke test every route at 1440px and 390px; check the empty, loading and error state of each screen.
- Security checklist: tokens never in logs; no medical data in URLs; no secrets in the repo (`git log -p | grep -i secret`); the Referrer-Policy header is present; the public emergency response keys exactly equal the allowed set; rate limits actually trigger.
- Emergency flow on a **real phone** over HTTPS (tunnel): scan → page loads <2 s → the alert email arrives (no location in it) → Help now / Medical details and call buttons work → audit rows visible.
- Handwriting: run the feasibility test (`05` §10.7), then the handwritten eval set; also test the fallbacks by switching `ENABLE_HANDWRITING=false` and by disconnecting the internet.
- Offline plan: if the venue Wi-Fi fails, show a pre-recorded screen capture of the scan flow and run everything else locally.

## 6. Build order and ownership
See `08_TEAM_AND_GITHUB.md` (sections 1 and 5) for who owns what and the day-by-day plan.

## 7. Demo script (5 minutes)
1. Log in as Rohan; show the dashboard and the timeline (the story: diabetes improving).
2. Lab trends: pick HbA1c; show the downward line with the reference band.
3. Upload a **new** printed prescription photo (a tilted phone photo) → the review screen → show a flagged field and the "Did you mean…" correction → confirm → it appears on the timeline. Then upload a **handwritten** prescription: tick the consent, show every field amber with the banner, tick "I checked every field", confirm, and accept the reminder setup.
4. Emergency QR: show the profile preview and the printed QR.
5. On a phone: scan the QR → the emergency page with Help now and Medical details → tap a call button. Meanwhile, on the laptop or a second phone: the family email arrives.
6. Back in the app: Sharing Links → Access history shows the emergency view and the scan alert.
6b. Reminders: on Home, show today's schedule; enable notifications and trigger a due dose (set a time 1 minute ahead) to show the Web Push arriving on the phone or laptop.
7. Create a doctor share link with 2 records → open it in a private window → revoke it → refresh to show it's dead.
8. Close with the limitations slide and the future work.

## 8. Report: what to include
Problem; architecture diagram; the security model (tiers, token hashing, audit); the OCR pipeline with **real measured accuracy tables** (before/after preprocessing, silent error rate); limitations; future work (break-glass access, signed offline QR, a second or on-device handwriting engine, a native app that could share the patient's own location, ABDM). State plainly that GPS was left out on purpose and why (a website cannot track an unconscious patient's phone; the ambulance handles routing), and report the real handwriting accuracy numbers.
