# 1. CertiFlow — ELEC4 Python | CS-20

**Seminar Certificate Generator and Mail-Merge Automation**

A role-based Python web application for managing seminars, validating participant CSV files, generating personalized PDF certificates with QR codes, and preparing mail-merge emails.

- Live URL: Pending Render deployment and verification.
- Local URL: http://127.0.0.1:8003/
- Repository: https://github.com/Kmmperalta-psu-c/ELEC4-CertiFlow

## 2. Problem Statement, Objectives and Intended Users

Manual seminar certificate preparation involves repetitive encoding, attendance checking, document generation and email preparation. Duplicate entries, invalid email addresses and inconsistent records can increase administrative work.

Objectives:
- Centralize seminar, participant and account records.
- Validate and normalize CSV data before certificate generation.
- Generate unique, verifiable PDF certificates for eligible participants.
- Prepare personalized email messages with certificate attachments.
- Record pipeline execution and delivery history, with role-based access.

| Role | Intended use |
|---|---|
| Admin | Manage accounts, seminars, participants, certificates and processing history across the system. |
| Organizer | Manage assigned seminars and participants, generate certificates and prepare emails within their own scope. |
| Participant | View and download their own certificates. |
| Public visitor | Verify certificate codes and view technical documentation. |

## 3. Features and Screenshots

The interface uses responsive page-based navigation, light/dark mode and role-specific modules. The following screenshots are development evidence, not necessarily screenshots of the latest revision.

| Feature | Evidence |
|---|---|
| Dashboard | [Desktop](ai-slop/screenshots/06_engineered_desktop.png) |
| Responsive interface | [Mobile light](ai-slop/screenshots/30_final_mobile_light.png), [Mobile dark](ai-slop/screenshots/31_final_mobile_dark.png), [Tablet](ai-slop/screenshots/32_final_tablet.png) |
| CSV validation | [Validation](ai-slop/screenshots/09_engineered_csv_validation.png) |
| Six-stage pipeline | [Results](ai-slop/screenshots/11_pipeline_results.png), [Monitoring](ai-slop/screenshots/12_pipeline_monitoring.png) |
| Certificates | [Management](ai-slop/screenshots/13_certificate_management.png), [Verification](ai-slop/screenshots/14_certificate_verification.png), [Sample PDF](ai-slop/screenshots/15_generated_certificate.png) |
| Mail merge | [Email delivery](ai-slop/screenshots/17_email_delivery.png), [Batch](ai-slop/screenshots/18_batch_mail_merge.png) |
| User management | [Admin interface](ai-slop/screenshots/34_user_management.png) |
| PWA | [Manifest](ai-slop/screenshots/26_pwa_manifest.png), [Service worker](ai-slop/screenshots/27_pwa_service_worker.png), [Installed](ai-slop/screenshots/28_pwa_installed.png), [Offline fallback](ai-slop/screenshots/29_pwa_offline.png) |

![Responsive dashboard](ai-slop/screenshots/06_engineered_desktop.png)

User Management supports admin-only creation of organizer and participant accounts, case-insensitive duplicate email checks, password hashing, search/filter and account activation/deactivation. The PWA provides installation support and a public offline fallback, not offline access to protected records. Pipeline monitoring now records stage-level counts and elapsed times for new runs; historical runs without measurements are explicitly identified as not recorded.

## 4. Technology Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.14.7 (local Windows environment) |
| Backend | Flask 3.1.3, Werkzeug 3.1.9 |
| Frontend | HTML5, CSS3, vanilla JavaScript, Jinja2 3.1.6 |
| Database | SQLite via Python sqlite3 |
| PDF and images | ReportLab 5.1.3, Pillow 13.0.0 |
| Integration | Requests 2.34.2, qrcode 8.2 |
| Configuration | python-dotenv 1.2.4 |
| Email | Python email, smtplib and SSL |
| Testing | Python unittest and unittest.mock |
| Production server | Gunicorn 27.0.1 (Linux hosting) |
| Hosting | Render (planned; not yet verified) |
| Version control | Git and GitHub |

Direct dependencies are listed in `requirements.txt`: Flask, Werkzeug, python-dotenv, reportlab, qrcode, Pillow, requests and gunicorn. Local installed dependency snapshot from `python -m pip list`:

