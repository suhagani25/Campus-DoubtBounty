-- DoubtBounty PostgreSQL Schema (10 tables per Appendix A)

CREATE TABLE IF NOT EXISTS campuses (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    location VARCHAR(150),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'member'
        CHECK (role IN ('member', 'campus_admin', 'org_admin')),
    campus_id INTEGER NOT NULL REFERENCES campuses(id),
    discord_id VARCHAR(100),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS subjects (
    id SERIAL PRIMARY KEY,
    slug VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS doubts (
    id SERIAL PRIMARY KEY,
    asker_id INTEGER NOT NULL REFERENCES users(id),
    campus_id INTEGER NOT NULL REFERENCES campuses(id),
    subject_id INTEGER NOT NULL REFERENCES subjects(id),
    title VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    what_i_tried TEXT NOT NULL,
    bounty_points INTEGER NOT NULL CHECK (bounty_points BETWEEN 1 AND 10),
    week_key VARCHAR(10) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'solved', 'expired', 'withdrawn', 'hidden')),
    accepted_answer_id INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    solved_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS answers (
    id SERIAL PRIMARY KEY,
    doubt_id INTEGER NOT NULL REFERENCES doubts(id),
    author_id INTEGER NOT NULL REFERENCES users(id),
    body TEXT NOT NULL,
    is_accepted BOOLEAN NOT NULL DEFAULT FALSE,
    mentor_verified BOOLEAN NOT NULL DEFAULT FALSE,
    verified_by INTEGER REFERENCES users(id),
    is_hidden BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS answer_upvotes (
    answer_id INTEGER NOT NULL REFERENCES answers(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (answer_id, user_id)
);

CREATE TABLE IF NOT EXISTS bounty_ledger (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    doubt_id INTEGER REFERENCES doubts(id),
    week_key VARCHAR(10) NOT NULL,
    delta INTEGER NOT NULL,
    entry_type VARCHAR(30) NOT NULL
        CHECK (entry_type IN (
            'weekly_grant',
            'doubt_lock',
            'withdraw_refund',
            'expiry_refund',
            'expiry_forfeit',
            'bounty_earned'
        )),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS reports (
    id SERIAL PRIMARY KEY,
    target_type VARCHAR(20) NOT NULL CHECK (target_type IN ('doubt', 'answer')),
    target_id INTEGER NOT NULL,
    reporter_id INTEGER NOT NULL REFERENCES users(id),
    reason TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'resolved')),
    resolution VARCHAR(20)
        CHECK (resolution IN ('hide', 'restore', 'dismiss')),
    resolved_by INTEGER REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (target_type, target_id, reporter_id)
);

CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    doubt_id INTEGER NOT NULL REFERENCES doubts(id),
    kind VARCHAR(40) NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS digests (
    id SERIAL PRIMARY KEY,
    week_key VARCHAR(10) NOT NULL,
    campus_id INTEGER REFERENCES campuses(id),
    payload JSONB NOT NULL,
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Handle PostgreSQL NULL uniqueness on (week_key, campus_id) for org-wide digests
CREATE UNIQUE INDEX IF NOT EXISTS uq_digests_week_campus
    ON digests (week_key, campus_id)
    WHERE campus_id IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_digests_week_org
    ON digests (week_key)
    WHERE campus_id IS NULL;

-- Helpful indexes for feed, leaderboard, and expiry queries
CREATE INDEX IF NOT EXISTS idx_doubts_status_created ON doubts (status, created_at);
CREATE INDEX IF NOT EXISTS idx_doubts_week_campus ON doubts (week_key, campus_id);
CREATE INDEX IF NOT EXISTS idx_answers_doubt_id ON answers (doubt_id);
CREATE INDEX IF NOT EXISTS idx_ledger_user_week ON bounty_ledger (user_id, week_key);
