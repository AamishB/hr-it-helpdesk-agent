CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA IF NOT EXISTS helpdesk;

CREATE TABLE helpdesk.employees (
    employee_id  VARCHAR(10) PRIMARY KEY,
    full_name    TEXT NOT NULL,
    email        TEXT NOT NULL UNIQUE,
    phone        TEXT,
    department   TEXT NOT NULL,
    job_title    TEXT NOT NULL,
    manager_id   VARCHAR(10) REFERENCES helpdesk.employees(employee_id),
    location     TEXT NOT NULL,
    join_date    DATE NOT NULL
);

CREATE TABLE helpdesk.leave_balances (
    employee_id  VARCHAR(10) NOT NULL REFERENCES helpdesk.employees(employee_id),
    leave_type   TEXT NOT NULL CHECK (leave_type IN ('annual', 'sick', 'casual')),
    year         INT  NOT NULL,
    entitled     INT  NOT NULL CHECK (entitled >= 0),
    used         INT  NOT NULL DEFAULT 0 CHECK (used >= 0),
    remaining    INT  GENERATED ALWAYS AS (entitled - used) STORED,
    PRIMARY KEY (employee_id, leave_type, year)
);

CREATE TABLE helpdesk.it_assets (
    asset_tag       VARCHAR(20) PRIMARY KEY,
    employee_id     VARCHAR(10) REFERENCES helpdesk.employees(employee_id),
    asset_type      TEXT NOT NULL,
    model           TEXT NOT NULL,
    assigned_on     DATE,
    warranty_until  DATE
);

CREATE TABLE helpdesk.tickets (
    ticket_id    BIGSERIAL PRIMARY KEY,
    employee_id  VARCHAR(10) REFERENCES helpdesk.employees(employee_id),
    category     TEXT NOT NULL CHECK (category IN ('HR', 'IT')),
    priority     TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high')),
    summary      TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'resolved')),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);