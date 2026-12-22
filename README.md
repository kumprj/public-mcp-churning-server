# Public Churning MCP

Credit card rewards guidance that accounts for the cards you already have. Connect
this MCP server to your AI app, tell the assistant about your cards, and it will use
them when you ask about your next card, annual fees, bonuses, or rewards.

Without a saved portfolio, answers rely on general research and what you say in the
conversation. With one, the assistant checks your cards, opening dates, and fees
first, so it won't suggest a card you already have and can point out missing
eligibility details. It can't guarantee approval or bonuses.

Connect with the shared MCP URL and sign in with Google or email. You no longer need
a personal invite URL. There's nothing to install: [Getting started](#getting-started)
takes about five minutes. Never post card details in public issues.

## Getting started

Five steps, about five minutes. Nothing to install.

1. [Get the connector URL](#1-get-the-connector-url)
2. [Connect your app](#2-connect-your-app)
3. [Check it works](#3-check-it-works)
4. [Try a first command](#4-try-a-first-command)
5. [Add your cards (optional)](#5-add-your-cards-optional)

### 1. Get the connector URL

Copy the shared URL from the [connection page](https://kumprj.github.io/public-mcp-churning-server/):
`https://churning-mcp.tailc8bd7b.ts.net/mcp`. Everyone who signs in uses the same URL;
your Google or email sign-in determines which saved cards and points you can access.

If you were sent a personal secret link earlier, it still works at the older
`https://robbie-desktop.tailc8bd7b.ts.net/<secret>/mcp` address. Keep using it, and never share it.

### 2. Connect your app

Paste the **whole URL** as a custom connector (some apps say "MCP server"). Choose
**OAuth** or **Sign in** if asked. Your app opens a browser to sign in with Google or
create an account with email and a password.

| App | Plan | Where to paste the URL |
| --- | --- | --- |
| **Claude** (verified) | Free plan includes 1 custom connector | **Customize → Connectors → Add custom connector**. Choose **Sign in now** and **Use Claude's published identity**. |
| Gemini | Personal US account, 18+, History on | gemini.google.com: **Settings → Connected Apps → Add a custom app**. See [Gemini tip](#gemini-answers-from-my-email-instead). |
| ChatGPT | Pro (read/fetch); Business or Enterprise/Edu (full MCP) | On the web: **Plugins → Add custom MCP server**, then choose OAuth. |
| Perplexity | Pro, Max, or Enterprise | Add a remote MCP connector with OAuth; on Mac: **Plugins → Add custom → Connector → Add MCP connector**. |
| Other MCP apps | Varies | Add the URL as a remote Streamable HTTP MCP server and sign in when prompted. |

Claude sign-in has been tested. ChatGPT, Gemini, and Perplexity sign-in still need
live verification. Menus change, so check the app's help pages if a step doesn't match.

### 3. Check it works

Make sure the **Churning** connector is switched on for the chat (most apps have a
toggle in the chat bar or tools menu), then send:

> **What can you do with the Churning connector?**

The assistant should describe card research, your portfolio and points tools. If it
answers from general knowledge or searches the web instead, see
[Troubleshooting](#troubleshooting).

### 4. Try a first command

Connecting doesn't send anything; you can ask research questions right away. Type one
of these, or pick it from the app's prompt menu if it shows one (many mobile apps don't;
typing works just as well):

| Type this | Prompt menu name | What happens |
| --- | --- | --- |
| Help me get started with card rewards research. | Get started | A short welcome, then a choice of what to do next. |
| Help me add my cards to my portfolio. | Set up my portfolio | Checks what's saved, then collects new cards. |
| Based on my portfolio, which card should I consider next? | Explore my next card | Combines your cards, goals, and current research. |
| Help me compare this points redemption with paying cash. | Evaluate a points redemption | Collects prices, points, and fees to compare. |

The assistant answers your question first and suggests adding a portfolio only when it
would help: at most once per conversation, and not after you decline.

### 5. Add your cards (optional)

Describe your cards in plain English. Ballpark answers are fine, and the assistant
looks up standard details (annual fee, business or personal, 5/24 reporting) itself
and asks only for what's missing:

> I have a Chase Sapphire Preferred I opened around March 2023 and an Amex Gold from
> last year. Walk me through what you need, save them, and show me what was saved.

Then say **Show me my saved portfolio** to check.

| Detail | Why it matters |
| --- | --- |
| Issuer and card name | Identifies what you already have. |
| Opening date | Timing rules such as Chase 5/24 depend on it. "Around March 2023" or "2023" works. |
| Annual fee | What each card costs to keep. Usually filled in for you. |
| Personal or business | Different rules apply. Usually filled in for you. |
| Reports to personal credit | Whether a card counts toward 5/24. Usually filled in for you. |

An approximate date is saved as the first of that month (January 1 for a year alone),
and the assistant tells you it's an estimate. Closer dates mean more accurate timing
advice. To change or remove a saved card later (fee, notes, opening or closing date, or deleting a card added by
mistake), just ask: *"Update my Amex Gold: I closed it in June 2026."* or *"Delete the Amex Gold I added
by mistake."*

You can also save points totals: **Save my Chase Ultimate Rewards balance as 80,000
points.** A new amount replaces the old one. These are numbers you report, not a live
link to your bank.

### 6. Add your hard inquiries (optional)

Some issuers are reported to be sensitive to recent credit pulls. Copy just the inquiry
lines from Credit Karma or a credit report, and name the bureau (TransUnion, Equifax, or
Experian):

> Save these TransUnion inquiries: [paste the lines]

Application checks, next-card picks, and your roadmap then warn you when recent pulls could
matter. The warnings come from community reports and never rule a card out. Pasting the
same inquiries again won't duplicate them, and you can ask to see or delete them.

Don't paste the whole report: it can include your name, address, and employer.

Never share card numbers, security codes, passwords, or logins. The assistant never
needs them.

## What to ask

Cards, balances, and inquiries stay with your account across conversations. Goals, spending, and which
benefits you use aren't saved, so mention them when asked.

| Ask | What you get |
| --- | --- |
| Given my cards, what should I get next for a hotel trip? | Ideas that skip cards you hold and account for 5/24 and issuer rules. |
| Are my annual fees worth paying? | Starts from your saved fees and asks which benefits you use. |
| Am I eligible for the Bilt Palladium bonus? | Issuer rules checked against your history, with anything missing named. |
| Do I have too many recent inquiries for a US Bank card? | Your saved pulls by bureau, and what people report about that issuer. |
| Where should I transfer 100,000 Chase points? | Several airline and hotel options with ratios and caveats, not just one. |
| What's the best business class seat on Qatar's A350? | Seat product, layout, best seats, and a seat-map link. |
| Is a 2-3-2 business class worth booking? | How the layout rates (1-2-1 good, 2-3-2 poor) plus seat-picking tips. |
| What are people saying about Fluz and Taekus debit loops? | How loops work, risks, and the newest manufactured-spending reports. |
| What gets people shut down by Amex? | Do's and don'ts plus recent community reports, with dates. |
| What are people reporting about Amex retention offers? | Recent Reddit and blog data points, with links and dates. |
| That Sapphire Reserve fee is out of date. | The newer figure from the web, and a flag on the stale data for review. |
| Subscribe me to the daily churning digest email. | Emails daily Reddit, blog, and Amex NLL updates to your signed-in email, personalized with 5/24 status, anniversaries, and blog highlights if you save cards. |

Answers cite dated sources. Offers and rules change, so confirm with the issuer before
applying. If the assistant's data looks out of date, say so and it will check the web
where the app allows it.

## Troubleshooting

#### The assistant doesn't use the connector

Check the Churning toggle is on for this chat, then name it in your message: *"Using my
Churning connector, what cards do I have?"* In ChatGPT and Gemini, typing `@Churning`
routes the question directly.

#### Gemini answers from my email instead

Gemini's Google Workspace extension (Gmail/Drive) can grab questions like *"check my
cards"* and mix in your emails. Tag `@Churning`, or turn off the Google Workspace
extension under **Settings → Extensions** if you don't need it.

#### New features don't show up

Apps cache the tool list. Remove and re-add the connector, or start a new chat, after
the maintainer announces an update.

#### Lost or leaked legacy link

If you previously received a secret link, ask the maintainer to rotate it. Your saved
cards and balances carry over. New users can use the shared URL and sign in instead.

#### Muse

Muse works with OAuth sign-in. Send it the connector URL and ask it to add a custom
connector for Churning, then tap Connect and sign in. If Connect shows "Couldn't connect
this app" and the server logs nothing, Muse is holding a stale connector: delete the
existing Churning connector in Muse and add it again.

When the credentials page asks, enter only the secret part of the URL.

## Tools

| Tool | Purpose |
| --- | --- |
| `get_portfolio` | Reads this connection's cards. |
| `add_portfolio_card` | Saves a card the user supplies, optionally with its sign-up bonus, minimum spend, and notes. Names are saved as the card catalog spells them when unambiguous. A matching issuer, product, and opening date (case-insensitive) returns the existing card unchanged. Saves are serialized per owner and commit one card at a time. |
| `update_portfolio_card` | Updates fields (annual fee, notes, opening date estimate, closure date) on an existing card. |
| `delete_portfolio_card` | Permanently removes a card from this connection's portfolio. |
| `get_point_balances` | Reads this connection's points totals and their dates. |
| `set_point_balance` | Replaces one program's total; rejected if a newer-dated balance exists. |
| `get_inquiries` | Reads this connection's saved hard inquiries, with counts per bureau. |
| `record_inquiries` | Saves inquiries pasted from Credit Karma or a credit report for one bureau; ones already saved are skipped. |
| `delete_inquiry` | Removes one inquiry saved by mistake. |
| `list_point_programs` | Lists supported program codes. |
| `get_digest_subscription` | Checks whether this signed-in account is subscribed to daily digest emails. |
| `set_digest_subscription` | Opts this signed-in account in or out of daily digest emails. |
| `check_chase_5_24` | Chase 5/24 status from the saved portfolio, including drop-off dates. |
| `evaluate_card_application_rules` | Checks the saved portfolio against issuer velocity and card-limit rules, and warns about recent saved inquiries. |
| `get_next_card_recommendation` | Ranks tracked offers by first-year net value against the saved portfolio. |
| `plan_application_roadmap` | Month-by-month 5/24 slot projection and suggested application order. |
| `evaluate_card_renewal` | Evaluates whether to keep, ask for retention, or downgrade a saved card. |
| `find_transfer_routes` | Lists bank currencies that transfer to an airline or hotel program, with ratios. |
| `plan_elite_status` | Distance to an airline status tier from your current balance, counting head starts and anniversary points from saved cards. |
| `get_upcoming_deadlines` | Upcoming minimum-spend deadlines, annual-fee anniversaries, and 5/24 drop-offs. |
| `get_active_offers` | Infers currently available sign-up bonuses from recent mentions and tracked offers. |
| `lookup_card_details` | Standard details, annual fees and fee history, business status, and 5/24 reporting for ~95 cards. |
| `search_card_offers`, `get_offer_history` | Tracked sign-up offers, historic highs, and recorded offer changes. |
| `get_promotional_offers` | Blog-reported elevated sign-up offers; confirm with the issuer before applying. |
| `evaluate_point_valuation`, `estimate_award_redemption_value`, `get_award_booking_window` | Transfer-partner values by airline and hotel, redemption value, and when awards open. |
| `search_data_points`, `get_document`, `get_document_context`, `get_search_coverage` | Dated Reddit, blog, and wiki evidence search. `get_document` pages long bodies (`offset`, `max_chars`, default 12,000 characters). |
| `lookup_retention_playbook`, `lookup_reconsideration_guide`, `lookup_shutdown_risk` | Retention, reconsideration, and account-shutdown guidance with community data points. |
| `get_cabin_products` | Premium cabin seats by airline and aircraft, layout ratings, seat tips, and aeroLOPA seat-map links. |
| `get_elite_status` | Airline status tiers, thresholds, alliance equivalents, and cards that help earn them, for American, Delta, United, Alaska, Southwest, and Aeroplan. |
| `simulate_manufactured_spend_fees`, `lookup_manufactured_spend` | Fee math, debit-loop mechanics and risks, and recent manufactured-spending reports. |
| `report_outdated` | Flags a source, catalog card, or tracked offer as outdated or wrong. Reports wait for a person to review; nothing changes automatically. |
| `sample_recent_documents` | A random sample of recently ingested sources with their AI label and embedding status, for spot checks. |

Starter prompts: `getting_started`, `build_portfolio`, `next_card`,
`evaluate_redemption`, `annual_fee_review`, `can_i_get`, `whats_coming_up`.

## Self-hosting

This repository is the HTTP adapter. The research backend, database schema, and
ingestion pipeline live in the private `churning-mcp` repository, so self-hosting
requires access to it.

Requirements: Python 3.13+, `uv`, the backend checked out at `../churning-mcp`, its
PostgreSQL schema and research data, and its embedding service. See the backend docs
for migrations, ingestion, and embeddings; this adapter doesn't populate the database.

```bash
uv sync --extra backend
cp .env.example .env
```

Fill in `.env` with the host and backend settings, then [configure OAuth sign-in](#oauth-sign-in):

```dotenv
FUNNEL_HOST=your-host.example.ts.net
PORT=8000
CHURNING_OWNER=public-unused
# Set COGNITO_DOMAIN, COGNITO_USER_POOL_ID, COGNITO_CLIENT_ID,
# and COGNITO_CLIENT_SECRET after deploying the Cognito stack.
```

| Setting | Purpose |
| --- | --- |
| `MCP_SECRET_SLUGS` | Optional legacy links: JSON map of stable owner keys to unique secrets (URL-safe, 32-128 characters). Overrides `MCP_SECRET_SLUG`. |
| `MCP_SECRET_SLUG` | Optional legacy single link, using owner key `single`. |
| `FUNNEL_HOST` | Public hostname, no scheme, port, or path. Used for host and origin validation. |
| `PORT` | Local port, default `8000`. |
| `DATABASE_URL` | Backend PostgreSQL connection string. |
| `CHURNING_OWNER` | Required by the backend; use `public-unused`. Ownership is set per connection. |
| `OLLAMA_HOST`, `EMBED_MODEL` | Backend embedding service and the model matching the research index. |
| `MCP_PORTFOLIO_OWNERS` | Legacy, normally `[]`. Every link has portfolio access; listed keys must exist. |

Give the server its own least-privilege database role with `bash scripts/create-db-role.sh`
(details under [Running it publicly](#running-it-publicly)). Research tools use read-only
connections.

Run the service from the directory containing `.env`. It binds to `127.0.0.1`; expose
it with Tailscale Funnel from a second terminal:

```bash
uv run --no-sync public-mcp
tailscale funnel --bg 8000
tailscale funnel status
```

An unauthenticated health probe is available at `GET /health` (returning `{"status": "ok"}`)
for load balancers, container watchdogs, and tunnel monitoring without requiring a secret URL.
`GET /ready` also checks Postgres (`SELECT 1`, cached 5 seconds) and returns `503 {"status": "unavailable"}`
while the database is unreachable; use it for uptime alerts. Unlike `/health`, it is rate limited.

See the [Tailscale Funnel docs](https://tailscale.com/docs/reference/tailscale-cli/funnel)
for setup. With OAuth configured, everyone connects to `https://<FUNNEL_HOST>/mcp`
and signs in to their own account. Existing secret links can still use
`https://<FUNNEL_HOST>/<secret>/mcp`. After server changes, restart and have users
reconnect to refresh tools and prompts.

| Task | How |
| --- | --- |
| Rotate access | Replace the secret, restart, and send the new URL. Keep the owner key. |
| Revoke access | Remove the map entry and restart. Saved data is kept. |
| Stop Funnel | `tailscale funnel --https=443 off` |
| Test, lint, build | `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .`, `uv build` |

### OAuth sign-in

Runs alongside any existing secret links. This server is the OAuth authorization server
for `https://<FUNNEL_HOST>/mcp` (with dynamic client registration, which chat apps need)
and delegates the login itself to an Amazon Cognito user pool. Google sign-in is a
federated identity provider inside that pool, next to Cognito's own email and password.

`infra/cognito.yaml` is the whole AWS side as one CloudFormation stack: the user pool
(Essentials tier, email as username), managed login domain, Google identity provider, the
confidential app client, and a pre-signup Lambda that links accounts (below).

1. Deploy it with `CallbackHost` set to your `FUNNEL_HOST` (leave the Google parameters empty
   at first): `aws cloudformation deploy --template-file infra/cognito.yaml --stack-name
   churning-mcp-auth --capabilities CAPABILITY_IAM --parameter-overrides CallbackHost=<host>`.
2. In Google Cloud's Auth Platform, create a **Web application** OAuth client whose redirect
   URI is the stack's `GoogleRedirectUri` output, then update the stack with
   `GoogleClientId` and `GoogleClientSecret`.
3. Set `COGNITO_DOMAIN`, `COGNITO_USER_POOL_ID`, and `COGNITO_CLIENT_ID` from the stack outputs,
   and `COGNITO_CLIENT_SECRET` from `aws cognito-idp describe-user-pool-client`. Then create the
   auth schema and restart: `uv run --no-sync public-mcp-migrate`.

**Account linking.** When someone signs in with Google and a confirmed email/password account
has the same address, the Lambda links them so both logins reach one portfolio. It links only
when both emails are verified, so an unverified sign-up can't capture someone else's Google
login. The first Google login after a link fails inside Cognito; the server retries it once
automatically. A new email/password sign-up for an address that already uses Google is
refused with a prompt to continue with Google, since Cognito can only link into a password
account.

Each Cognito user gets an opaque owner key (`oauth-<hex>`) in `public_mcp_auth.users`; email
is stored for support only. To give an existing secret-link user their saved cards after
they sign in, run `bash scripts/link-portfolio.sh` from the repo root on the server (it sets that row's `owner` to
their secret-link key after safety checks). Chat apps may register only loopback addresses
or the redirect URIs in `OAUTH_REDIRECT_URIS`; a trailing `*` matches a safe suffix. The defaults cover:

- Claude, Perplexity, and Meta AI.
- ChatGPT's stable and per-connection callbacks.
- Gemini's `/r/` and `/a/` callbacks on `oauth-redirect`, `oauth-redirect-sandbox`, and
  `oauth-redirect-test.googleusercontent.com`.
- Antigravity's `https://antigravity.google/oauth-callback`.

A refused registration logs `Refused client registration ... redirect URI <scheme://host/path> not allowlisted`;
that URI is the value to add. Claude and Antigravity can also skip registration with a published identity (a Client ID
Metadata Document): the server fetches the document only from `OAUTH_CLIENT_METADATA_HOSTS`
(default `claude.ai`, `claude.com`, `antigravity.google`), accepts public clients only, and keeps the same
redirect allowlist. The database role also needs CREATE on the database for the migration (or run
it as an owner role), then SELECT, INSERT, UPDATE, and DELETE on `public_mcp_auth` tables.
A refused sign-in start logs `Refused authorization (<error>): ...` with the client ID, redirect, resource, and
scope the app asked for (no query strings, state, or PKCE values), for apps that register but then fail to connect.

### Registered-client alarms

The OAuth server publishes the current registered-client count to CloudWatch on startup
and after each registration (`ChurningMCP / RegisteredClients`, in `us-east-1`). Its AWS
credentials need `cloudwatch:PutMetricData` for that namespace. Publishing failures are
logged without interrupting sign-in. Restart the server after deploying this
change so CloudWatch receives the initial count.

Two CloudWatch alarms are configured in `us-east-1`: 4,000 clients sends a warning to
the `churning-mcp-warnings` Slack channel, and the 5,000-client limit sends an alert
to `churning-mcp-alerts`. Amazon Q Developer in chat applications connects each alarm's
SNS topic to its Slack channel. The alarms stay in `INSUFFICIENT_DATA` until the server
publishes its first count. These alerts provide advance notice; registered clients are
not automatically removed.

## Running it publicly

With sign-in open to anyone, the server runs on your own machine for strangers, so it
limits what any one caller can do:

| Protection | Default | Change with |
| --- | --- | --- |
| Requests per IP, any route | 240/minute | `limits.HTTP_RULES` |
| `/register` per IP / overall | 10/hour / 500/day | `limits.HTTP_RULES`, `GLOBAL_RULES` |
| `/authorize`, callback, `/token` per IP | 30, 30, 60 per 10 minutes | `limits.HTTP_RULES` |
| Tool calls per account | 30/minute, 1,000/day | `TOOL_CALLS_PER_MINUTE`, `TOOL_CALLS_PER_DAY` |
| Search and document-scan calls running at once (`server.RESEARCH_TOOLS`, `get_active_offers`) | 4 | `CONCURRENT_RESEARCH_CALLS` |
| Database connections per pool (3 pools per process) | 2 | `DB_POOL_SIZE` |
| Cards per portfolio, note length | 100, 2,000 characters | `server.MAX_CARDS_PER_OWNER`, `MAX_NOTES_LENGTH` |
| Inquiries per account, pasted text length | 300, 20,000 characters | `server.MAX_INQUIRIES_PER_OWNER`, `MAX_INQUIRY_TEXT` |
| Registered clients, logins in progress | 5,000, 2,000 | `auth.MAX_REGISTERED_CLIENTS`, `MAX_PENDING_LOGINS` |
| Unused registered client kept for | 90 days | `auth.CLIENT_IDLE_TTL` |
| Access-token check reused for | 30 seconds | `auth.ACCESS_CACHE_TTL` |

Over a limit, HTTP callers get `429` with `Retry-After`, and tools return a short message
the assistant can relay. Per-IP limits use the rightmost `X-Forwarded-For` entry, trusted
only from a loopback peer (Tailscale Funnel's local proxy). Counters live in memory and
reset on restart. Every hour (and at shutdown) the server logs one `Tool usage {...}` JSON line with per-tool
call, empty-result, error, and rate-limited counts for that period, without accounts or queries. Revoking a token in this process takes effect at once; a token deleted by
`scripts/user-access.sh` or the other server process stops working within 30 seconds.

Admin scripts (run from the repo root on the server, Git Bash works):

| Script | What it does |
| --- | --- |
| `bash scripts/create-db-role.sh [--rotate]` | Creates a `public_mcp` role: read-only on backend tables except personal ones (transactions, credit reports, imports, digests, pipeline jobs), insert/update on `cards` and `point_balances`, insert/delete on `inquiries`, owner of `public_mcp_auth`, 15s statement timeout, 20 connections. Verifies it, then points `.env` at it. Re-run after backend migrations add research tables. |
| `bash scripts/user-access.sh list` | Signed-in accounts and their status. |
| `bash scripts/user-access.sh digest on/off <email>` | Enables or disables daily digest emails for one signed-in account. |
| `bash scripts/user-access.sh disable <email>` / `enable <email>` | Blocks one person now: refuses sign-in and revokes their tokens (and disables them in Cognito when the AWS CLI is set up). Data is kept. |
| `bash scripts/user-access.sh signups close` / `open` | Flips the stack's `SignUpsOpen` parameter; closed refuses new accounts but still lets a Google login link to an existing email account. |
| `bash scripts/link-portfolio.sh [email] [name]` | Points a sign-in at an existing secret-link portfolio. |

### Daily digest emails for subscribers

Signed-in users can opt into daily churning digest emails by asking their connected AI app
(which calls `set_digest_subscription`). Disabled accounts and secret-link-only connections
without a linked sign-in are skipped, and every email includes a one-click unsubscribe link
(`GET`/`POST /digest/unsubscribe`).

- Subscribers with no saved cards receive the general daily digest (top `r/churning` and
  `r/awardtravel` discussions, data points, posts, blog headlines, and tracked Amex NLL links).
- Subscribers with saved cards automatically get their own 5/24 status, upcoming annual fee
  anniversaries and 5/24 drop-offs, and `★` highlights on blog articles matching cards they hold.
- Sent URLs are deduplicated per subscriber in `public_mcp_auth.digest_sent`, separate from the
  host's personal `churning daily` digest.
- Each send run deletes sent-URL records older than 30 days, since only the current window is ever checked.
- A run with any failed email (including an unreachable mail server) exits 1 and publishes
  `ChurningMCP / DigestFailures` to CloudWatch in `us-east-1`; alarm on it to hear about broken sends.

Set `SMTP_USER` and `SMTP_PASSWORD` (plus optional `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`) in
`.env`, apply migrations (`uv run --no-sync public-mcp-migrate`), and run:

```bash
uv run --no-sync public-mcp-digest          # preview (use --email user@x.com to preview their portfolio)
uv run --no-sync public-mcp-digest --send   # email all active subscribers
```

Email sign-ups use Cognito's built-in sender, capped at about 50 verification emails a
day; moving to Amazon SES (which needs a domain you own) lifts that. Google sign-ups aren't
affected.

## Access and data isolation

Each map key becomes the stored owner for that link's cards and balances; signed-in users
get the owner key mapped to their Cognito account. Ownership is fixed server-side from the
URL or bearer token; no tool accepts an owner. The assistant is told never to use
keys or secrets as names.

A URL is a bearer credential: anyone with it can read and add that owner's cards and
balances. Keep owner keys stable when rotating, and never reassign one to another
person. Access logging is off; don't log secret URLs in proxies either.

Research tools come from an explicit `PUBLIC_TOOLS` allowlist, so new backend tools
are never exposed by accident. The backend's personal transaction and planning tools
are excluded.

## Contributing and CI

`main` is protected, including for admins: changes merge only through pull requests,
and the `build-and-test` check must pass on a branch up to date with `main`. Direct
pushes, force pushes, and deletion are blocked. No reviewer approval is required.

CI builds the wheel and sdist, installs the wheel, and runs the unit tests with the
backend and database mocked. It needs no secrets. Changes to `infra/cognito.yaml`
deploy to the existing `churning-mcp-auth` stack after merging to `main`; the deploy
workflow uses GitHub OIDC and retains the stack's existing parameters, including the
Google client secret. It does not restart the host server, migrate the database,
or deploy server code (the public webpage auto-deploys via GitHub Pages). Database permissions and tunnel connectivity
need separate checks after deployment.

```text
src/public_mcp/      # Package: HTTP service, tools, and starter prompts
tests/               # Unit tests with mocked backend
.github/workflows/   # CI
server.py            # Compatibility launcher (also: public-mcp, python -m public_mcp)
```

The `backend` extra installs the private sibling package; the public wheel and tests
don't need it. Keep the sibling checkout available when syncing with the lockfile.
Keep backend code, data, and deployment details in the private repository, and never
put secrets in issues or PRs.

---

## How vector search and storage work

*(Implemented in the private `churning-mcp` backend repository)*

Credit card rewards research relies on unstructured community discussions (Reddit threads, comments, and blog articles) filled with shorthand, abbreviations, and informal phrasing (such as *"recon"*, *"pop-up jail / PUJ"*, *"HUCA"*, *"CSR AF hit"*, *"MDD"*, or *"retention offers"*). Standard keyword search fails when a user asks natural-language questions like *"How do I get approved after an initial denial?"* because the words do not literally match data points describing reconsideration calls or credit limit reallocations.

### Storage and indexing
- **Vector dimension:** Documents and queries are embedded into 768-dimensional representations using Ollama (`nomic-embed-text`).
- **`pgvector` + HNSW:** In PostgreSQL, embeddings are stored as `halfvec(768)` in the `documents` store and indexed using Hierarchical Navigable Small World (**HNSW**) graphs for fast cosine-distance (`<=>`) retrieval.
- **Hybrid retrieval (Vectors + Keywords):** Semantic vector search runs alongside PostgreSQL full-text search (GIN index with `ts_rank_cd`). Top candidates from both streams are merged using **Reciprocal Rank Fusion (RRF)**:
  $$\text{RRF Score} = \frac{1}{60 + \text{Rank}_{\text{semantic}}} + \frac{1}{60 + \text{Rank}_{\text{keyword}}}$$
  This ensures results capture conceptual intent while preserving exact matches for card names, bonus amounts, and alphanumeric terms.
- **Evidence grounding:** By fetching and reranking dated community evidence on demand, the assistant grounds answers in real data points rather than relying on stale or hallucinated model training data.

### Data quality
- **AI labels:** Each night Gemini 4 Hydrogen labels up to 400 likely data points on the Gemini API free tier, 10 per
  request: category (data point, news, discussion, question, satire, spam, off topic), card, outcome, dated claims,
  and a one-line summary. If Hydrogen is overloaded, that night's run finishes on Gemini 3.5 Flash Lite. Search results
  carry the label as `assessment`, and ranking uses it to push down satire, spam, and questions. Labels are
  unverified model output and never change offers or the card catalog.
- **Second opinion:** Gemini 3.5 Flash Lite, a different model from the labeler, then checks a sample of those labels
  against the source text, plus the top results of a few standard searches, and queues anything clearly wrong for
  review (at most 10 a night).
- **Free-tier usage:** requests and tokens are logged per day and model, along with where a free daily limit was hit,
  and shown in the nightly quality report.
- **User reports:** `report_outdated` adds to the same review queue. Each account can have 50 open reports, and its
  identity is stored only as a hash.
- **Search misses and checks:** Searches that find little are logged as known concepts only (no raw wording, no
  account), and nightly checks flag stale syncs, quiet subreddits, embedding backlogs, and unverified catalog fees.
- Only public Reddit and blog text is sent to Gemini, since free-tier prompts may be used by Google; portfolios
  and balances never are.

> [!NOTE]
> The full data ingestion pipeline, Arctic Shift sync, GPU-accelerated Ollama embedding workers, and `pgvector` database schema are hosted in the private `churning-mcp` backend repository.
