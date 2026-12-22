#!/usr/bin/env bash
# Point a signed-in (OAuth) user at an existing secret-link portfolio, so both reach the same cards, balances and inquiries.
#
# Run from the repo root on the server machine (Git Bash works):
#   bash scripts/link-portfolio.sh
#   bash scripts/link-portfolio.sh friend@gmail.com friend     # skip the menus
#
# Expects ../churning-mcp next to this repo with its Postgres running in Docker Compose. Reads only the owner
# names from MCP_SECRET_SLUGS in .env, never the secrets. Refuses to switch if the sign-in already has cards,
# balances or inquiries of its own (they would be hidden), and asks before changing anything. The change is one transaction.

set -euo pipefail

EMAIL_ARG="${1:-}"
OWNER_ARG="${2:-}"
# shellcheck source=scripts/_db.sh
source "$(dirname "${BASH_SOURCE[0]}")/_db.sh"
require_db

printf '\n\033[36mLink a sign-in to an existing portfolio\033[0m\n\n'

# 1. The signed-in user. Rows are "label|owner|email" so menus can show the label.
# Capture first: a failure inside `< <(...)` would not stop the script.
out="$(sql "SELECT coalesce(email, '(no email)') || '  (signed up ' || to_char(created_at, 'YYYY-MM-DD')
  || ', currently ' || owner || ')', owner, coalesce(email, '') FROM public_mcp_auth.users ORDER BY created_at;")"
lines users <<< "$out"
(( ${#users[@]} )) || fail "Nobody has signed in yet. Connect once in Claude, then re-run."
if [[ -n "$EMAIL_ARG" ]]; then
  wanted="$(printf '%s' "$EMAIL_ARG" | tr '[:upper:]' '[:lower:]')"
  matched=()
  for row in "${users[@]}"; do
    email="$(printf '%s' "${row##*|}" | tr '[:upper:]' '[:lower:]')"
    if [[ "$email" == "$wanted" ]]; then matched+=("$row"); fi
  done
  (( ${#matched[@]} )) || fail "No signed-in user with email $EMAIL_ARG."
  users=("${matched[@]}")
fi
echo "Signed-in users:"
user="$(pick 'signed-in user' "${users[@]}")"
IFS='|' read -r _ from_owner user_email <<< "$user"

# 2. The secret-link owner to adopt (names only; the JSON is parsed by the repo's own Python).
slugs_line="$(grep -E '^MCP_SECRET_SLUGS=' "$ENV_FILE" | tail -n1 || true)"
if [[ -n "$slugs_line" ]]; then
  out="$(cd "$REPO" && SLUGS="${slugs_line#MCP_SECRET_SLUGS=}" uv run --no-sync python -I -c '
import json, os
raw = os.environ["SLUGS"].strip().strip("\x27\"")
print("\n".join(json.loads(raw)))' | tr -d '\r')" || fail "Could not read the names in MCP_SECRET_SLUGS."
  [[ -n "$out" ]] || fail "MCP_SECRET_SLUGS has no names."
  lines names <<< "$out"
elif grep -qE '^MCP_SECRET_SLUG=.+' "$ENV_FILE"; then
  names=(single)
else
  fail "No MCP_SECRET_SLUGS or MCP_SECRET_SLUG in .env, so there is no secret-link portfolio to adopt."
fi
if [[ -n "$OWNER_ARG" ]]; then
  printf '%s\n' "${names[@]}" | grep -qxF -- "$OWNER_ARG" || fail "'$OWNER_ARG' is not a secret-link name in .env."
  names=("$OWNER_ARG")
fi
printf '\nSecret-link portfolios:\n'
target="$(pick 'portfolio' "${names[@]}")"

if [[ "$from_owner" == "$target" ]]; then
  printf '\n  \033[32mAlready linked: %s uses the %s portfolio. Nothing to do.\033[0m\n' "$user_email" "$target"
  exit 0
fi

# 3. Safety checks.
count() { sql "SELECT (SELECT count(*) FROM cards WHERE owner = :'o') || '|' ||
  (SELECT count(*) FROM point_balances WHERE owner = :'o') || '|' ||
  (SELECT count(*) FROM inquiries WHERE owner = :'o');" "o=$1"; }
from_counts="$(count "$from_owner")"
to_counts="$(count "$target")"
IFS='|' read -r from_cards from_balances from_inquiries <<< "$from_counts"
IFS='|' read -r to_cards to_balances to_inquiries <<< "$to_counts"
[[ "$from_cards$from_balances$from_inquiries$to_cards$to_balances$to_inquiries" =~ ^[0-9]+$ ]] || fail "Unexpected count result from the database."
if (( from_cards > 0 || from_balances > 0 || from_inquiries > 0 )); then
  fail "The sign-in already has $from_cards card(s), $from_balances balance(s) and $from_inquiries inquiries of its own; switching would hide them. Not changing anything."
fi
taken="$(sql "SELECT string_agg(coalesce(email, '(no email)'), ', ') FROM public_mcp_auth.users WHERE owner = :'o';" "o=$target")"
[[ -z "$taken" ]] || fail "The '$target' portfolio is already used by another sign-in ($taken)."

# 4. Confirm and switch.
printf '\n  \033[33m%s will see the %s portfolio: %s card(s), %s balance(s), %s inquiries.\033[0m\n' \
  "$user_email" "$target" "$to_cards" "$to_balances" "$to_inquiries"
echo "  The secret link keeps working; both reach the same data."
read -r -p "  Link them? [y/N] " answer
[[ "$answer" =~ ^[Yy] ]] || { echo "  Cancelled; nothing changed."; exit 0; }

updated="$(sql "BEGIN;
UPDATE public_mcp_auth.users SET owner = :'to' WHERE owner = :'from' RETURNING owner;
COMMIT;" "from=$from_owner" "to=$target")"
# Exactly one returned row equal to the new owner (tolerates psql status lines around it).
[[ "$(printf '%s\n' "$updated" | grep -cxF -- "$target")" == 1 ]] ||
  fail "Expected to update exactly one user; re-run this script to see the current state before retrying."

printf "\n  \033[32mLinked. Reconnect the Churning connector in Claude (or wait up to an hour), then ask 'What cards do I have?'\033[0m\n"
