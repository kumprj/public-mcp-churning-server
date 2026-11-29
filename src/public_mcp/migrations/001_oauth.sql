-- OAuth state owned by this adapter. The churning-mcp backend never reads this schema.

CREATE SCHEMA IF NOT EXISTS public_mcp_auth;

-- One row per signed-in person. `owner` is the opaque key written to backend tables
-- (cards.owner, balances); it is never derived from the email or the Cognito subject, so an
-- identity can later be pointed at an existing secret-link owner with a single UPDATE.
CREATE TABLE public_mcp_auth.users (
    owner text PRIMARY KEY,
    cognito_sub text NOT NULL UNIQUE,
    email text,
    created_at timestamptz NOT NULL DEFAULT now(),
    last_login_at timestamptz NOT NULL DEFAULT now()
);

-- Registered clients, in-flight logins, authorization codes, and tokens.
-- Keys are SHA-256 hashes so a database leak never exposes usable bearer tokens or codes.
CREATE TABLE public_mcp_auth.records (
    kind text NOT NULL CHECK (kind IN ('client', 'pending', 'code', 'access', 'refresh')),
    key_hash text NOT NULL,
    data jsonb NOT NULL,
    expires_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (kind, key_hash)
);

CREATE INDEX records_expires_at_idx ON public_mcp_auth.records (expires_at) WHERE expires_at IS NOT NULL;
