PRAGMA foreign_keys = ON;

-- User accounts

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (
        role IN ('admin', 'organizer', 'participant')
    ),
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Seminar records

CREATE TABLE IF NOT EXISTS seminars (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    venue TEXT NOT NULL,
    seminar_date TEXT NOT NULL,
    organizer_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'upcoming'
        CHECK (
            status IN (
                'upcoming', 'completed', 'cancelled'
            )
        ),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (organizer_id)
        REFERENCES users(id)
);

-- Seminar participants

CREATE TABLE IF NOT EXISTS participants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    seminar_id INTEGER NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL COLLATE NOCASE,
    organization TEXT,
    attendance_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            attendance_status IN (
                'pending', 'attended', 'absent'
            )
        ),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (seminar_id)
        REFERENCES seminars(id),

    UNIQUE (seminar_id, email)
);

-- Generated certificates

CREATE TABLE IF NOT EXISTS certificates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    participant_id INTEGER NOT NULL UNIQUE,
    certificate_code TEXT NOT NULL UNIQUE,
    file_path TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'generated'
        CHECK (
            status IN ('generated', 'revoked')
        ),
    generated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (participant_id)
        REFERENCES participants(id)
);

-- Email delivery records

CREATE TABLE IF NOT EXISTS email_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    certificate_id INTEGER NOT NULL,
    recipient_email TEXT NOT NULL,
    subject TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            status IN ('pending', 'sent', 'failed')
        ),
    error_message TEXT,
    sent_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (certificate_id)
        REFERENCES certificates(id)
);

-- Data processing pipeline history

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    seminar_id INTEGER NOT NULL,
    source_file TEXT NOT NULL,
    current_stage TEXT NOT NULL DEFAULT 'acquire'
        CHECK (
            current_stage IN (
                'acquire',
                'validate',
                'clean',
                'process',
                'store',
                'serve'
            )
        ),
    total_records INTEGER NOT NULL DEFAULT 0,
    valid_records INTEGER NOT NULL DEFAULT 0,
    invalid_records INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (
            status IN (
                'pending',
                'running',
                'completed',
                'failed'
            )
        ),
    error_message TEXT,
    started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT,

    FOREIGN KEY (seminar_id)
        REFERENCES seminars(id)
);

-- Database indexes

CREATE INDEX IF NOT EXISTS idx_seminars_organizer
ON seminars(organizer_id);

CREATE INDEX IF NOT EXISTS idx_participants_seminar
ON participants(seminar_id);

CREATE INDEX IF NOT EXISTS idx_email_logs_certificate
ON email_logs(certificate_id);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_seminar
ON pipeline_runs(seminar_id);

-- Per-run measured stage metrics (legacy runs have no row)
CREATE TABLE IF NOT EXISTS pipeline_stage_metrics (
    run_id INTEGER PRIMARY KEY,
    metrics_json TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES pipeline_runs(id) ON DELETE CASCADE
);
