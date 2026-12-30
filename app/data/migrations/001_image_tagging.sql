CREATE TABLE tenants (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name         text NOT NULL,
    api_key_hash text NOT NULL UNIQUE
);

CREATE TABLE images (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id  bigint NOT NULL REFERENCES tenants (id),
    file       text NOT NULL,
    sha256     text NOT NULL,
    status     text NOT NULL DEFAULT 'pending'
               CHECK (status IN ('pending', 'accepted', 'flagged', 'failed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, sha256)
);
CREATE INDEX images_by_status ON images (tenant_id, status);

CREATE TABLE image_tags (
    image_id   bigint NOT NULL REFERENCES images (id),
    model      text NOT NULL,
    subject    text NOT NULL,
    category   text NOT NULL,
    attributes text[] NOT NULL,
    caption    text NOT NULL,
    confidence real NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (image_id, model)
);

CREATE TABLE jobs (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id  bigint NOT NULL REFERENCES tenants (id),
    kind       text NOT NULL,
    target_id  bigint NOT NULL,
    input_hash text NOT NULL,
    status     text NOT NULL DEFAULT 'queued'
               CHECK (status IN ('queued', 'running', 'done', 'failed')),
    attempts   int NOT NULL DEFAULT 0,
    run_after  timestamptz NOT NULL DEFAULT now(),
    started_at timestamptz,
    last_error text,
    UNIQUE (kind, target_id, input_hash)
);
CREATE INDEX jobs_ready ON jobs (status, run_after);
CREATE INDEX jobs_by_tenant ON jobs (tenant_id, status);

CREATE TABLE ai_calls (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id     bigint NOT NULL REFERENCES tenants (id),
    job_id        bigint NOT NULL REFERENCES jobs (id),
    purpose       text NOT NULL,
    model         text NOT NULL,
    outcome       text NOT NULL CHECK (outcome IN ('ok', 'invalid', 'rate_limited', 'error')),
    input_tokens  int NOT NULL,
    output_tokens int NOT NULL,
    cost_usd      numeric(12, 8) NOT NULL,
    latency_ms    int NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ai_calls_by_day ON ai_calls (tenant_id, created_at);
