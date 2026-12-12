# Graph Report - public-mcp-churning-server  (2026-12-12)

## Corpus Check
- 39 files · ~35,561 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: .example 1, (none) 1, .lock 1)

## Summary
- 1018 nodes · 1682 edges · 65 communities (45 shown, 20 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 132 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `268188d9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- digest.py
- test_oauth.py
- FakeDbConn
- Parameters
- create_app
- CognitoOAuthProvider
- build-and-test
- test_balances.py
- Properties
- test_presignup.py
- _database_backend
- pages.yml
- deploy-cognito.yml
- Public Churning MCP
- public_mcp/server.py
- auth.py
- graphify-sync.yml
- _build_server
- PostgresAuthStore
- test_limits.py
- Tools
- .__call__
- _owner_getter
- guard
- Properties
- test_digest.py
- Properties
- Properties
- RateLimiter
- Properties
- AuthStore
- Invariants
- json
- test_onboarding.py
- _db.sh
- test_digest_tools_reuse_pooled_connections
- test_send_digests_reuses_write_connection_and_purges_expired_once
- AGENTS.md
- Resources
- metrics.py
- Properties
- Properties
- .__call__
- register_starter_prompts
- _FakeSMTP
- test_digest_mcp_tools_owner_isolation_and_privacy
- test_send_digests_per_recipient_dedupe_and_error_isolation
- test_unsubscribe_endpoint_get_post_and_errors
- Statement
- Properties
- user-access.sh
- Clock
- limited_app
- test_card_cap
- pull_request_template.md
- paged_document
- report_tool
- test_collect_pool_uses_document_assessments_and_promotional_offers
- create-db-role.sh
- link-portfolio.sh
- CLAUDE.md
- test_client_ip
- test_research_concurrency_cap
- public-mcp

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 35 edges
2. `CognitoOAuthProvider` - 23 edges
3. `_build_server()` - 22 edges
4. `Tools` - 21 edges
5. `send_digests()` - 19 edges
6. `register()` - 19 edges
7. `FakeDbConn` - 18 edges
8. `rpc()` - 18 edges
9. `Invariants` - 17 edges
10. `ConnectionPool` - 16 edges

## Surprising Connections (you probably didn't know these)
- `Tools` --references--> `get_document()`  [INFERRED]
  README.md → src/public_mcp/server.py
- `Data quality` --references--> `report_outdated()`  [INFERRED]
  README.md → src/public_mcp/server.py
- `Daily digest emails for subscribers` --references--> `set_digest_subscription()`  [INFERRED]
  README.md → src/public_mcp/server.py
- `Tools` --references--> `list_point_programs()`  [INFERRED]
  README.md → src/public_mcp/server.py
- `Tools` --references--> `get_point_balances()`  [INFERRED]
  README.md → src/public_mcp/server.py

## Import Cycles
- None detected.

## Communities (65 total, 20 thin omitted)

### Community 0 - "digest.py"
Cohesion: 0.06
Nodes (42): commit_if_supported(), get_pool(), pooled_connection(), build_for_owner(), _build_message(), _chatter(), collect_pool(), _database_backend() (+34 more)

### Community 1 - "test_oauth.py"
Cohesion: 0.05
Nodes (48): authorize(), _authorize_params(), call_portfolio(), cimd(), client(), cognito_tokens(), exchange(), id_token() (+40 more)

### Community 2 - "FakeDbConn"
Cohesion: 0.07
Nodes (23): close_all_pools(), _close_quietly(), ConnectionPool, _is_usable(), pool_size_from_env(), _Pooled, lifespan(), FakeDbConn (+15 more)

### Community 3 - "Parameters"
Cohesion: 0.04
Nodes (47): AllowedPattern, Default, Description, Type, Description, Value, AWSTemplateFormatVersion, AllowedPattern (+39 more)

### Community 4 - "create_app"
Cohesion: 0.08
Nodes (29): _cards_backend(), create_app(), _research_backend(), rpc(), test_add_card_saves_catalog_names_when_the_backend_offers_them(), test_assistant_guidance_and_private_labels(), test_delete_portfolio_card(), test_every_public_tool_sanitizes_database_errors() (+21 more)

### Community 5 - "CognitoOAuthProvider"
Cohesion: 0.10
Nodes (7): AuthStorageError, _cache_seconds(), CognitoOAuthProvider, _hash(), is_allowed_redirect(), _metadata_url_ok(), _PublishedClient

### Community 6 - "build-and-test"
Cohesion: 0.07
Nodes (33): name, needs, runs-on, steps, timeout-minutes, jobs, build-and-test, lint (+25 more)

### Community 7 - "test_balances.py"
Cohesion: 0.07
Nodes (13): fresh_db_pools(), isolated_backend(), research_tool(), tool(), unavailable(), call_tool(), rpc(), test_balance_tools_are_link_scoped_and_replace_totals() (+5 more)

### Community 8 - "Properties"
Cohesion: 0.07
Nodes (30): RecoveryMechanisms, AllowAdminCreateUserOnly, PreSignUp, MinimumLength, RequireLowercase, RequireNumbers, RequireSymbols, RequireUppercase (+22 more)

### Community 9 - "test_presignup.py"
Cohesion: 0.11
Nodes (20): attr(), closed(), event(), FakeCognito, lambda_source(), run(), run(), test_closed_signups_allow_admin_created_users() (+12 more)

### Community 10 - "_database_backend"
Cohesion: 0.08
Nodes (13): add_card_tool(), add_portfolio_card(), _catalog_names(), ready_check(), _database_backend(), _database_ready(), digest_tools(), _digest_personalization() (+5 more)

### Community 11 - "pages.yml"
Cohesion: 0.08
Nodes (25): concurrency, cancel-in-progress, group, name, runs-on, steps, timeout-minutes, GIT_AUTHOR_EMAIL (+17 more)

### Community 12 - "deploy-cognito.yml"
Cohesion: 0.08
Nodes (24): concurrency, cancel-in-progress, group, runs-on, steps, timeout-minutes, jobs, deploy (+16 more)

### Community 13 - "Public Churning MCP"
Cohesion: 0.08
Nodes (24): 1. Get the connector URL, 2. Connect your app, 3. Check it works, 4. Try a first command, 5. Add your cards (optional), Access and data isolation, Contributing and CI, Daily digest emails for subscribers (+16 more)

### Community 14 - "public_mcp/server.py"
Cohesion: 0.12
Nodes (10): CardDeleteResult, CardMutationResult, DigestSubscriptionResult, DigestSubscriptionUpdateResult, main(), PointProgramsResult, PortfolioResult, ReportResult (+2 more)

### Community 15 - "auth.py"
Cohesion: 0.09
Nodes (3): _id_token_claims(), _page(), _UpstreamError

### Community 16 - "graphify-sync.yml"
Cohesion: 0.10
Nodes (20): runs-on, steps, timeout-minutes, concurrency, group, jobs, build-and-commit, name (+12 more)

### Community 17 - "_build_server"
Cohesion: 0.12
Nodes (7): metadata_routes(), _int_env(), ToolLimits, limited(), _build_server(), _oauth_server(), _package_version()

### Community 18 - "PostgresAuthStore"
Cohesion: 0.17
Nodes (4): migrate(), PostgresAuthStore, _auth_store(), migrate_main()

### Community 19 - "test_limits.py"
Cohesion: 0.14
Nodes (4): call(), test_only_heavy_public_tools_take_a_research_slot(), test_tool_quota_is_per_owner(), test_wrapped_tools_keep_their_signature()

### Community 20 - "Tools"
Cohesion: 0.38
Nodes (13): Tools, _insights_backend(), planning_tools(), check_chase_5_24(), evaluate_card_application_rules(), evaluate_card_renewal(), find_transfer_routes(), get_active_offers() (+5 more)

### Community 23 - "_owner_getter"
Cohesion: 0.20
Nodes (10): delete_card_tool(), delete_portfolio_card(), _float(), _owner_getter(), portfolio_tool(), get_portfolio(), update_card_tool(), update_portfolio_card() (+2 more)

### Community 24 - "guard"
Cohesion: 0.17
Nodes (11): permissions, runs-on, steps, jobs, guard, name, on, pull_request (+3 more)

### Community 25 - "Properties"
Cohesion: 0.17
Nodes (12): ZipFile, Variables, Properties, Code, Description, Environment, Handler, MemorySize (+4 more)

### Community 26 - "test_digest.py"
Cohesion: 0.27
Nodes (5): _sample_pool(), test_build_for_owner_personalizes_or_stays_generic(), test_polish_nll_ongoing_compact_promo_offers_preheader_and_word_trim(), test_render_generic_vs_personalized_and_html_escaping(), _ts()

### Community 27 - "Properties"
Cohesion: 0.18
Nodes (11): Properties, AllowedOAuthFlows, AllowedOAuthFlowsUserPoolClient, AllowedOAuthScopes, CallbackURLs, ClientName, EnableTokenRevocation, ExplicitAuthFlows (+3 more)

### Community 28 - "Properties"
Cohesion: 0.18
Nodes (11): Properties, Type, ClientId, Domain, ManagedLoginVersion, UseCognitoProvidedValues, UserPoolId, ManagedLoginStyle (+3 more)

### Community 30 - "Properties"
Cohesion: 0.20
Nodes (10): email, email_verified, Properties, AttributeMapping, ProviderDetails, ProviderName, ProviderType, authorize_scopes (+2 more)

### Community 32 - "Invariants"
Cohesion: 0.33
Nodes (8): Invariants, signed_in_owner(), balance_tools(), get_point_balances(), list_point_programs(), set_point_balance(), _balances_backend(), add()

### Community 33 - "json"
Cohesion: 0.25
Nodes (3): allowed_redirect_uris(), client_metadata_hosts(), CognitoSettings

### Community 34 - "test_onboarding.py"
Cohesion: 0.31
Nodes (4): rpc(), test_prompt_discovery(), test_prompt_retrieval(), test_unknown_prompt()

### Community 35 - "_db.sh"
Cohesion: 0.31
Nodes (5): fail(), pick(), require_db(), _db.sh script, sql()

### Community 38 - "AGENTS.md"
Cohesion: 0.25
Nodes (6): Adding cards, banks, or offers, Commands, Conventions, Layout, What this is, assistant_instructions()

### Community 39 - "Resources"
Cohesion: 0.25
Nodes (8): Type, Condition, Type, Type, Resources, AppClient, GoogleIdentityProvider, PreSignUpFunction

### Community 41 - "Properties"
Cohesion: 0.29
Nodes (7): Version, Properties, Type, PolicyDocument, PolicyName, Roles, PreSignUpPoolAccess

### Community 42 - "Properties"
Cohesion: 0.29
Nodes (7): Properties, Type, Action, FunctionName, Principal, SourceArn, PreSignUpInvoke

### Community 44 - "register_starter_prompts"
Cohesion: 0.29
Nodes (3): register_starter_prompts(), make_prompt(), client()

### Community 49 - "Statement"
Cohesion: 0.40
Nodes (6): Statement, Statement, Action, Effect, Principal, Resource

### Community 50 - "Properties"
Cohesion: 0.33
Nodes (6): Version, Properties, Type, AssumeRolePolicyDocument, ManagedPolicyArns, PreSignUpRole

### Community 51 - "user-access.sh"
Cohesion: 0.67
Nodes (5): cognito(), have_aws(), user-access.sh script, usage(), valid_email()

### Community 52 - "Clock"
Cohesion: 0.33
Nodes (4): Clock, test_bucket_allows_capacity_then_waits_and_refills(), test_bucket_memory_is_bounded(), test_daily_quota()

### Community 53 - "limited_app"
Cohesion: 0.40
Nodes (4): limited_app(), test_general_limit_and_unlimited_health(), test_register_is_limited_overall_across_ips(), test_register_is_limited_per_ip()

### Community 55 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): After merge, Summary, Testing

### Community 56 - "paged_document"
Cohesion: 0.50
Nodes (3): paged_document(), get_document(), test_get_document_pages_long_bodies()

### Community 57 - "report_tool"
Cohesion: 0.50
Nodes (3): _quality_backend(), report_tool(), report_outdated()

## Knowledge Gaps
- **1 isolated node(s):** `public-mcp`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 447 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **20 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `CognitoOAuthProvider` connect `CognitoOAuthProvider` to `json`, `create_app`, `_build_server`, `auth.py`?**
  _High betweenness centrality (0.039) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `create_app()` (e.g. with `Layout` and `health_check()`) actually correct?**
  _`create_app()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `public-mcp` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `digest.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06416275430359937 - nodes in this community are weakly interconnected._
- **Why does `create_app()` connect `create_app` to `digest.py`, `json`, `FakeDbConn`, `CognitoOAuthProvider`, `AGENTS.md`, `_database_backend`, `public_mcp/server.py`, `_build_server`, `PostgresAuthStore`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Tools` (e.g. with `add_portfolio_card()` and `get_point_balances()`) actually correct?**
  _`Tools` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_oauth.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05472837022132797 - nodes in this community are weakly interconnected._