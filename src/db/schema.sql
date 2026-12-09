CREATE TABLE IF NOT EXISTS etl_runs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    source       TEXT NOT NULL,                
    run_at       TIMESTAMP DEFAULT (datetime('now', 'localtime')),
    n_fetched    INTEGER DEFAULT 0,             
    n_kept       INTEGER DEFAULT 0,             
    n_new        INTEGER DEFAULT 0,             
    n_duplicate  INTEGER DEFAULT 0,             
    status       TEXT DEFAULT 'ok',             
    note         TEXT
);

CREATE TABLE IF NOT EXISTS companies (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS jobs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id  TEXT NOT NULL UNIQUE,         
    title        TEXT NOT NULL,
    company_id   INTEGER REFERENCES companies(id) ON DELETE SET NULL,
    city         TEXT,                          
    location_raw TEXT,                          
    role         TEXT,                          
    level        TEXT,                          
    salary_min   REAL,                          
    salary_max   REAL,
    salary_raw   TEXT,                          
    description  TEXT,
    url          TEXT,
    posted_date  DATE,
    source       TEXT NOT NULL,               
    run_id       INTEGER REFERENCES etl_runs(id) ON DELETE SET NULL,
    created_at   TIMESTAMP DEFAULT (datetime('now', 'localtime')),
    updated_at   TIMESTAMP,
    CHECK (salary_min IS NULL OR salary_max IS NULL OR salary_min <= salary_max)
);

CREATE TABLE IF NOT EXISTS skills (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL UNIQUE,
    category  TEXT                              
);


CREATE TABLE IF NOT EXISTS job_skills (
    job_id    INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    skill_id  INTEGER NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    PRIMARY KEY (job_id, skill_id)
);

CREATE TABLE IF NOT EXISTS users (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    username       TEXT NOT NULL UNIQUE,
    password_hash  TEXT NOT NULL,              
    full_name      TEXT,
    role           TEXT NOT NULL CHECK (role IN ('admin', 'user')),
    created_at     TIMESTAMP DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_jobs_city   ON jobs(city);
CREATE INDEX IF NOT EXISTS idx_jobs_role   ON jobs(role);
CREATE INDEX IF NOT EXISTS idx_jobs_level  ON jobs(level);
CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source);
CREATE INDEX IF NOT EXISTS idx_job_skills_skill ON job_skills(skill_id);