# 07 Data, migrations, and database access

## Ownership

The adapter owns only the `public_mcp_auth` schema. It reads and writes backend tables (`cards`,
`point_balances`, `programs`, research tables) through the backend's API or plain SQL, under the `public_mcp`
role's grants. Backend schema changes belong in `churning-mcp`.

## `public_mcp_auth` schema

| Table | Key | Columns | Notes |
|---|---|---|---|
| `users` | `owner` | `cognito_sub` (unique), `email`, `created_at`, `last_login_at`, `disabled_at`, `digest_enabled` (default false) | One row per signed-in person. |
| `records` | (`kind`, `key_hash`) | `data` jsonb, `expires_at`, `created_at` | `kind` ∈ client, pending, code, access, refresh. |
| `digest_sent` | (`owner`, `url`) | `sent_at` | FK to `users`, cascade delete. |
| `digest_tokens` | `token_hash` | `owner`, `expires_at`, `created_at` | FK to `users`, cascade delete. |
| `schema_migrations` | `name` | `applied_at` | Created by the migrator. |

| ID | Requirement | Verified by |
|---|---|---|
| DATA-001 | `users.owner` MUST be an opaque key, not derived from email or Cognito subject, so an operator can point an identity at an existing secret-link owner with one `UPDATE`. | `test_oauth.py` |
| DATA-002 | Every bearer secret (authorization code, access/refresh token, login state, client ID key, unsubscribe token) MUST be stored only as a SHA-256 hex hash. | `test_oauth.py`, `test_digest.py` |
| DATA-003 | Email MUST be stored for support and digest delivery only, and never returned by a tool. | `test_digest.py` |

## Migrations

| ID | Requirement | Verified by |
|---|---|---|
| DATA-010 | `public-mcp-migrate` MUST apply unapplied `src/public_mcp/migrations/NNN_name.sql` files in filename order, in one transaction, under `pg_advisory_xact_lock(hashtext('public_mcp.migrate'))`, recording each in `schema_migrations`. | `test_oauth.py` |
| DATA-011 | The migrator MUST skip `CREATE SCHEMA` when the schema exists, so the schema-owning `public_mcp` role can migrate without database-level CREATE. | `test_oauth.py` |
| DATA-012 | Applied migrations MUST NOT be edited; changes go in a new file. | Review |

Current migrations: `001_oauth`, `002_disabled_users`, `003_digest_subscriptions`, `004_client_idle_expiry`, `005_digest_sent_pruning`.

## Database role (`scripts/create-db-role.sh`)

| ID | Requirement | Verified by |
|---|---|---|
| DATA-020 | The server MUST connect as `public_mcp`: login, no superuser/createdb/createrole/replication/bypassrls, connection limit 20, `statement_timeout` 15 s, idle-in-transaction timeout 30 s, lock timeout 5 s. | `test_backend_contract.py`, script self-check |
| DATA-021 | Grants: SELECT on backend `public` tables except `PERSONAL_TABLES` (transactions, transaction_imports, credit_reports, credit_report_accounts, digest_sent, pipeline_jobs, schema_migrations, search_misses, assessment_batches, assessment_failures); INSERT/UPDATE on `cards`, `point_balances`; DELETE on `cards`; INSERT/DELETE on `inquiries`; INSERT-only on `search_misses` and `content_reports`; ownership of `public_mcp_auth`. | `test_backend_contract.py` |
| DATA-022 | The script MUST be idempotent, pass values to SQL only as psql variables, and with `--rotate` issue a new 32-byte URL-safe password and update `.env`. | Review |
| DATA-023 | A new backend research table MUST be followed by re-running the script; a new personal table MUST be added to `PERSONAL_TABLES`. | Review |

## Connection pools (`db_pool.py`)

| ID | Requirement | Verified by |
|---|---|---|
| DATA-030 | A process MUST hold at most three pools (auth store, read-only, read-write) of `DB_POOL_SIZE` (default 2) connections each, so 3×2 plus 4 research connections leaves room for a second instance within the role's 20. | `test_db_pool.py` |
| DATA-031 | Pools MUST open connections lazily, wait up to 10 s for a free one (then raise `OperationalError`), retire connections after 30 min lifetime or 5 min idle, and roll back any connection returned mid-transaction. | `test_db_pool.py` |
| DATA-032 | A borrowed connection MUST commit on clean exit and roll back on error; it MUST be discarded on `OperationalError`/`InterfaceError` or failed rollback/commit. | `test_db_pool.py` |
| DATA-033 | Shared pools MUST be keyed by (`connect` callable, `read_only`) and closed together by `close_all_pools` on shutdown. | `test_db_pool.py` |
