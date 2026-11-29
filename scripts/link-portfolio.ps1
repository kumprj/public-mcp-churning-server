<#
.SYNOPSIS
  Point a signed-in (OAuth) user at an existing secret-link portfolio, so both reach the same cards and balances.

.DESCRIPTION
  Run from anywhere on the server machine; expects ../churning-mcp next to this repo with its Postgres running in
  Docker Compose. Reads only the owner names from MCP_SECRET_SLUGS in .env, never the secrets. Refuses to switch if
  the signed-in user already has cards or balances of its own (they would be hidden), and asks before changing
  anything. The change is a single UPDATE in one transaction.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\link-portfolio.ps1
  powershell -ExecutionPolicy Bypass -File scripts\link-portfolio.ps1 -Email friend@gmail.com -Owner friend
#>
param(
    [string]$Email,
    [string]$Owner
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$backend = Join-Path (Split-Path -Parent $repo) 'churning-mcp'

function Fail([string]$Message) {
    Write-Host "  x $Message" -ForegroundColor Red
    exit 1
}

function Invoke-Sql([string]$Sql, [hashtable]$Vars = @{}) {
    # Values travel as psql variables and are quoted by psql (:'name'), never spliced into the SQL text.
    $psqlArgs = @('compose', 'exec', '-T', 'postgres', 'psql', '-U', 'churning', '-d', 'churning',
        '-X', '-q', '-At', '-F', '|', '-v', 'ON_ERROR_STOP=1')
    foreach ($key in $Vars.Keys) { $psqlArgs += @('-v', "$key=$($Vars[$key])") }
    Push-Location $backend
    try {
        $output = $Sql | & docker @psqlArgs
        if ($LASTEXITCODE -ne 0) { Fail "Database command failed (is the churning-mcp Postgres container running?)" }
    } finally {
        Pop-Location
    }
    return @($output | Where-Object { $_ -ne '' })
}

function Select-One([string]$What, [object[]]$Items, [scriptblock]$Label) {
    if ($Items.Count -eq 1) {
        Write-Host "  Using the only $What`: $(& $Label $Items[0])"
        return $Items[0]
    }
    for ($i = 0; $i -lt $Items.Count; $i++) { Write-Host ("  [{0}] {1}" -f ($i + 1), (& $Label $Items[$i])) }
    $choice = Read-Host "  Which $What? (number)"
    $index = 0
    if (-not [int]::TryParse($choice, [ref]$index) -or $index -lt 1 -or $index -gt $Items.Count) { Fail "No such choice." }
    return $Items[$index - 1]
}

if (-not (Test-Path (Join-Path $backend 'docker-compose.yml'))) { Fail "Expected the backend at $backend" }
$envFile = Join-Path $repo '.env'
if (-not (Test-Path $envFile)) { Fail "No .env found at $envFile" }

Write-Host ""
Write-Host "Link a sign-in to an existing portfolio" -ForegroundColor Cyan
Write-Host ""

# 1. The signed-in user.
$users = Invoke-Sql "SELECT owner, coalesce(email, '(no email)'), to_char(created_at, 'YYYY-MM-DD') FROM public_mcp_auth.users ORDER BY created_at;" |
    ForEach-Object { $p = $_ -split '\|', 3; [pscustomobject]@{ Owner = $p[0]; Email = $p[1]; Created = $p[2] } }
if (-not $users) { Fail "Nobody has signed in yet. Connect once in Claude, then re-run." }
if ($Email) {
    $users = @($users | Where-Object { $_.Email -ieq $Email })
    if (-not $users) { Fail "No signed-in user with email $Email." }
}
Write-Host "Signed-in users:"
$user = Select-One 'signed-in user' @($users) { param($u) "$($u.Email)  (signed up $($u.Created), currently $($u.Owner))" }

# 2. The secret-link owner to adopt.
$line = Get-Content $envFile | Where-Object { $_ -match '^MCP_SECRET_SLUGS=' } | Select-Object -Last 1
if ($line) {
    $json = ($line -replace '^MCP_SECRET_SLUGS=', '').Trim().Trim("'").Trim('"')
    $names = @(($json | ConvertFrom-Json).PSObject.Properties.Name)
} elseif (Get-Content $envFile | Where-Object { $_ -match '^MCP_SECRET_SLUG=.+' }) {
    $names = @('single')
} else {
    Fail "No MCP_SECRET_SLUGS or MCP_SECRET_SLUG in .env, so there is no secret-link portfolio to adopt."
}
if ($Owner) {
    if ($names -notcontains $Owner) { Fail "'$Owner' is not a secret-link name in .env." }
    $names = @($Owner)
}
Write-Host ""
Write-Host "Secret-link portfolios:"
$target = Select-One 'portfolio' $names { param($n) $n }

if ($user.Owner -eq $target) {
    Write-Host ""
    Write-Host "  Already linked: $($user.Email) uses the '$target' portfolio. Nothing to do." -ForegroundColor Green
    exit 0
}

# 3. Safety checks.
$counts = Invoke-Sql @"
SELECT o.owner,
       (SELECT count(*) FROM cards c WHERE c.owner = o.owner),
       (SELECT count(*) FROM point_balances b WHERE b.owner = o.owner)
FROM (VALUES (:'from'), (:'to')) AS o(owner);
"@ @{ from = $user.Owner; to = $target } |
    ForEach-Object { $p = $_ -split '\|'; [pscustomobject]@{ Owner = $p[0]; Cards = [int]$p[1]; Balances = [int]$p[2] } }
$fromCounts = $counts | Where-Object { $_.Owner -eq $user.Owner }
$toCounts = $counts | Where-Object { $_.Owner -eq $target }
if ($fromCounts.Cards -gt 0 -or $fromCounts.Balances -gt 0) {
    Fail ("The sign-in already has {0} card(s) and {1} balance(s) of its own; switching would hide them. Not changing anything." -f $fromCounts.Cards, $fromCounts.Balances)
}
$taken = Invoke-Sql "SELECT email FROM public_mcp_auth.users WHERE owner = :'to';" @{ to = $target }
if ($taken) { Fail "The '$target' portfolio is already used by another sign-in ($($taken -join ', '))." }

# 4. Confirm and switch.
Write-Host ""
Write-Host ("  {0} will see the '{1}' portfolio: {2} card(s), {3} balance(s)." -f $user.Email, $target, $toCounts.Cards, $toCounts.Balances) -ForegroundColor Yellow
Write-Host "  The secret link keeps working; both reach the same data."
$answer = Read-Host "  Link them? [y/N]"
if ($answer -notmatch '^[Yy]') { Write-Host "  Cancelled; nothing changed."; exit 0 }

$updated = Invoke-Sql @"
BEGIN;
UPDATE public_mcp_auth.users SET owner = :'to' WHERE owner = :'from' RETURNING owner;
COMMIT;
"@ @{ from = $user.Owner; to = $target }
if (@($updated).Count -ne 1) { Fail "Expected to update exactly one user; the transaction did not apply as expected." }

Write-Host ""
Write-Host "  Linked. Reconnect the Churning connector in Claude (or wait up to an hour), then ask 'What cards do I have?'" -ForegroundColor Green
