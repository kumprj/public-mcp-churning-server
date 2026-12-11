#!/usr/bin/env bash
# Kill switches for a public server. Run from the repo root on the server machine (Git Bash works):
#
#   bash scripts/user-access.sh list                 # signed-in accounts and their status
#   bash scripts/user-access.sh disable you@x.com    # block one person now: refuse sign-in, end live connections
#   bash scripts/user-access.sh enable you@x.com     # undo
#   bash scripts/user-access.sh digest on you@x.com  # subscribe/unsubscribe a signed-in account to daily digest
#   bash scripts/user-access.sh digest off you@x.com
#   bash scripts/user-access.sh signups close        # stop new accounts (existing ones keep working)
#   bash scripts/user-access.sh signups open
#
# disable/enable act on this server's database first, which alone cuts off access here. If the AWS CLI is set
# up, they also disable or enable the person in Cognito. signups needs the AWS CLI.

set -euo pipefail
# shellcheck source=scripts/_db.sh
source "$(dirname "${BASH_SOURCE[0]}")/_db.sh"

STACK="${COGNITO_STACK:-churning-mcp-auth}"
REGION="${AWS_REGION:-us-east-1}"

usage() { sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 2; }

have_aws() { command -v aws >/dev/null 2>&1 && aws sts get-caller-identity >/dev/null 2>&1; }

# cognito ACTION EMAIL: admin-disable-user / admin-enable-user for every Cognito user with that email.
cognito() {
  local action="$1" email="$2" pool names name
  pool="$(env_value COGNITO_USER_POOL_ID)"
  if [[ -z "$pool" ]] || ! have_aws; then
    echo "  Cognito: skipped (no AWS CLI or COGNITO_USER_POOL_ID); access to this server is already changed."
    return
  fi
  names="$(aws cognito-idp list-users --region "$REGION" --user-pool-id "$pool" \
    --filter "email = \"$email\"" --query 'Users[].Username' --output text | tr -d '\r')"
  if [[ -z "$names" || "$names" == "None" ]]; then
    echo "  Cognito: no user with that email."
    return
  fi
  for name in $names; do
    aws cognito-idp "admin-$action-user" --region "$REGION" --user-pool-id "$pool" --username "$name"
    if [[ "$action" == disable ]]; then
      aws cognito-idp admin-user-global-sign-out --region "$REGION" --user-pool-id "$pool" --username "$name"
    fi
  done
  ok "Cognito: ${action}d."
}

valid_email() {
  # Quotes and backslashes are refused because the address is embedded in a Cognito filter string.
  case "$1" in "" | *[[:space:]\"\'\\]*) fail "Give a plain email address." ;; esac
  [[ "$1" == ?*@?* ]] || fail "Give a plain email address."
}

case "${1:-}" in
  list)
    require_db
    printf '\n  %-36s %-12s %-12s %-8s %s\n' EMAIL "SIGNED UP" "LAST LOGIN" DIGEST STATUS
    sql "SELECT coalesce(email, '(no email)'), to_char(created_at, 'YYYY-MM-DD'), to_char(last_login_at, 'YYYY-MM-DD'),
           CASE WHEN digest_enabled THEN 'on' ELSE 'off' END,
           CASE WHEN disabled_at IS NULL THEN 'active' ELSE 'disabled ' || to_char(disabled_at, 'YYYY-MM-DD') END
         FROM public_mcp_auth.users ORDER BY created_at;" |
      while IFS='|' read -r email created last digest status; do
        printf '  %-36s %-12s %-12s %-8s %s\n' "$email" "$created" "$last" "$digest" "$status"
      done
    total="$(sql "SELECT count(*) FROM public_mcp_auth.users;")"
    printf '\n  %s account(s)\n' "$total"
    ;;

  digest)
    require_db
    state="${2:-}"; email="${3:-}"
    case "$state" in on) value=true ;; off) value=false ;; *) usage ;; esac
    valid_email "$email"
    users="$(sql "WITH u AS (
        UPDATE public_mcp_auth.users SET digest_enabled = :val::boolean
        WHERE lower(email) = lower(:'email') AND email IS NOT NULL
        RETURNING 1
      ) SELECT count(*) FROM u;" "val=$value" "email=$email")"
    [[ "$users" != 0 ]] || fail "No signed-in account with email $email."
    ok "Updated $users account(s): daily digest is now $state."
    ;;

  disable)
    require_db
    email="${2:-}"; valid_email "$email"
    found="$(sql "SELECT count(*) FROM public_mcp_auth.users WHERE lower(email) = lower(:'email');" "email=$email")"
    [[ "$found" != 0 ]] || fail "No signed-in account with email $email."
    read -r -p "  Disable $email? They're signed out of every app now and can't sign back in. [y/N] " answer
    [[ "$answer" =~ ^[Yy] ]] || { echo "  Cancelled; nothing changed."; exit 0; }
    result="$(sql "WITH u AS (
        UPDATE public_mcp_auth.users SET disabled_at = coalesce(disabled_at, now())
        WHERE lower(email) = lower(:'email') RETURNING owner
      ), d AS (
        DELETE FROM public_mcp_auth.records r USING u
        WHERE r.kind IN ('access', 'refresh', 'code') AND r.data->>'subject' = u.owner RETURNING 1
      )
      SELECT (SELECT count(*) FROM u) || '|' || (SELECT count(*) FROM d);" "email=$email")"
    IFS='|' read -r users tokens <<< "$result"
    ok "Disabled $users account(s) and revoked $tokens token(s). Their saved data is kept."
    cognito disable "$email"
    ;;

  enable)
    require_db
    email="${2:-}"; valid_email "$email"
    users="$(sql "WITH u AS (UPDATE public_mcp_auth.users SET disabled_at = NULL
        WHERE lower(email) = lower(:'email') RETURNING 1) SELECT count(*) FROM u;" "email=$email")"
    [[ "$users" != 0 ]] || fail "No signed-in account with email $email."
    ok "Enabled $users account(s). They can sign in again."
    cognito enable "$email"
    ;;

  signups)
    state="${2:-}"
    case "$state" in open) value=true ;; close) value=false ;; *) usage ;; esac
    have_aws || fail "The AWS CLI isn't set up on this machine (aws sts get-caller-identity failed)."
    echo "  Updating stack $STACK so sign-ups are ${state/close/closed}..."
    if ! output="$(aws cloudformation update-stack --region "$REGION" --stack-name "$STACK" --use-previous-template \
      --capabilities CAPABILITY_IAM --parameters \
      ParameterKey=DomainPrefix,UsePreviousValue=true ParameterKey=CallbackHost,UsePreviousValue=true \
      ParameterKey=AdditionalCallbackHost,UsePreviousValue=true \
      ParameterKey=GoogleClientId,UsePreviousValue=true ParameterKey=GoogleClientSecret,UsePreviousValue=true \
      "ParameterKey=SignUpsOpen,ParameterValue=$value" 2>&1)"; then
      if [[ "$output" == *"No updates are to be performed"* ]]; then
        ok "Sign-ups were already ${state/close/closed}."
        exit 0
      fi
      fail "Stack update failed: $output"
    fi
    aws cloudformation wait stack-update-complete --region "$REGION" --stack-name "$STACK" ||
      fail "The stack update didn't complete; check CloudFormation events for $STACK."
    ok "Sign-ups are now ${state/close/closed}. Existing accounts are unaffected."
    ;;

  *) usage ;;
esac
