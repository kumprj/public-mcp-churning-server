-- public-mcp-digest --send now deletes digest_sent rows older than digest.SENT_RETENTION_DAYS on every run;
-- without this index each prune would scan the whole table.
CREATE INDEX IF NOT EXISTS digest_sent_sent_at_idx ON public_mcp_auth.digest_sent (sent_at);
