# CertiFlow System Architecture

## Project Information

- Project Code: CS-20
- Project Title: CertiFlow — Seminar Certificate Generator and Mail-Merge Automation
- Course: ELEC4 Python
- Architecture: Layered Web Application
- Backend: Python and Flask
- Database: SQLite

## 1. System Architecture Diagram

```mermaid
flowchart TD
    A[Admin] --> D[Frontend Interface]
    B[Organizer] --> D
    C[Participant] --> D

    D <-->|HTTP Requests and Responses| E[Python Flask Backend]

    E --> F[Authentication and Role-Based Access]
    E <--> G[REST API]
    E <--> H[(SQLite Database)]

    G --> I[Data Processing Pipeline]
    G --> J[Certificate Management]
    G --> K[Email Automation]

    I --> L[PDF Certificate Generator]
    I --> H

    L --> M[External goQR API]
    M -->|API unavailable| N[Local QR Generator]

    L --> O[Generated PDF Files]
    J --> H
    J --> O

    K --> H
    K --> O
    K --> P{Email Mode}

    P -->|Preview| Q[Local EML Files]
    P -->|SMTP| R[Configured Mail Server]
```

The system uses Flask to connect the frontend, database,
REST API, certificate generation pipeline and email services.

Authentication and role-based access restrict protected
operations according to the user's assigned role.

## 2. Data Processing Pipeline

```mermaid
flowchart TD
    A[Upload CSV File] --> B[Acquire]
    B --> C[Validate]
    C --> D{Valid Records Available?}

    D -->|No| E[Record Failed Pipeline Run]
    D -->|Yes| F[Clean]

    F --> G[Normalize and Remove Duplicates]
    G --> H[Check Participant Attendance]

    H --> I{Eligible for Certificate?}

    I -->|No| J[Record Skipped Participant]
    I -->|Yes| K[Process]

    K --> L[Recursive Certificate Generation]
    L --> M[Generate QR Code]
    M --> N[Generate PDF Certificate]

    N --> O[Store]
    J --> O

    O --> P[(SQLite Database)]
    O --> Q[Serve]

    Q --> R[Dashboard Processing Results]
    Q --> S[Pipeline Monitoring History]
```

### Pipeline Modules

| Stage | Module | Responsibility |
|---|---|---|
| Acquire | pipeline/acquire.py | Read CSV participant records |
| Validate | pipeline/validate.py | Validate required fields and email addresses |
| Clean | pipeline/clean.py | Normalize and remove duplicate records |
| Process | pipeline/process.py | Generate personalized PDF certificates |
| Store | pipeline/store.py | Persist participant and certificate records |
| Serve | pipeline/serve.py | Return processing results |

The pipeline runner coordinates the six processing stages,
records execution results and handles processing errors.

