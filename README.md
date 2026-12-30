# PRANA - Encrypted Personal Health Timeline & Emergency QR

PRANA is a full-stack personal-health and emergency-response prototype. It organises printed prescription and laboratory records, reviews OCR output, presents laboratory trends and medication reminders, allows selected-record doctor sharing, and provides a public emergency profile through a rotating QR token.

PRANA V2 supports clear printed English prescriptions and laboratory reports only. Handwriting OCR and Google Cloud Vision are not active features.

## 1. Project overview

### Problem and objectives

Medical information is commonly stored across paper reports, clinic documents, photographs and separate applications. PRANA provides one patient-controlled timeline and a separate public emergency view intended for urgent situations.

Implemented objectives:

- Upload and encrypt original JPG, PNG or PDF documents.
- Extract printed text with Tesseract.
- Review, correct and confirm prescription/lab fields.
- Add confirmed records to a medical timeline.
- Calculate lab summaries and trends.
- Schedule medication reminders and browser dose notifications.
- Create expiring, revocable doctor links for selected records.
- Generate an Emergency QR card without placing medical fields in the QR.
- Send email alerts when an Emergency QR is scanned.
- Provide direct `tel:` calls to emergency numbers and configured family contacts.
- Record sensitive application actions in audit history.

### Intended users

- Patients organising personal medical records.
- Family members or responders opening the public emergency page.
- Doctors opening an existing valid shared-record link.
- Project evaluators demonstrating the prototype.

### Overall workflow

1. Register or sign in.
2. Upload a printed prescription or laboratory report.
3. PRANA validates, encrypts and processes the document.
4. Tesseract extracts fields and assigns confidence/verification flags.
5. The patient reviews or manually enters fields.
6. Confirmation writes timeline records or laboratory values.
7. Laboratory values appear in trend charts.
8. Prescription items can create reminder plans.
9. The owner configures emergency information and contacts.
10. The Emergency QR exposes only a high-entropy public token URL.
11. A responder sees only the allowlisted public emergency profile.
12. Selected confirmed records can be shared through an expiring read-only link.

## 2. Technology stack

### Frontend

| Technology | Actual purpose |
|---|---|
| React 19 | Page and component rendering |
| TypeScript 5 | Typed components and API contracts |
| Vite 6 | Development server and production build |
| React Router 7 | Owner routes plus public `/e/:token` and `/s/:token` routes |
| Tailwind CSS 4 | Utility styling |
| Recharts | Laboratory trend charts |
| `qrcode.react` | QR rendering |
| Lucide React | Icons |
| `@fontsource/inter` | Locally bundled Inter typography |

The frontend uses `fetch` with `/api` requests. Vite proxies API requests to the FastAPI server. `VITE_USE_MOCKS=true` enables standalone synthetic preview data; normal integration uses `VITE_USE_MOCKS=false`.

### Backend

| Technology | Actual purpose |
|---|---|
| Python 3 | Backend and OCR implementation |
| FastAPI | REST API and OpenAPI |
| Uvicorn | ASGI server |
| Pydantic 2 | Request/response/settings validation |
| SQLAlchemy 2 | ORM and database operations |
| Alembic | Schema migrations |
| SQLite | Local database |
| PostgreSQL support | Deployment option through SQLAlchemy |
| Argon2 | Password hashing |
| PyJWT | JWT access tokens |
| Cryptography/Fernet | Encrypted document original files |
| Tesseract | Printed text extraction |
| OpenCV | Image preprocessing |
| PyMuPDF | PDF page conversion/counting |
| Pillow | Image decoding and normalisation |
| NumPy | Image processing arrays |
| RapidFuzz | Drug-name matching |
| `qrcode` | Backend QR support |
| `pywebpush` | Browser medication notifications |
| SMTP | Registration OTP and emergency alerts |
| pytest | Backend tests |
| Ruff | Python lint |

The V2 active integrations are SMTP email, optional Web Push and QR generation. Twilio SMS, Telegram and Google Cloud Vision are not active V2 integrations.

## 3. Architecture

