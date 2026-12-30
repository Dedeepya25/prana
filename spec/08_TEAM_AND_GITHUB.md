# 08: Team, GitHub Workflow, and Antigravity Prompts

## 1. Roles (vertical slices to avoid hand-offs)
| Member | Owns | Folders (only edit these) |
|---|---|---|
| **A: Documents & OCR** | OCR pipeline, quality pre-check, whitelist parsing, **handwriting via Google Cloud Vision, assisted manual entry (backend and screen)**, evaluation harness, drug/lab dictionaries, synthetic documents, documents API and confirm logic, **Review screen** | `backend/app/ocr/**`, `backend/app/routers/documents.py`, `backend/app/services/documents*`, `backend/data/drugs.csv`, `backend/data/lab_tests.csv`, `backend/scripts/make_synthetic_docs.py`, `frontend/src/pages/review/**`, `frontend/src/components/review/**` |
| **B: Platform & Emergency backend (also the integrator)** | Repo skeleton, `config`, database models **and all migrations**, auth, audit, tokens, emergency profile/contacts/QR/public endpoints, alerts and notifiers, suggestions service, guidance API, sharing API, rate limiting, security tests, CI check script | `backend/app/{main,config,db,deps,security}.py`, `backend/app/models/**`, `backend/alembic/**`, `backend/app/routers/{auth,emergency,public,sharing,audit,guidance}.py`, `backend/app/services/{auth,emergency,alerts,sharing,audit,suggestions}*`, `backend/app/notifiers/**`, `backend/tests/**` (own tests) |
| **C: App shell, Records, Labs, Sharing UI** | Frontend foundation (Vite, Tailwind tokens, layout, shared components, API client, auth pages), Upload Records (Documents list + Timeline), Lab Trends, Sharing Links (Links + Access history), About; backend for records, labs, home summary, insights | `frontend/src/{components/ui,layout,api,lib,styles}/**`, `frontend/src/pages/{auth,records,labs,sharing,about}/**`, `backend/app/routers/{records,labs,home}.py`, `backend/app/services/{records,labs,insights}*` |
| **D: Reminders, Home, Emergency UI** | Reminders and Web Push (backend scheduler, API, service worker), Home page, Emergency QR settings (3 tabs), public emergency page and bottom sheets, doctor view, notification settings, seed script, report | `backend/app/routers/{reminders,push,settings}.py`, `backend/app/services/{reminders,push,scheduler}*`, `frontend/public/sw.js`, `frontend/src/pages/{home,emergency,public}/**`, `frontend/src/components/{reminders,emergency}/**`, `backend/scripts/seed.py` |

**Shared files** (edit only through a PR that the owner reviews): `package.json`, `requirements.txt`, `tailwind.config.js`, router registration (`frontend/src/App.tsx`, `backend/app/main.py`), `.env.example`, anything under `/spec`. Frontend shared components are owned by C; D and A **use** them and ask C for changes. **Only B writes migrations**; if you need a schema change, open a GitHub issue labelled `schema-change`. Since all tables are in `03`, B creates them all up front.

## 2. GitHub setup (Day 1, by B, 30 minutes)
1. Create one repo (private) and add everyone as collaborators. Branch `main` is protected: PR required, 1 approval, no direct pushes.
2. Folders: `spec/` (these files + `reference/` images), `backend/`, `frontend/`, `docs/` (OpenAPI), `scripts/`. Add `.gitignore` (venv, node_modules, `.env`, `data/uploads`, `samples_private`, `*.db`, `__pycache__`) and `.env.example`.
3. `CODEOWNERS` so reviews route automatically:
```
/backend/app/ocr/ @member-a
/backend/app/routers/documents.py @member-a
/frontend/src/pages/review/ @member-a
/backend/ @member-b
/backend/app/routers/records.py @member-c
/backend/app/routers/labs.py @member-c
/frontend/src/components/ui/ @member-c
/frontend/src/pages/records/ @member-c
/frontend/src/pages/labs/ @member-c
/frontend/src/pages/sharing/ @member-c
/backend/app/routers/reminders.py @member-d
/frontend/src/pages/emergency/ @member-d
/frontend/src/pages/home/ @member-d
/spec/ @member-b
```
4. A pull request template: *What changed · Which spec section · How I tested · Screenshots (UI) · What I did NOT do · Files outside my folder (should be none).*
5. `scripts/check.sh` (B writes): backend `pytest`, `ruff`; frontend `npm run build` and `npm run lint`. **A PR must pass `check.sh`** before review.
6. Labels: `schema-change`, `contract-change`, `blocked`, `bug`.

