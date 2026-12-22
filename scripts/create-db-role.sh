#!/usr/bin/env bash
# Give this server its own least-privilege Postgres role, so a bug or compromise here can't read personal backend
# data (transactions, credit reports), alter research data, or tie up the database. Run from the repo root on the
# server machine (Git Bash works), then restart the server:
#
#   bash scripts/create-db-role.sh            # create the role (or refresh its grants), point .env at it
#   bash scripts/create-db-role.sh --rotate   # also issue a new password
#
# Safe to re-run: it re-applies grants (do this after backend migrations add research tables). The role gets:
#   read-only access to backend tables, except the personal ones below; insert/update on cards and
#   point_balances, and delete on cards (card_credits rows cascade as the table owner); insert/delete on inquiries;
#   insert-only on search_misses
#   (it can't read the miss log back) and insert on content_reports (user reports); ownership of the
#   public_mcp_auth schema (so public-mcp-migrate keeps working);
#   a 15s statement timeout, 30s idle-in-transaction timeout, 5s lock timeout, and at most 20 connections.

set -euo pipefail
# shellcheck source=scripts/_db.sh
source "$(dirname "${BASH_SOURCE[0]}")/_db.sh"
require_db

ROLE=public_mcp
# Backend tables this server never needs: personal finance data and pipeline internals.
PERSONAL_TABLES="transactions transaction_imports credit_reports credit_report_accounts digest_sent pipeline_jobs schema_migrations search_misses assessment_batches assessment_failures"
ROTATE=false
[[ "${1:-}" == "--rotate" ]] && ROTATE=true

current_url="$(env_value DATABASE_URL)"
[[ -n "$current_url" ]] || fail "DATABASE_URL is not set in .env."