```mermaid
flowchart LR
    Patient[Patient browser] -->|HTTP JSON or multipart| Vite[Vite or production static host]
    Vite -->|API proxy| API[FastAPI]
    API --> Auth[JWT auth and permissions]
    API --> Docs[Document service]
    Docs --> OCR[Tesseract and OpenCV]
    Docs --> Store[(Fernet document store)]
    API --> DB[(SQLite or PostgreSQL)]
    API --> SMTP[SMTP email]
    API --> Push[Web Push scheduler]
    API --> QR[QR token and public views]
    Responder[Responder] -->|Scan public URL| QR
    Doctor[Doctor] -->|Secret share link| API
```

### Request flow

React calls an API helper. The FastAPI route validates input and resolves the authenticated owner or public token. A service performs the business operation through SQLAlchemy. Pydantic models shape responses and React updates loading, data or error state.

### Document upload, OCR and confirmation

1. The client sends a JPG, PNG or PDF up to 10 MB.
2. FastAPI validates the bytes and maximum PDF page count.
3. Image/PDF metadata is normalised.
4. Clean original bytes are Fernet-encrypted and written below `backend/data/uploads/<user>/<uuid>.bin`.
5. A document row records owner, filename, MIME type, size, page count and storage path.
6. Tesseract extracts text using the printed-document pipeline.
7. Prescription or laboratory parsing creates whitelisted fields.
8. Confidence and flagged-field metadata are attached.
9. The review page allows manual correction.
10. Confirmation creates timeline records and lab values.
11. Prescription confirmation can provide medication reminder defaults.

### Reminder flow

Reminder plans store source record, drug/dose, date range and active time slots. Dose logs represent scheduled events. The scheduler claims due logs and sends Web Push when subscriptions exist.

### Doctor-sharing flow

The owner selects confirmed records and an expiry. The backend stores a hash of a random token plus selected record IDs. `/s/:token` validates expiry and revocation and returns selected data only.

### Emergency QR flow

The owner generates a random token. The QR contains the public URL only. The backend hashes the token for lookup and has a separate encrypted form for owner re-download. Public lookup returns a privacy allowlist, never email, document IDs or full medical history.

## 4. Frontend structure

```text
frontend/src/
  App.tsx                  Routes and protected-route wrappers
  api/client.ts            Fetch wrapper, token refresh and API methods
  api/types.ts             Frontend API TypeScript types
  api/mockData.ts          Standalone synthetic demo data
  components/
    emergency/             QR cards and wallet print modal
    reminders/             Medication reminder UI
    review/                OCR review support
    ui/                    Shared controls, cards and dialogs
  layout/                  Authenticated and public layouts
  lib/                     Authentication, theme and formatting
  pages/
    auth/                  Login and registration
    emergency/             Emergency profile, contacts and QR
    home/                  Dashboard
    labs/                  Laboratory summaries and trends
    public/                Welcome, emergency and share pages
    records/               Upload, document list and timeline
    review/                Document OCR review
    sharing/               Doctor-link management
  styles/index.css         Tailwind and print CSS
```

Authentication and settings are held in `AuthProvider`. Each page normally owns loading and visible data state. Initial loads use skeletons; API errors are shown as toast/error states rather than silently leaving an infinite Loading state.

## 5. Backend structure

```text
backend/app/
  main.py                 FastAPI app, middleware and route registration
  config.py               Environment settings
  db.py                   SQLAlchemy engine/session
  models/                 Database entities
  schemas/                Pydantic API contracts
  routers/                HTTP endpoints
  services/               Business logic
  security.py             Password/JWT/token helpers
  ocr/                    Tesseract preprocessing and parsers
  notifiers/              Email notification implementation
  data/                   Drug/lab dictionaries and guidance
backend/tests/            Pytest suite
backend/alembic/versions/ Database migrations
backend/scripts/          Demo seed and synthetic tools
```

Main router areas are authentication, settings, push, documents, timeline records, labs, dashboard, reminders, emergency, public views, sharing and audit.

FastAPI validates request bodies and query parameters. Services enforce ownership and public-token constraints. Upload/read operations are size bounded and document file access is restricted to the owner.

## 6. OCR implementation

V2 accepts only printed English prescriptions and laboratory reports.