| Package | Version | Package | Version |
|---|---|---|---|
| blinker | 1.9.0 | certifi | 2026.11.20 |
| charset-normalizer | 3.5.3 | click | 8.5.1 |
| colorama | 0.4.6 | Flask | 3.1.3 |
| gunicorn | 27.0.1 | idna | 3.22 |
| itsdangerous | 2.2.0 | Jinja2 | 3.1.6 |
| MarkupSafe | 3.0.4 | pillow | 13.0.0 |
| pip | 26.3 | python-dotenv | 1.2.4 |
| qrcode | 8.2 | reportlab | 5.1.3 |
| requests | 2.34.2 | urllib3 | 2.8.0 |
| Werkzeug | 3.1.9 | | |

These are observed local versions, not a claim of identical production versions. pip is the package installer; transitive dependencies are installed by pip.

## 5. System Architecture

- [Standalone architecture HTML](docs/architecture.html) (open locally in a browser)
- [Technical documentation and diagrams](docs/ARCHITECTURE.md)
- [Local interactive architecture page](http://127.0.0.1:8003/architecture)

```mermaid
flowchart TD
    U[Admin / Organizer / Participant] --> H[Local Flask server / planned Render hosting]
    H <--> F[Responsive frontend and PWA]
    F <--> B[Flask REST API and authentication]
    B <--> D[(SQLite database)]
    B --> P[Six-stage pipeline]
    P <--> D
    P --> Q[goQR API with local fallback]
    P --> PDF[PDF files]
    B --> E[Email service]
    PDF --> E
    E --> M[EML previews / inactive SMTP]
    E --> D
```

The architecture uses four status classifications: Live (operational locally), Inactive (implemented but not enabled), Simulated (test or demonstration behavior), and Planned (not yet deployed or implemented). Protected records are not included in the service worker cache. Render deployment is pending.

## 6. Data Processing Pipeline

```mermaid
flowchart LR
    A[Acquire] --> V[Validate] --> C[Clean] --> P[Process] --> S[Store] --> R[Serve]
    V --> X[Invalid records / failure if no valid rows]
    C --> Y[Duplicates and ineligible records]
    P --> Q[QR and PDF generation]
    Q --> S
    S --> D[(SQLite and PDF files)]
    R --> M[Results and stage metrics]
```

| Stage / module | Input | Output |
|---|---|---|
| Acquire — `pipeline/acquire.py` | CSV file | Parsed records |
| Validate — `pipeline/validate.py` | Parsed records | Valid records and validation errors |
| Clean — `pipeline/clean.py` and `pipeline/store.py` | Valid records | Normalized, deduplicated and eligible records; skipped entries |
| Process — `pipeline/process.py`, `pipeline/recursion.py` | Eligible participants | Generated PDF metadata and files |
| Store — `pipeline/store.py` | Generated certificates | Saved certificate records |
| Serve — `pipeline/serve.py` | Processing counts and results | JSON summary for the interface |

`pipeline/runner.py` coordinates the stages and transaction handling. New runs record actual stage durations and input/output metrics. Failed runs retain diagnostic history; database changes are rolled back on processing failure. Earlier runs have no retroactive timing data. Runtime is measured per stage, not a claim of real-time streamed progress.

## 7. Course Topics Mapping

| Topic | Implementation reference |
|---|---|
| Variables, control flow, collections | `pipeline/validate.py`, `pipeline/clean.py` — validation, normalization and duplicate detection |
| Functions and modular programming | `pipeline/runner.py` — `run_pipeline`; six separate pipeline modules |
| File handling | `pipeline/acquire.py` — `read_participants`; PDF and EML creation |
| OOP, abstraction, inheritance and polymorphism | `pipeline/process.py` — `CertificateGenerator`, `PDFCertificateGenerator`, `generate` |
| Recursion | `pipeline/recursion.py` — `recursive_generate` |
| Exceptions | `pipeline/acquire.py` — `AcquisitionError`; `services/email_service.py` — `EmailDeliveryError` |
| Database programming | `database/connection.py` — `get_db`, `init_db`; `pipeline/store.py` |
| Web framework and REST | `app.py`, `routes/` — Flask app factory and blueprints |
| External APIs | `pipeline/qr_service.py` — HTTP QR generation and local fallback |
| Automation | `services/email_service.py` — personalized email construction and delivery modes |
| Testing | `tests/` — unittest, temporary databases and mocked external services |

## 8. REST API Documentation

A = Admin, O = Organizer, P = Participant. Organizer and participant reads are scoped to authorized records. Protected write requests use the session CSRF token in `X-CSRF-Token`; login/logout use form CSRF tokens. Examples below show representative request/response shapes, not complete captured payloads.

| Method | Path | Purpose | Request body / parameters | Example response or result | Role |
|---|---|---|---|---|---|
| GET | `/api/health` | Health check | None | Health JSON | Public |
| GET | `/api/dashboard/stats` | Dashboard counts | None | JSON counts | A/O/P |
| GET | `/api/seminars` | List seminars | None | Array of seminars | A/O |
| GET | `/api/seminars/1` | Read seminar | ID | Seminar JSON | A/O |
| POST | `/api/seminars` | Create seminar | `{"title":"Demo Seminar","venue":"Room 1","seminar_date":"2026-12-01","status":"upcoming"}` | Created record | A/O |
| PUT | `/api/seminars/1` | Update seminar | Seminar fields | Updated record | A/O |
| DELETE | `/api/seminars/1` | Delete unreferenced seminar | ID | Success or conflict | A/O |
| GET | `/api/participants` | List participants | None | Array of participants | A/O/P |
| GET | `/api/participants/1` | Read participant | ID | Participant JSON | A/O/P |
| POST | `/api/participants` | Add participant | `{"seminar_id":1,"full_name":"Demo Person","email":"demo@example.com","attendance_status":"pending"}` | Created record | A/O |
| PUT | `/api/participants/1` | Update participant | Participant fields | Updated record | A/O |
| DELETE | `/api/participants/1` | Delete eligible record | ID | Success or conflict | A/O |
| GET | `/api/certificates` | List certificates | None | Array of certificates | A/O/P |
| GET | `/api/certificates/1/download` | Download certificate | ID | PDF file | A/O/P |
| GET | `/api/certificates/verify/CF-EXAMPLE` | Verify code | Certificate code | Verification JSON | Public |
| POST | `/api/pipeline/run` | Execute pipeline | Multipart `seminar_id`, `file` | `{"status":"completed","total_records":10}` (partial example) | A/O |
| GET | `/api/pipeline/runs` | Execution history and stage metrics | None | Array of run records | A/O |
| GET | `/api/email/certificates` | Email-ready certificates | None | Certificate and mode information | A/O |
| GET | `/api/email/logs` | Delivery history | None | Email log records | A/O |
| POST | `/api/email/send/1` | Prepare/send one email | Certificate ID | Delivery result | A/O |
| POST | `/api/email/send-batch` | Batch mail merge | `{"certificate_ids":[1,2]}` | Batch results and counts | A/O |
| GET | `/api/users` | List accounts | None | `{"users":[...]}` | A |
| POST | `/api/users` | Create account | `{"full_name":"Demo Organizer","email":"new@example.com","role":"organizer","password":"CertiFlowTest123!"}` | Created user, HTTP 201 | A |
| PATCH | `/api/users/2/status` | Activate/deactivate account | `{"is_active":false}` | Updated activation status | A |

Typical errors include 400 invalid input, 401 unauthenticated, 403 forbidden, 404 missing records and 409 conflicts. Password hashes are excluded from account list responses. Public verification does not expose participant personal details.

## 9. External API Integration

| Service | Purpose | Credentials / status |
|---|---|---|
| [goQR API](https://goqr.me/api/) | Generate QR images from unique certificate codes | No API key configured; local qrcode fallback when unavailable |
| SMTP mail server | Send personalized messages with PDF attachments | Requires private mail configuration; live delivery unverified, preview mode used locally |

QR endpoint: `https://api.qrserver.com/v1/create-qr-code/`. The application sends a certificate identifier, not a participant name or email address, for QR generation. No payment integration is required because the application does not collect fees.

## 10. Installation and Running Instructions

Windows PowerShell, from the repository root:

```powershell
git clone https://github.com/Kmmperalta-psu-c/ELEC4-CertiFlow.git
cd ELEC4-CertiFlow
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip list
Copy-Item .env.example .env
```

Set a unique `SECRET_KEY` in `.env` (generate one using `python -c "import secrets; print(secrets.token_hex(32))"`). Keep email in preview mode for demonstrations.

```powershell
python -m flask --app app init-db
python -m database.seed
python -m database.generate_demo_certificates
python -m unittest discover -s tests -v
python -m flask --app app run --port 8003
```

Open http://127.0.0.1:8003/. Use the CSV at `data/raw/sample_participants.csv` for pipeline input. Choose a non-cancelled seminar; certificate generation requires eligible attended participants without existing certificates. Gunicorn is for Linux production hosting, not the Windows development command.

## 11. Environment Variables

The observed `.env.example` currently contains `SECRET_KEY=` only. The application also supports the mail configuration below; synchronize the example file with these settings before final submission. Do not commit actual secrets.

| Variable | Purpose / demo setting |
|---|---|
| SECRET_KEY | Unique Flask session signing secret; required for secure deployment |
| MAIL_MODE | `preview` for local/public demo; SMTP only with valid private configuration |
| MAIL_SERVER | SMTP host, e.g. `smtp.gmail.com` |
| MAIL_PORT | SMTP port, e.g. `587` |
| MAIL_USERNAME | Mail account (leave empty in preview) |
| MAIL_PASSWORD | Private mail credential (leave empty in preview) |
| MAIL_FROM | Sender address (optional; defaults to mail username) |
| MAIL_USE_TLS | TLS setting; default true |
| MAIL_TIMEOUT | Connection timeout; default 15 seconds |

## 12. Database Schema and Sample Data

```mermaid
erDiagram
    USERS ||--o{ SEMINARS : organizes
    SEMINARS ||--o{ PARTICIPANTS : contains
    PARTICIPANTS ||--o| CERTIFICATES : receives
    CERTIFICATES ||--o{ EMAIL_LOGS : records
    SEMINARS ||--o{ PIPELINE_RUNS : processes
    PIPELINE_RUNS ||--o| PIPELINE_STAGE_METRICS : measures
```

| Table | Principal fields / constraints |
|---|---|
| users | id, full_name, unique email, password_hash, role, is_active, created_at |
| seminars | id, title, description, venue, seminar_date, organizer_id FK, status |
| participants | id, seminar_id FK, full_name, email, organization, attendance_status; unique seminar/email pair |
| certificates | id, unique participant_id FK, unique certificate_code, file_path, status, generated_at |
| email_logs | id, certificate_id FK, recipient_email, subject, status, error_message, sent_at |
| pipeline_runs | id, seminar_id FK, source_file, current_stage, total/valid/invalid counts, status, error and timestamps |
| pipeline_stage_metrics | run_id (PK and FK), metrics_json (six-stage measurements); cascade on run deletion |

`database/schema.sql` is the authoritative schema. Initialize and seed using the commands in Section 10. The local demonstration was previously seeded with 20 accounts per role (60 total), 20 seminars, 20 participants, 20 certificates, 20 email previews/logs and 20 pipeline runs. Additional runs may increase these counts. The new metrics table records measurements only for new runs; old runs are not fabricated. Recheck counts and replace any real names with fictional sample names before public deployment.

Public demonstration credentials (not private or production credentials):

| Role | Demo email | Demo password |
|---|---|---|
| Admin | admin01@example.com | CertiFlowDemo123! |
| Organizer | organizer01@example.com | CertiFlowDemo123! |
| Participant | participant01@example.com | CertiFlowDemo123! |

Use public demo credentials only in a disposable demonstration environment containing fictional data. Never store real participant records or enable real email sending in a shared demo.

## 13. Automated Testing

```powershell
python -m unittest discover -s tests -v
```

| Test group | Passed in last recorded full run |
|---|---:|
| Backend, authentication and pipeline | 41 |
| Email automation | 17 |
| Architecture and integration | 15 |
| AI baseline comparison | 4 |
| PWA | 8 |
| User management | 15 |
| Total | 100 |

Recorded December 13, 2026: **100 tests passed in 46.123 seconds**, before the final architecture and stage-metrics changes. User Management separately passed 15 tests in 8.777 seconds. A final regression run is still required. The simulated QR connection failure in the output is an intentional fallback test, not a failed test.

Evidence: [test output](final-test-results.txt), [backend](ai-slop/screenshots/10_backend_test_results.png), [pipeline](ai-slop/screenshots/16_pipeline_test_results.png), [email](ai-slop/screenshots/19_email_test_results.png), [integration](ai-slop/screenshots/22_integration_test_results.png), [PWA-era full suite](ai-slop/screenshots/33_pwa_final_test_results.png).

Coverage includes positive and negative API requests, authorization, duplicate/invalid records, password hashing, certificate generation, recursion, external service mocks and PWA configuration. Passing tests do not establish full code coverage or production delivery reliability.

## 14. Deployment

Planned deployment pipeline:

```mermaid
flowchart LR
    L[Local development and testing] --> G[GitHub feature branch and review] --> M[Main branch] --> R[Render build and Gunicorn] --> V[Live URL verification]
```

Proposed steps (not yet executed):
1. Complete regression testing, sample-data privacy checks and merge reviewed changes into main.
2. Connect the repository to a Render Python web service.
3. Set build command `pip install -r requirements.txt` and a supported Python runtime.
4. Configure a unique `SECRET_KEY` and `MAIL_MODE=preview` in the hosting environment.
5. Initialize/seed the demo database and generate demonstration certificates using a verified startup procedure.
6. Start with `gunicorn --bind 0.0.0.0:$PORT --workers 1 app:app` after initialization.
7. Verify the public URL, login, scoped access, certificate generation, PWA and architecture routes.

Limits: SQLite, generated PDFs and EML files require persistent storage for durability. An ephemeral hosting filesystem can lose records on restart or redeploy; demo initialization and storage strategy must be verified. Live SMTP is unverified. Windows development uses Flask rather than Gunicorn. No Render-specific errors or successful deployment are claimed yet.

## 15. AI Slop vs. Engineered Implementation

[Local comparison page](http://127.0.0.1:8003/comparison)

| Criterion | Baseline | Engineered |
|---|---|---|
| Layout | Fixed-width dashboard | Responsive modular UI |
| Theme | Basic styling | Light/dark mode |
| CSV import | Basic acquisition | Explicit validation and normalization |
| Missing names | Not adequately rejected | Validated |
| Invalid emails | Not adequately rejected | Validated |
| Duplicate records | Not adequately removed | Deduplicated |
| Equivalent CSV scenarios | 1/4 passed | 4/4 passed |
| System scope | Limited prototype | Database, roles, PDF pipeline, mail merge and PWA |

![Baseline](ai-slop/screenshots/03_slop_desktop.png)

![Engineered](ai-slop/screenshots/06_engineered_desktop.png)

Additional evidence: [baseline mobile](ai-slop/screenshots/04_slop_mobile.png), [engineered mobile](ai-slop/screenshots/07_engineered_mobile.png), [baseline test screenshot](ai-slop/screenshots/05_slop_test_results.png), [engineered comparison tests](ai-slop/screenshots/23_engineered_comparison_tests.png), [comparison page](ai-slop/screenshots/25_ai_slop_comparison_page.png), [engineered test log](ai-slop/engineered-test-results.txt).

The retained baseline is a development-stage AI-assisted comparison artifact, not a guarantee that the initial one-prompt output was preserved without modification. The four equivalent test scenarios demonstrate behavior for those scenarios only.

## 16. AI Usage Disclosure

ChatGPT assisted with the initial prototype, code drafting and revisions, debugging, automated-test design, documentation and step-by-step development guidance. The team integrated changes, ran local commands and tests, reviewed outputs and used Git branches for contributions. AI-generated suggestions were not treated as verified until checked against actual execution. No claim is made that all code was authored without assistance. The team is responsible for reviewing the submitted implementation, explaining its behavior and disclosing any additional tools actually used.

## 17. Project Contributors

| Name | GitHub username | Assigned role |
|---|---|---|
| Kristine Mae Peralta | [Kmmperalta-psu-c](https://github.com/Kmmperalta-psu-c) | Project leader; UI and email automation |
| Mica Danielle Soriano | [mdrsoriano-psu-c](https://github.com/mdrsoriano-psu-c) | Backend and REST API |
| Maricris Panuyas | [maricrispanuyas9-ux](https://github.com/maricrispanuyas9-ux) | Certificate generation and data pipeline |
| Mary Rose Purugganan | [maryrosepurungganan-web](https://github.com/maryrosepurungganan-web) | System architecture and testing |

Contributor assignments describe project responsibilities; actual changes are traceable through Git history and pull requests.
