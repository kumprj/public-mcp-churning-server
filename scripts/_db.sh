# Shared helpers for the admin scripts in this folder; sourced, not run. Works on Git Bash and macOS bash 3.2.
# Expects ../churning-mcp next to this repo with its Postgres running in Docker Compose.

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND="$(cd "$REPO/.." && pwd)/churning-mcp"
ENV_FILE="$REPO/.env"

# lines VAR: read stdin into array VAR, one element per line (bash 3.2 has no mapfile).
lines() {
  local _line
  eval "$1=()"
  while IFS= read -r _line; do
    if [[ -n "$_line" ]]; then eval "$1+=(\"\$_line\")"; fi
  done
  return 0
}

fail() { printf '  \033[31mx %s\033[0m\n' "$1" >&2; exit 1; }
ok() { printf '  \033[32m%s\033[0m\n' "$1"; }

# sql "SQL" [name=value ...]: values travel as psql variables, quoted by psql (:'name'), never spliced into SQL.
# Runs as the database superuser inside the container.
sql() {
  local query="$1"; shift
  local args=(compose exec -T postgres psql -U churning -d churning -X -q -At -F '|' -v ON_ERROR_STOP=1)
  local pair
  for pair in "$@"; do args+=(-v "$pair"); done
  # Docker on Windows returns CRLF line endings.
  (cd "$BACKEND" && printf '%s\n' "$query" | docker "${args[@]}" | tr -d '\r') ||
    fail "Database command failed (is the churning-mcp Postgres container running?)"
}

# pick WHAT ITEM...: echoes the chosen item; auto-picks when there is only one. Menus show text before the first |.
pick() {
  local what="$1"; shift
  local items=("$@") i choice
  if (( ${#items[@]} == 1 )); then
    printf '  Using the only %s: %s\n' "$what" "${items[0]%%|*}" >&2
    printf '%s' "${items[0]}"
    return
  fi
  for i in "${!items[@]}"; do printf '  [%d] %s\n' "$((i + 1))" "${items[i]%%|*}" >&2; done
  read -r -p "  Which $what? (number) " choice
  [[ "$choice" =~ ^[0-9]+$ ]] && (( choice >= 1 && choice <= ${#items[@]} )) || fail "No such choice."
  printf '%s' "${items[choice - 1]}"
}

# env_value KEY: the value of KEY in .env (last occurrence), quotes stripped; empty if unset.
env_value() {
  local line
  line="$(grep -E "^$1=" "$ENV_FILE" | tail -n1 || true)"
  line="${line#*=}"
  line="${line%\"}"; line="${line#\"}"; line="${line%\'}"; line="${line#\'}"
  printf '%s' "$line" | tr -d '\r'
}

require_db() {
  [[ -f "$BACKEND/docker-compose.yml" ]] || fail "Expected the backend at $BACKEND"
  [[ -f "$ENV_FILE" ]] || fail "No .env found at $ENV_FILE"
  command -v docker >/dev/null || fail "docker is not on PATH"
}
