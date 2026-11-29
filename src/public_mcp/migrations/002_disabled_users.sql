-- Kill switch for one person: a disabled user can't finish signing in. scripts/user-access.sh sets this and
-- deletes their tokens so existing connections stop working too.
ALTER TABLE public_mcp_auth.users ADD COLUMN disabled_at timestamptz;
