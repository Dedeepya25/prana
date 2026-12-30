# PRANA: Start Here (v4)

Put these files in `/spec` in the repo. Every Antigravity conversation starts with: **"Read /spec/00_START_HERE.md and the file(s) relevant to this task. Do nothing else until I approve your plan."**

## Files
| File | Contains |
|---|---|
| `01_PRODUCT.md` | Scope, navigation, flows, features with acceptance criteria, non-goals |
| `02_DESIGN_UI.md` | Tokens, every screen's layout, the **reference-image map** (which of your images to use and what to change), regeneration prompts |
| `03_DATA_AND_AUTH.md` | All database tables, auth, tokens, access rules, encryption |
| `04_API.md` | Every endpoint with shapes |
| `05_OCR.md` | OCR pipeline (Tesseract for printed), **handwriting via Google Cloud Vision**, assisted manual entry, quality check, data minimisation, evaluation |
| `06_MOCK_DATA_AND_BUILD_PLAN.md` | Seed data, synthetic documents, repo layout |
| `07_REMINDERS_INSIGHTS_LOCATION.md` | Medication reminders, Web Push, dashboard insights, emergency-profile suggestions, first-aid guidance (the filename still says LOCATION; GPS was removed in v4) |
| `08_TEAM_AND_GITHUB.md` | Who owns what, GitHub workflow, ready-to-paste Antigravity prompts per member |
| `first_aid_guidance.json` | The Do/Don't library for 10 conditions (goes in `backend/data/`) |

## Decisions locked (from our discussion)
1. **Navigation (exactly 6 items):** Home, Upload Records, Lab Trends, Sharing Links, Emergency QR, About. Timeline lives as a tab inside Upload Records. Access history (audit log) lives as a tab inside Sharing Links. Notification settings open from the user menu at the bottom of the sidebar.
2. **Emergency page:** the bottom-sheet states and the "Help now / Medical details" tabs from your images. Shows first name + surname initial, age, blood group. **No sex, devices or directive.** Guidance text is gender-neutral.
3. **Do/Don't guidance for 10 conditions:** epilepsy, diabetes, asthma, COPD, heart disease, stroke history, severe allergy, blood thinners/bleeding disorder, dialysis, sickle cell. Content needs human review before it is shown as reviewed.
4. **Reminders:** shown on the Home page **and delivered by Web Push only**. No email reminders, no in-page popups, toasts, sounds or Notification-API timers. Dose times are fully editable (before/after breakfast, lunch, dinner, bedtime, custom times).
5. **No GPS or location features anywhere.** No location sharing, live tracking, tracking page or hospitals map. The emergency page shows the condition, Do/Don't, medicines, call buttons and family contacts. The scan alert email still goes out to family, without a location.
6. **Emergency profile updates from new uploads are suggestions the patient approves**, never automatic.
7. **QR is re-downloadable** (token stored encrypted). **Originals are kept encrypted** with a "delete original" option.
8. **Family alerts go by email** (Telegram optional). Insights are rule-based, not AI.
9. **OCR keeps only a whitelist of fields** and discards everything else; unclear scans get a quality check before OCR.
10. **Printed documents are read locally with Tesseract. Handwritten documents are read by Google Cloud Vision**, only after the patient ticks a consent box for that upload. Every handwritten field is flagged for checking, and if the service fails, is over quota or offline, the app falls back to **assisted manual entry** (the photo beside a form with drug-name autocomplete).

## Rules for the agent (put in the workspace rules file or paste at the start of each conversation)
1. `/spec` is the only source of truth. If something is not specified, **ask; do not invent it.**
2. Do not add features, pages, libraries or dependencies that are not in the spec.
3. Fixed stack: React (Vite) + Tailwind + Recharts; Tesseract (printed OCR) and Google Cloud Vision (handwriting only); FastAPI + SQLAlchemy + Alembic; SQLite dev / PostgreSQL deploy. No UI kits (no MUI/Chakra); plain Tailwind components only.
4. No medical data to external services, **with one exception**: the image of a handwritten document may be sent to Google Cloud Vision, only after the patient ticks the consent box for that upload (see `05` section 10). Nothing else leaves the server. Fonts are self-hosted.
5. UI must match `02_DESIGN_UI.md` tokens and the reference images' layout. The tokens win on conflict. Navigation labels are exactly the six listed above.
6. Work on **one module per task**. Finish, run the tests, list what you did NOT do, and stop.
7. Only edit files in your own folder (see `08_TEAM_AND_GITHUB.md`). If you need a change elsewhere, stop and tell me.
8. Synthetic data only. Mock API responses are allowed only behind `VITE_USE_MOCKS=true` (default false), and must be generated from `04_API.md` shapes.
9. Never claim something works without running it. Show the test output or a browser screenshot.

## The review loop (use for every module, every member)
1. **Plan:** the agent writes a plan only (files, order, questions). You read it and reject anything outside the spec.
2. **Build:** one module, nothing else.
3. **Self-test:** the agent runs the tests and the app and shows evidence.
4. **Your review:** check the four things: it runs, tests pass, it matches the reference image/spec, nothing extra was added.
5. **Commit and open a PR.** Another member reviews it before merging.
Never let one prompt build more than one module.

## Phases
| Phase | Goal | Who |
|---|---|---|
| 0 | Repo, rules, CODEOWNERS, spec committed, reference images saved and renamed | Everyone (Day 1) |
| 1 | Backend foundation: all tables, auth, audit, stubbed routes with schemas, `openapi.json` | B |
| 1 | Frontend foundation: tokens, layout, shared components, API client | C |
| 2 | Feature modules in parallel (see `08`) | A, B, C, D |
| 3 | Integration day 1: merge everything, run together | All |
| 4 | Polish to the reference images, security tests, OCR tuning | All |
| 5 | Integration day 2, demo rehearsal, report | All |

## Antigravity tips
- Use Planning mode for every new module; use Fast mode only for small fixes.
- Ask it to open the app in the browser, screenshot at 1440px and 390px, and compare with the reference image.
- If it says "I'll assume X", stop and answer, then write the answer into the spec so the next agent doesn't guess either.
- Commit after every module so you can roll back.