1. **Upload:** JPG, PNG or PDF, 10 MB maximum.
2. **PDF limit:** 10 pages maximum.
3. **Precheck:** Quality checks identify blur, darkness, glare, size and skew issues.
4. **Preprocessing:** Image orientation and normalization occur before Tesseract.
5. **Text extraction:** Tesseract produces page text and word data.
6. **Classification:** Requested document type or parser output identifies prescription/lab/unknown.
7. **Prescription parsing:** Drug name, strength, frequency, duration and timing.
8. **Laboratory parsing:** Test name, value, unit and reference range.
9. **Confidence:** Field confidence and review flags remain in the review response.
10. **Manual correction:** Review fields can be edited.
11. **Confirmation:** Whitelist-only fields become timeline/lab records.
12. **Timeline:** Confirmed records appear in timeline and lab trend views.

The handwritten OCR adapter, consent UI and Cloud Vision dependency are not active V2 functionality. Existing database fields may remain for compatibility, but they do not enable the feature.

## 7. Database

```mermaid
erDiagram
    USERS ||--o| USER_SETTINGS : has
    USERS ||--o{ DOCUMENTS : owns
    DOCUMENTS ||--o{ RECORDS : produces
    RECORDS ||--o{ LAB_VALUES : contains
    USERS ||--o{ REMINDER_PLANS : creates
    REMINDER_PLANS ||--o{ REMINDER_TIMES : has
    REMINDER_PLANS ||--o{ DOSE_LOGS : schedules
    USERS ||--o| EMERGENCY_PROFILES : has
    USERS ||--o{ EMERGENCY_CONTACTS : configures
    USERS ||--o{ QR_TOKENS : owns
    USERS ||--o{ SHARE_LINKS : creates
    USERS ||--o{ AUDIT_LOGS : receives
```

Major models:

- `users`: account identity and password hash.
- `user_settings`: timezone, meal times and presentation preferences.
- `documents`: filename, MIME type, status, OCR method and encrypted storage path.
- `records`: confirmed prescription/laboratory timeline entries.
- `lab_values`: individual measurements, reference values and flags.
- `reminder_plans`: medication and source record.
- `reminder_times`: meal/time schedule.
- `dose_logs`: scheduled/recorded dose status.
- `emergency_profiles`: blood group, allergies, conditions and critical medication.
- `emergency_contacts`: family name, relation, email and phone.
- `qr_tokens`: active/rotated public token state.
- `share_links`: share token hash, record IDs and expiry/revoke state.
- `audit_logs`: owner/public actions and results.
- `push_subscriptions`: browser notification endpoints.

Local SQLite and deployable PostgreSQL are supported through SQLAlchemy. Tables use UUID-style primary keys and timezone-aware timestamps.

## 8. Security and privacy

- Passwords are Argon2 hashes, not plaintext.
- Protected APIs require a short-lived JWT bearer access token.
- Refresh sessions use an HttpOnly cookie.
- Logout clears the session.
- Document and timeline reads require owner matching.
- Original uploaded document bytes are Fernet-encrypted at rest.
- The structured database is not claimed as fully encrypted; extracted fields are normal database values.
- QR URLs contain only opaque random tokens.
- Public QR responses use a fixed allowlist.
- Doctor links store token hashes and enforce expiry/revocation.
- Doctor shared pages expose selected confirmed records only.
- Sharing and emergency access write audit entries where implemented.
- Emergency call controls use `tel:` links and do not require Twilio.
- Email alert messages are sent through SMTP and do not include location data.
- Security headers and redacting log filters are enabled in FastAPI.

## 9. Feature implementation

### Registration and login

Email OTP verification is used for registration. The backend may also accept a testing verification token in the test environment.

### Medical documents

The documents page has an upload dropzone, document filters and a quick-view drawer. A failed or unreadable document provides manual-entry and another-upload/retake actions where available.

### Timeline

Confirmed prescription and laboratory records appear in the timeline. Records can be filtered and opened for review or deletion.

### Laboratory trends

Lab summaries come from `lab_values`; Recharts renders date/value series and reference bands/ranges where available.

### Reminders

Prescription confirmation offers reminder defaults. The reminder editor stores meal anchors and allows taken/skipped/snooze actions.

### Emergency profile and card

The Emergency page manages profile, contacts and QR state. The wallet card is separate from the public QR feature and prints a front/back layout. It contains no PRN or patient-ID field.

### Doctor sharing