## 3. Branching and merging
- Branches: `feat/<member>-<module>` (e.g. `feat/c-lab-trends`). One module per branch; keep them small (merge within 1 day).
- Commits: `feat(labs): ...`, `fix(ocr): ...`. Squash-merge into `main`.
- **Rebase on `main` every morning** (`git fetch && git rebase origin/main`). Never force-push `main`.
- Each PR is reviewed by someone **other than the author**; reviewers run it and check against the spec and the reference image, not just the diff.
- Contract changes (`04_API.md` shapes) need a `contract-change` issue first, agreed by all affected members, then the spec updated in the same PR as the code.
- **Integration days: Day 5 and Day 8.** B merges everything to `main`, runs the app end to end, and files bugs per owner. Day 9 is bug fixing only. Day 10 is rehearsal.

## 4. How the four of you use Antigravity at the same time
- Each member clones the repo and opens it in their own Antigravity workspace on their own branch.
- Each adds a **personal rule** at the top of the workspace rules: *"I am Member X. I may only edit these folders: [list from §1]. If a task needs changes elsewhere, stop and tell me instead of editing."*
- **Contract-first so nobody waits:**
  1. **Day 1–2, B:** create every route as a stub with Pydantic request/response models exactly as in `04_API.md`, returning example data, and commit `docs/openapi.json` (export from `/openapi.json`).
  2. **C and D:** until the real endpoints exist, run a mock server from the file: `npx @stoplight/prism-cli mock docs/openapi.json -p 4010` and point the Vite proxy at it. Switch the proxy to the real backend as each endpoint lands.
  3. Generate the frontend types: `npx openapi-typescript docs/openapi.json -o frontend/src/api/types.ts` (C does this once and re-runs after contract changes).
- A member's module is "done" only when: it runs, its tests pass, it matches the reference image/spec, `check.sh` passes, a teammate reviewed the PR.

## 5. Timeline (10 days; adjust if you start mid-week)
| Day | A | B | C | D |
|---|---|---|---|---|
| 1 | Install Tesseract; evaluation harness; start truth files; **handwriting feasibility test (`05` §10.7)** | Repo, CODEOWNERS, config, all models + migration, auth | Vite + Tailwind tokens, layout, nav, shared components | Reference images saved/regenerated; settings + meal-times model usage; `sw.js` skeleton |
| 2 | Preprocessing + quality pre-check | Route stubs + `openapi.json` committed; audit service; tokens | Login/Register, API client, types | Reminder logic (default slot derivation, pure functions + tests) |
| 3 | OCR engine + classification | Emergency profile/contacts/QR API | Upload Records: Documents tab | Reminders API + scheduler |
| 4 | Prescription parsing + whitelist | Public emergency + alerts + email notifier | Timeline tab | Web Push (subscribe, send, test) |
| 5 | Lab parsing; handwriting module | Cooldown and retry-alert tests; audit polish | Lab Trends | Home page (schedule, banners) |
| **5 end** | **Integration day 1** | | | |
| 6 | Confidence/flagging; wire to documents API | Suggestions + guidance API + sharing API | Sharing Links (+ Access history) | Emergency QR settings (3 tabs) |
| 7 | Review screen + assisted manual entry + handwriting consent dialog | Rate limiting, headers, security tests | Records/labs/insights API; Home summary | Public emergency page + sheets |
| 8 | Tune on real samples | Fixes, deployment config | Polish to reference images | Doctor view, seed, phone test |
| **8 end** | **Integration day 2** | | | |
| 9 | Final accuracy numbers | Final security checklist | Responsive pass, empty/error states | Report, slides, demo script |
| 10 | Rehearse, backup demo video | Rehearse | Rehearse | Rehearse |

