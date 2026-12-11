-- Registered clients now expire after 90 days unused (auth.CLIENT_IDLE_TTL), sliding forward on each use, so
-- abandoned registrations stop counting toward MAX_REGISTERED_CLIENTS. Existing rows start that clock now.
UPDATE public_mcp_auth.records SET expires_at = now() + interval '90 days'
WHERE kind = 'client' AND expires_at IS NULL;
