-- Opt-in daily digest emails for signed-in users, per-owner sent-URL deduplication, and
-- hashed one-click unsubscribe tokens.
ALTER TABLE public_mcp_auth.users
    ADD COLUMN digest_enabled boolean NOT NULL DEFAULT false;

CREATE TABLE public_mcp_auth.digest_sent (
    owner text NOT NULL REFERENCES public_mcp_auth.users (owner) ON DELETE CASCADE,
    url text NOT NULL,
    sent_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (owner, url)
);

CREATE TABLE public_mcp_auth.digest_tokens (
    token_hash text PRIMARY KEY,
    owner text NOT NULL REFERENCES public_mcp_auth.users (owner) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX digest_tokens_expires_at_idx ON public_mcp_auth.digest_tokens (expires_at);