## 6. Ready-to-paste Antigravity prompts
Start every conversation with: *"Read /spec/00_START_HERE.md and [files]. I am Member X; I may only edit [folders]. Produce a plan only (files in order, questions); do not write code until I approve."* After approving, paste the build prompt. After the build: *"Run the tests and the app, show me the evidence, and list what you did NOT do."*

### Member B
1. **Foundation:** *"Read 03 and 04. Create the FastAPI project, config from .env, SQLAlchemy models for every table in 03, one Alembic migration, argon2 auth with the refresh-token rotation described, the shared current-user dependency that always filters by user_id, and the audit service. Then pytest for access rules 1, 2, 13, 14. No other features."*
2. **Stubs and contract:** *"Create every route in 04 as a stub returning the example JSON from 04 with Pydantic models matching it exactly. Export `docs/openapi.json`. Don't implement logic yet."*
3. **Emergency:** *"Implement emergency profile, contacts, QR (token hash plus Fernet-encrypted token, re-download, rotate) and the public emergency endpoints per 03/04. Fixed Pydantic model for the public response. Write tests for access rules 3, 4, 5, 9, 10, 11."*
4. **Alerts:** *"Implement the notifier interface, the SMTP email notifier (the exact email text in 01 §6, no location of any kind), the 10-minute cooldown, and the scan and retry-alert endpoints per 04. Tests for rules 9 and 10."*
5. **Suggestions and guidance:** *"Implement suggestions per 07 section D and the guidance endpoints, loading `first_aid_guidance.json` and honouring `reviewed` and `SHOW_UNREVIEWED_GUIDANCE`."*
6. **Sharing and audit:** *"Implement sharing per 04 with scope/expiry/revoke enforcement, the audit listing and CSV export with CSV-injection escaping. Tests for rules 6, 7, 8."*

### Member A
1. **Eval first:** *"Read 05. Build only the evaluation harness (`app/ocr/eval`) and the CLI skeleton. Use the samples folder and truth.json format described. No OCR logic yet."*
2. **Pipeline:** *"Implement input handling, the quality pre-check, preprocessing and the OCR engine per 05 sections 2.1–2.3, with switchable steps. Run the eval with variants noprep/basic/full and show me the table."*
3. **Parsing:** *"Implement classification and prescription parsing per 05 2.4–2.5 with the whitelist of fields only. Unit tests with positive and negative cases for every regex."*
4. **Labs and confidence:** *"Implement lab parsing, sanity ranges, and the confidence/flagging rules per 05 2.6 and 3. Report the silent error rate."*
5. **API:** *"Implement the Documents endpoints in 04 (precheck, upload, get result, confirm, retry, original delete) using the OCR package, with encrypted storage per 03. Confirm must return `reminder_defaults` using the pure function from Member D's module; if it isn't merged yet, stub it and tell me."*
6. **Review screen:** *"Build the Review screen per 02 S5 and `reference/s5-review.png` using the shared components from `components/ui`, with the real API. Include flagged-field highlighting, Next flagged field, the image overlay boxes and the confirm validation."*

7. **Handwriting and assisted entry:** *"Read 05 section 10. First write a small script that sends 10 sample images to Google Cloud Vision `document_text_detection` and prints the text with confidences, so we can judge feasibility. Stop and show me the results. After I approve, implement the handwriting module, the consent checks, the flag-everything rule and the daily limit, the `POST /documents` handwriting parameters and `POST /documents/{id}/manual` per 04, and the consent dialog and assisted manual entry screens per 02 S4 and S5. Never store the raw Vision response."*