exists="$(sql "SELECT count(*) FROM pg_roles WHERE rolname = :'role';" "role=$ROLE")"
password=""
if [[ "$exists" == 0 || "$ROTATE" == true ]]; then
  # URL-safe, so it can sit in DATABASE_URL without escaping.
  password="$(cd "$REPO" && uv run --no-sync python -I -c 'import secrets; print(secrets.token_urlsafe(32))' | tr -d '\r')"
  [[ ${#password} -ge 32 ]] || fail "Could not generate a password."
fi

echo ""
if [[ "$exists" == 0 ]]; then
  echo "  Creating role $ROLE and applying grants..."
else
  echo "  Role $ROLE exists; re-applying grants${password:+ and rotating its password}..."
fi

personal_array="{$(echo "$PERSONAL_TABLES" | tr ' ' ',')}"
sql "
SELECT format('CREATE ROLE %I', :'role') WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'role') \\gexec
ALTER ROLE :\"role\" WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 20;
ALTER ROLE :\"role\" SET statement_timeout = '15s';
ALTER ROLE :\"role\" SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE :\"role\" SET lock_timeout = '5s';
SELECT format('GRANT CONNECT ON DATABASE %I TO %I', current_database(), :'role') \\gexec
GRANT USAGE ON SCHEMA public TO :\"role\";
REVOKE CREATE ON SCHEMA public FROM :\"role\";
GRANT SELECT ON ALL TABLES IN SCHEMA public TO :\"role\";
SELECT format('REVOKE ALL ON TABLE public.%I FROM %I', tablename, :'role')
  FROM pg_tables WHERE schemaname = 'public' AND tablename = ANY (:'personal'::text[]) \\gexec
GRANT INSERT, UPDATE ON public.cards, public.point_balances TO :\"role\";
GRANT DELETE ON public.cards TO :\"role\";
GRANT INSERT, DELETE ON public.inquiries TO :\"role\";
SELECT format('GRANT INSERT ON public.search_misses TO %I', :'role')
  WHERE to_regclass('public.search_misses') IS NOT NULL \\gexec
SELECT format('GRANT INSERT ON public.content_reports TO %I', :'role')
  WHERE to_regclass('public.content_reports') IS NOT NULL \\gexec
SELECT format('GRANT USAGE ON SEQUENCE %s TO %I', pg_get_serial_sequence('public.' || t, 'id'), :'role')
  FROM unnest(ARRAY['search_misses', 'content_reports']) AS t WHERE to_regclass('public.' || t) IS NOT NULL \\gexec
SELECT format('GRANT USAGE ON SEQUENCE %s TO %I', pg_get_serial_sequence('public.cards', 'id'), :'role')
  WHERE pg_get_serial_sequence('public.cards', 'id') IS NOT NULL \\gexec
SELECT format('GRANT USAGE ON SEQUENCE %s TO %I', pg_get_serial_sequence('public.inquiries', 'id'), :'role') \\gexec
SELECT format('ALTER SCHEMA public_mcp_auth OWNER TO %I', :'role')
  FROM pg_namespace WHERE nspname = 'public_mcp_auth' \\gexec
SELECT format('ALTER TABLE public_mcp_auth.%I OWNER TO %I', tablename, :'role')
  FROM pg_tables WHERE schemaname = 'public_mcp_auth' \\gexec
" "role=$ROLE" "personal=$personal_array" >/dev/null

if [[ -n "$password" ]]; then
  sql "ALTER ROLE :\"role\" WITH PASSWORD :'password';" "role=$ROLE" "password=$password" >/dev/null
fi

# Verify over TCP with the password, the way the server connects. Personal tables must be refused.
check_url="$current_url"
if [[ -n "$password" ]]; then
  check_url="$(cd "$REPO" && URL="$current_url" ROLE="$ROLE" PW="$password" uv run --no-sync python -I -c '
import os
from urllib.parse import urlsplit, urlunsplit
parts = urlsplit(os.environ["URL"])
host = parts.hostname + (":" + str(parts.port) if parts.port else "")
netloc = os.environ["ROLE"] + ":" + os.environ["PW"] + "@" + host
print(urlunsplit(parts._replace(netloc=netloc)))' | tr -d '\r')"
  [[ "$check_url" == postgres*"//$ROLE:"* ]] || fail "Could not build the new DATABASE_URL."
fi
container_url="$(printf '%s' "$check_url" | sed -E 's#@(localhost|127\.0\.0\.1|\[::1\])(:[0-9]+)?/#@127.0.0.1:5432/#')"
probe() {
  (cd "$BACKEND" && printf '%s\n' "$1" | docker compose exec -T postgres psql "$container_url" -X -q -At 2>&1 | tr -d '\r')
}
if [[ -n "$password" || "$current_url" == *"//$ROLE:"* ]]; then
  [[ "$(probe "SELECT count(*) >= 0 FROM cards;")" == t ]] || fail "The new role can't read cards; grants didn't apply."
  [[ "$(probe "SELECT current_setting('statement_timeout');")" == 15s ]] || fail "statement_timeout isn't set."
  if [[ "$(sql "SELECT to_regclass('public.transactions') IS NOT NULL;")" == t ]]; then
    [[ "$(probe "SELECT 1 FROM transactions LIMIT 1;")" == *"permission denied"* ]] ||
      fail "The new role can read transactions; refusing to switch .env."
  fi
  ok "Verified: reads research and portfolio tables, refused personal tables, 15s statement timeout."
fi

if [[ -n "$password" ]]; then
  backup="$ENV_FILE.bak-$(date +%Y%m%d-%H%M%S)"
  cp "$ENV_FILE" "$backup"
  chmod 600 "$backup" 2>/dev/null || true
  tmp="$(mktemp)"
  grep -vE '^DATABASE_URL=' "$ENV_FILE" > "$tmp" || true
  printf 'DATABASE_URL=%s\n' "$check_url" >> "$tmp"
  cat "$tmp" > "$ENV_FILE"
  rm -f "$tmp"
  ok "Pointed DATABASE_URL in .env at $ROLE (previous .env saved as $(basename "$backup"); delete it once things work)."
  echo "  Restart the server to use the new role."
elif [[ "$current_url" == *"//$ROLE:"* ]]; then
  ok "Grants refreshed. The password and .env are unchanged."
else
  ok "Grants refreshed, but .env still connects as another role."
  echo "  Re-run with --rotate to give $ROLE a new password and point .env at it."
fi