## 3. Database Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ SEMINARS : organizes
    SEMINARS ||--o{ PARTICIPANTS : contains
    PARTICIPANTS ||--o| CERTIFICATES : receives
    CERTIFICATES ||--o{ EMAIL_LOGS : records
    SEMINARS ||--o{ PIPELINE_RUNS : processes

    USERS {
        integer id PK
        string full_name
        string email UK
        string password_hash
        string role
        integer is_active
        string created_at
    }

    SEMINARS {
        integer id PK
        string title
        string description
        string venue
        string seminar_date
        integer organizer_id FK
        string status
        string created_at
    }

    PARTICIPANTS {
        integer id PK
        integer seminar_id FK
        string full_name
        string email
        string organization
        string attendance_status
        string created_at
    }

    CERTIFICATES {
        integer id PK
        integer participant_id FK,UK
        string certificate_code UK
        string file_path
        string status
        string generated_at
    }

    EMAIL_LOGS {
        integer id PK
        integer certificate_id FK
        string recipient_email
        string subject
        string status
        string error_message
        string sent_at
        string created_at
    }

    PIPELINE_RUNS {
        integer id PK
        integer seminar_id FK
        string source_file
        string current_stage
        integer total_records
        integer valid_records
        integer invalid_records
        string status
        string error_message
        string started_at
        string completed_at
    }
```

Participant email addresses are unique within each seminar,
allowing the same participant to attend different seminars.

## 4. Email Automation Workflow

```mermaid
flowchart TD
    A[Admin or Organizer] --> B[Select Generated Certificates]
    B --> C[Email Delivery API]
    C --> D[Validate Authentication and Permissions]
    D --> E[Check CSRF Token]
    E --> F[Check Certificate and Previous Delivery]

    F --> G{Already Sent?}

    G -->|Yes| H[Skip Duplicate Delivery]
    G -->|No| I[Create Personalized Email]

    I --> J[Attach PDF Certificate]
    J --> K{Delivery Mode}

    K -->|Preview| L[Save Local EML File]
    L --> M[Record Pending Status]

    K -->|SMTP| N[Connect to Mail Server]

    N --> O{Accepted by Mail Server?}

    O -->|Yes| P[Record Sent Status]
    O -->|No| Q[Record Failed Status]

    M --> R[Update Delivery History]
    P --> R
    Q --> R
    H --> R
```

Preview mode generates personalized email files without
sending actual messages. SMTP support is implemented but
live email delivery remains unverified.

## 5. Python Programming Concepts

| Concept | Application |
|---|---|
| Object-Oriented Programming | Certificate generator classes |
| Inheritance | PDFCertificateGenerator extends CertificateGenerator |
| Polymorphism | Shared certificate generator interface |
| Recursion | Recursive processing of certificate batches |
| Exception Handling | Pipeline, external API and email error handling |
| Modular Programming | Separate routes, services and pipeline modules |
| File Handling | CSV reading, PDF generation and EML creation |
| Database Programming | SQLite queries and transactions |

## 6. Implementation Status

| Component | Status |
|---|---|
| Flask Application | Implemented |
| SQLite Database | Implemented |
| Authentication | Implemented |
| REST API | Implemented |
| Six-Stage Pipeline | Implemented |
| PDF Certificate Generation | Implemented |
| Certificate Verification | Implemented |
| External QR API | Implemented with local fallback |
| Email Preview | Verified |
| Live SMTP Delivery | Unverified |
| Render Deployment | Pending |
| Latest Automated Tests | 100 of 100 passed |

Latest local regression snapshot: 100 tests passed in 46.123 seconds.

## 7. Project Contributors

| Name | Assigned Responsibility |
|---|---|
| Kristine Mae Peralta | Project Leader, UI and Email Automation |
| Mica Danielle Soriano | Backend and REST API |
| Maricris Panuyas | Certificate Generation and Data Pipeline |
| Mary Rose Purugganan | System Architecture and Testing |

## 8. Architecture Documentation

The System Architecture page is available through the
application at:

/architecture

This documentation describes the implemented application
structure, verified features and pending integrations.


## 9. Deployment Pipeline and Status Legend

```mermaid
flowchart LR
    A[Local development and tests] --> B[GitHub repository]
    B --> C[Render build - planned]
    C --> D[Gunicorn HTTPS application - planned]
```

- Live: operational locally; does not imply cloud deployment.
- Inactive: configured capability not enabled or verified in live use.
- Simulated: preview or mocked operation, including email previews.
- Planned: not yet deployed or implemented.

## 10. Runtime and Recent Enhancements

1. CSV runtime: authenticated Admin/Organizer uploads CSV to Flask; Acquire, Validate, Clean, Process, Store and Serve return PDF results and history.
2. Email runtime: authorized certificate selection, CSRF and duplicate checks, personalized PDF attachment, preview or SMTP, then delivery log update.

User Management: admin-only GET/POST `/api/users` and PATCH `/api/users/<id>/status`; password hashes, duplicate email validation, protected administrators.

PWA: manifest, service worker and public offline fallback; private records require connectivity. Hash-based navigation switches modules while preserving existing forms and API calls.

Architecture layers: Users → Hosting → Frontend → Backend → Data/services → External APIs. Render hosting and live SMTP remain unverified.

Standalone documentation: [architecture.html](architecture.html).