### Member C
1. **Foundation:** *"Read 02. Set up Vite + React + Tailwind with the exact tokens, self-hosted Inter, the sidebar and mobile tab bar with exactly the six labels, routing for all routes, and the shared components list in 02 §7 (only the ones from ui/). A typed API client from `docs/openapi.json` with the refresh-once-on-401 behaviour. No pages yet beyond placeholders."*
2. **Auth pages:** *"Build Login and Register per 02 S1/S2 and the reference images, using the real or Prism-mocked API; the access token stays in memory only."*
3. **Upload Records:** *"Build the Documents tab per 02 S4 and `reference/s4-upload-list.png`, including the quality dialog and the status badges, then the Timeline tab. Real API or Prism."*
4. **Lab Trends:** *"Build Lab Trends per 02 S7 and the three reference images: one test per chart, reference band, neutral change wording, empty state."*
5. **Backend for C:** *"Implement records, labs, home summary and insights endpoints per 04, with the insight rules in 07 section C as pure functions with unit tests for each rule. Only confirmed data."*
6. **Sharing UI:** *"Build Sharing Links per 02 S8 with the Links and Access history tabs, the create modal and the show-once result dialog."*

### Member D
1. **Reminder logic:** *"Read 07 section A. Implement the pure functions that derive default dose times from a parsed frequency/timing and resolve times from meal anchors, with unit tests covering every row of the table. Then the models' usage and the reminders API in 04."*
2. **Scheduler and push:** *"Implement the APScheduler job (dose generation, missed marking, push sending with the conditional-update guard) and Web Push per 07 section B: VAPID, subscribe/unsubscribe/test, service worker. Verify with a real browser subscription on localhost."*
3. **Home:** *"Build Home per 02 S3 and `reference/s3-home.png` with the real schedule card (Taken/Snooze/Skip, refetch every 60 s), the push banner, suggested-updates card, and the Reminder editor modal (02 S6). No popups or toasts for due doses."*
4. **Emergency settings:** *"Build Emergency QR with three tabs per 02 S9, including the preview modal, headline condition, guided-condition ticks, suggestions panel, QR download/print/rotate."*
5. **Public page:** *"Build `/e/:token` per 02 S12 and both emergency reference images, including the bottom-sheet states (sending, sent, recently notified, failed with retry, no contacts), the Help now / Medical details tabs and the scan call. No location, map or hospitals features."*
6. **Doctor view and seed:** *"Build `/s/:token` per 02 S14, then the seed script per 06 and 07 G."*

## 7. Review checklist (use for every PR)
- [ ] It runs on a clean checkout (`check.sh` passes).
- [ ] It matches the spec section and the reference image at 1440px and 390px.
- [ ] Navigation labels are exactly the six.
- [ ] No extra features, libraries or files outside the author's folders.
- [ ] Tests exist for the access rules and edge cases in its area.
- [ ] No secrets, real patient data or tokens in logs. No GPS/location code. No external API calls except Google Cloud Vision for consented handwriting.
- [ ] Empty, loading and error states exist.
- [ ] The PR says what was NOT done.

## 8. Common problems and fixes
- **Merge conflicts in shared files:** make the smallest possible edit, and merge those PRs first.
- **Agent edits other people's folders:** revert the file, restate the personal rule, and ask it to describe the change needed instead.
- **Agent invents API fields:** point it to `docs/openapi.json` and `04_API.md`; contract changes go through an issue.
- **Frontend blocked by backend:** use Prism with `docs/openapi.json`.
- **Works on one laptop but not another:** pin versions, document setup in `README.md`, and use `.env.example`.
- **Cloud Vision cost or quota surprises:** keep `HANDWRITING_DAILY_LIMIT` low, set a billing budget alert, cache eval responses locally (de-identified samples only), and switch `ENABLE_HANDWRITING=false` to fall back to manual entry.