The owner chooses confirmed records and expiry. The public link is read-only and has no print/save button in V2.

### Audit

Document, share, emergency and authentication actions are available through the audit API/page where the service records them.

## 10. Installation and setup

### Prerequisites

- Python 3.12 or compatible supported Python.
- Node.js and npm.
- Tesseract executable available on `PATH`, or `TESSERACT_CMD` configured.
- A generated Fernet key for document encryption.

### Backend

```powershell
cd backend
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m alembic upgrade head
python scripts/seed_demo.py
python -m uvicorn app.main:app --reload --port 8000
```

API docs: `http://localhost:8000/docs`

### Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Frontend: `http://localhost:5173`

### Environment names

Important settings in `backend/.env.example` include:

- `ENVIRONMENT`
- `DATABASE_URL`
- `JWT_SECRET`
- `FILE_ENCRYPTION_KEY`
- `FRONTEND_ORIGIN`
- `PUBLIC_BASE_URL`
- `COOKIE_SECURE`
- `TESSERACT_CMD`
- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USER`
- `SMTP_PASSWORD`
- `SMTP_FROM`
- `SMTP_USE_TLS`
- `SMTP_USE_SSL`
- `SMTP_TIMEOUT_SECONDS`
- `VAPID_PUBLIC_KEY`
- `VAPID_PRIVATE_KEY`
- `VAPID_SUBJECT`

Generate a local Fernet key:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Never commit `.env`, `prana.db`, uploaded documents or credentials.

## 11. Testing

```powershell
cd backend
python -m pytest -q
python -m ruff check app tests
python -m alembic current

cd ../frontend
npm run lint
npm run build
```

The package has no separate frontend Jest/Vitest script. Frontend validation uses TypeScript and Vite build output plus browser smoke tests.

## 12. Demo and presentation guide

### Rohan Verma

The existing synthetic demo account is:

- Name: Rohan Verma
- Email: `demo.rohan@example.com`

The login password is intentionally not duplicated in this public README. It remains in the existing seed/login configuration for authorised project presentation use.

Rohan's seeded data includes:

- Diabetes and hypertension emergency profile.
- Blood group O+ and synthetic allergy/medication information.
- Two emergency contacts.
- An active Emergency QR.
- Confirmed prescription/laboratory records.
- Laboratory trend values.
- One medication reminder plan and dose logs.
- Emergency suggestions.
- Audit entries.

Do not run the seed with `--reset` for normal presentation preparation; it can delete/recreate only configured synthetic accounts.

### Suggested demo sequence

1. Sign in as Rohan.
2. Open Dashboard.
3. Open Records and demonstrate timeline/document list.
4. Open Labs and show trend charts.
5. Open Reminders and show dose scheduling.
6. Open Emergency profile and contacts.
7. Open QR and print the wallet card.
8. Open a public emergency link.
9. Create a doctor link for selected records.
10. Open the public share page and confirm it is read-only with no print option.
11. Open Audit and explain the activity history.

## 13. Team and project module division

The existing project specifications define four implementation areas:

- Documents and OCR: OCR package, document API, review and synthetic document tooling.
- Authentication/data foundation: models, migrations, auth and API foundations.
- Timeline, labs and sharing: record/lab APIs and patient sharing UI.
- Reminders, dashboard and emergency: reminders, push, home and emergency UI.

The repository documents module responsibilities but not a verified real-world personal contribution list. Individual team-member names and percentages should therefore be confirmed from the official project report or GitHub contributor view rather than invented.

## 14. Limitations and future scope

Current limitations:

- Only clear printed English documents are supported.
- OCR confidence may require manual verification.
- Handwriting OCR and Google Cloud Vision are removed.
- Twilio SMS and Telegram are removed.
- SMTP, VAPID and real push delivery require external configuration.
- A document database row can remain when an original encrypted file is genuinely missing.
- Missing original files are reported, not replaced or regenerated.
- PRANA is a prototype and is not certified for regulated medical use.

Possible future improvements:

- Medically reviewed OCR validation datasets.
- Optional supported handwriting engine.
- Native mobile applications.
- Signed/offline emergency cards.
- Managed document storage.
- Production PostgreSQL and key management.
- Additional notification providers.
- Clinician accounts and stronger role-based access.
