# Graph Report - public-mcp-churning-server  (2026-12-17)

## Corpus Check
- 43 files · ~38,182 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .lock 1)

## Summary
- 1070 nodes · 1763 edges · 65 communities (47 shown, 18 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 129 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `df043984`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- digest.py
- test_oauth.py
- ConnectionPool
- Parameters
- create_app
- CognitoOAuthProvider
- build-and-test
- conftest.py
- Properties
- test_presignup.py
- PostgresAuthStore
- pages.yml
- deploy-cognito.yml
- Public Churning MCP
- public_mcp/server.py
- auth.py
- graphify-sync.yml
- ToolLimits
- test_add_card_saves_bonus_msr_and_notes
- test_limits.py
- Tools
- .__call__
- pooled_connection
- _build_server
- guard
- Properties
- test_digest.py
- Properties
- Properties
- test_db_pool.py
- Properties
- FakeDbConn
- Invariants
- test_balances.py
- test_balances.py
- _db.sh
- test_digest_tools_reuse_pooled_connections
- test_send_digests_reuses_write_connection_and_purges_expired_once
- limits.py
- Resources
- metrics.py
- Properties
- Properties
- test_backend_contract.py
- test_eval_llm_tools.py
- _FakeSMTP
- test_digest_mcp_tools_owner_isolation_and_privacy
- test_send_digests_per_recipient_dedupe_and_error_isolation
- test_unsubscribe_endpoint_get_post_and_errors
- Statement
- Properties
- user-access.sh
- RateLimiter
- evaluate_llm_tools.py
- .__call__
- pull_request_template.md
- paged_document
- public_mcp
- test_collect_pool_uses_document_assessments_and_promotional_offers
- create-db-role.sh
- link-portfolio.sh
- CLAUDE.md
- metadata_routes
- report_tool
- public-mcp

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 35 edges
2. `CognitoOAuthProvider` - 23 edges
3. `_build_server()` - 23 edges
4. `Tools` - 21 edges
5. `send_digests()` - 19 edges
6. `register()` - 19 edges
7. `FakeDbConn` - 18 edges
8. `rpc()` - 18 edges
9. `ConnectionPool` - 15 edges
10. `planning_tools()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Tools` --references--> `get_document()`  [INFERRED]
  README.md → src/public_mcp/server.py
- `Layout` --references--> `assistant_instructions()`  [INFERRED]
  AGENTS.md → src/public_mcp/server.py
- `Layout` --references--> `create_app()`  [INFERRED]
  AGENTS.md → src/public_mcp/server.py
- `Invariants` --references--> `signed_in_owner()`  [INFERRED]
  AGENTS.md → src/public_mcp/auth.py
- `Invariants` --references--> `add()`  [INFERRED]
  AGENTS.md → src/public_mcp/server.py

## Import Cycles
- None detected.

## Communities (65 total, 18 thin omitted)

### Community 0 - "digest.py"
Cohesion: 0.07
Nodes (39): build_for_owner(), _build_message(), _chatter(), collect_pool(), _database_backend(), _digest_backend(), DigestData, DigestPool (+31 more)

### Community 1 - "test_oauth.py"
Cohesion: 0.05
Nodes (47): authorize(), _authorize_params(), call_portfolio(), cimd(), cognito_tokens(), exchange(), id_token(), MemoryStore (+39 more)

### Community 2 - "ConnectionPool"
Cohesion: 0.15
Nodes (8): _close_quietly(), commit_if_supported(), ConnectionPool, get_pool(), _is_usable(), pool_size_from_env(), _Pooled, closed()

### Community 3 - "Parameters"
Cohesion: 0.04
Nodes (47): AllowedPattern, Default, Description, Type, Description, Value, AWSTemplateFormatVersion, AllowedPattern (+39 more)

### Community 4 - "create_app"
Cohesion: 0.06
Nodes (33): close_all_pools(), _cards_backend(), _catalog_names(), create_app(), lifespan(), _research_backend(), rpc(), test_add_card_reuses_pooled_connection() (+25 more)

### Community 5 - "CognitoOAuthProvider"
Cohesion: 0.08
Nodes (8): AuthStorageError, AuthStore, _cache_seconds(), CognitoOAuthProvider, _hash(), is_allowed_redirect(), _metadata_url_ok(), _PublishedClient

### Community 6 - "build-and-test"
Cohesion: 0.07
Nodes (33): name, needs, runs-on, steps, timeout-minutes, jobs, build-and-test, lint (+25 more)

### Community 7 - "conftest.py"
Cohesion: 0.15
Nodes (5): fresh_db_pools(), isolated_backend(), research_tool(), tool(), unavailable()

### Community 8 - "Properties"
Cohesion: 0.07
Nodes (30): RecoveryMechanisms, AllowAdminCreateUserOnly, PreSignUp, MinimumLength, RequireLowercase, RequireNumbers, RequireSymbols, RequireUppercase (+22 more)

### Community 9 - "test_presignup.py"
Cohesion: 0.13
Nodes (19): attr(), event(), FakeCognito, lambda_source(), run(), run(), test_closed_signups_allow_admin_created_users(), test_closed_signups_refuse_new_google_accounts() (+11 more)

### Community 10 - "PostgresAuthStore"
Cohesion: 0.13
Nodes (7): Commands, Conventions, Layout, What this is, migrate(), PostgresAuthStore, _auth_store()

### Community 11 - "pages.yml"
Cohesion: 0.08
Nodes (25): concurrency, cancel-in-progress, group, name, runs-on, steps, timeout-minutes, GIT_AUTHOR_EMAIL (+17 more)

### Community 12 - "deploy-cognito.yml"
Cohesion: 0.08
Nodes (24): concurrency, cancel-in-progress, group, runs-on, steps, timeout-minutes, jobs, deploy (+16 more)

### Community 13 - "Public Churning MCP"
Cohesion: 0.09
Nodes (22): 1. Get the connector URL, 2. Connect your app, 3. Check it works, 4. Try a first command, 5. Add your cards (optional), Access and data isolation, Contributing and CI, Data quality (+14 more)

### Community 14 - "public_mcp/server.py"
Cohesion: 0.10
Nodes (15): CardDeleteResult, CardMutationResult, delete_card_tool(), delete_portfolio_card(), DigestSubscriptionResult, DigestSubscriptionUpdateResult, _float(), main() (+7 more)

### Community 15 - "auth.py"
Cohesion: 0.08
Nodes (7): allowed_redirect_uris(), client_metadata_hosts(), CognitoSettings, _id_token_claims(), _page(), signed_in_owner(), _UpstreamError

### Community 16 - "graphify-sync.yml"
Cohesion: 0.10
Nodes (20): runs-on, steps, timeout-minutes, concurrency, group, jobs, build-and-commit, name (+12 more)

### Community 17 - "ToolLimits"
Cohesion: 0.13
Nodes (4): _is_empty_result(), ToolCounters, ToolLimits, limited()

### Community 18 - "test_add_card_saves_bonus_msr_and_notes"
Cohesion: 0.17
Nodes (3): add_card_tool(), test_add_card_owner_and_retry(), test_add_card_saves_bonus_msr_and_notes()

### Community 19 - "test_limits.py"
Cohesion: 0.06
Nodes (17): call(), Clock, limited_app(), test_bucket_allows_capacity_then_waits_and_refills(), test_bucket_memory_is_bounded(), test_card_cap(), test_client_ip(), test_daily_quota() (+9 more)

### Community 20 - "Tools"
Cohesion: 0.38
Nodes (13): Tools, _insights_backend(), planning_tools(), check_chase_5_24(), evaluate_card_application_rules(), evaluate_card_renewal(), find_transfer_routes(), get_active_offers() (+5 more)

### Community 22 - "pooled_connection"
Cohesion: 0.21
Nodes (12): Daily digest emails for subscribers, Running it publicly, pooled_connection(), add_portfolio_card(), ready_check(), _database_backend(), _database_ready(), digest_tools() (+4 more)

### Community 23 - "_build_server"
Cohesion: 0.13
Nodes (12): Invariants, Recipes, assistant_instructions(), _build_server(), add(), _oauth_server(), _owner_getter(), _package_version() (+4 more)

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

### Community 29 - "test_db_pool.py"
Cohesion: 0.21
Nodes (9): test_connection_pool_bounds_concurrency_and_times_out(), test_connection_pool_closes_connections_idle_too_long(), factory(), test_connection_pool_recycles_expired_and_closed_connections(), factory(), test_connection_pool_reuses_and_commits(), factory(), test_connection_pool_rollback_and_discard_on_operational_error() (+1 more)

### Community 30 - "Properties"
Cohesion: 0.20
Nodes (10): email, email_verified, Properties, AttributeMapping, ProviderDetails, ProviderName, ProviderType, authorize_scopes (+2 more)

### Community 31 - "FakeDbConn"
Cohesion: 0.12
Nodes (6): FakeDbConn, factory(), factory(), test_get_pool_is_stable_for_bound_methods(), connect(), factory()

### Community 32 - "Invariants"
Cohesion: 0.60
Nodes (5): balance_tools(), get_point_balances(), list_point_programs(), set_point_balance(), _balances_backend()

### Community 33 - "test_balances.py"
Cohesion: 0.20
Nodes (8): call_tool(), rpc(), test_balance_tools_are_link_scoped_and_replace_totals(), test_balance_validation_reason_reaches_the_model(), test_card_validation_reason_reaches_the_model(), test_database_failure_is_sanitized(), test_update_card_validation_reason_reaches_the_model(), client()

### Community 34 - "test_balances.py"
Cohesion: 0.11
Nodes (13): EvalCase, EvalResult, ModelTurn, run_cases(), score_run(), summary(), register_starter_prompts(), make_prompt() (+5 more)

### Community 35 - "_db.sh"
Cohesion: 0.31
Nodes (5): fail(), pick(), require_db(), _db.sh script, sql()

### Community 39 - "Resources"
Cohesion: 0.25
Nodes (8): Type, Condition, Type, Type, Resources, AppClient, GoogleIdentityProvider, PreSignUpFunction

### Community 40 - "metrics.py"
Cohesion: 0.24
Nodes (3): publish_registered_clients(), publish_tool_errors(), _put_count()

### Community 41 - "Properties"
Cohesion: 0.29
Nodes (7): Version, Properties, Type, PolicyDocument, PolicyName, Roles, PreSignUpPoolAccess

### Community 42 - "Properties"
Cohesion: 0.29
Nodes (7): Properties, Type, Action, FunctionName, Principal, SourceArn, PreSignUpInvoke

### Community 43 - "test_backend_contract.py"
Cohesion: 0.24
Nodes (4): _parse_personal_tables(), test_insights_signatures_match_planning_tools(), test_personal_tables_list_is_non_empty_and_unique(), test_public_mcp_db_role_least_privilege()

### Community 44 - "test_eval_llm_tools.py"
Cohesion: 0.25
Nodes (3): test_run_cases_blocks_writes_by_default_and_scrubs_errors(), executor(), test_run_cases_executes_multi_turn_tool_loop_and_summarizes()

### Community 49 - "Statement"
Cohesion: 0.40
Nodes (6): Statement, Statement, Action, Effect, Principal, Resource

### Community 50 - "Properties"
Cohesion: 0.33
Nodes (6): Version, Properties, Type, AssumeRolePolicyDocument, ManagedPolicyArns, PreSignUpRole

### Community 51 - "user-access.sh"
Cohesion: 0.67
Nodes (5): cognito(), have_aws(), user-access.sh script, usage(), valid_email()

### Community 55 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): After merge, Summary, Testing

### Community 56 - "paged_document"
Cohesion: 0.50
Nodes (3): paged_document(), get_document(), test_get_document_pages_long_bodies()

### Community 63 - "report_tool"
Cohesion: 0.50
Nodes (3): _quality_backend(), report_tool(), report_outdated()

## Knowledge Gaps
- **1 isolated node(s):** `public-mcp`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 467 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Tools` connect `Tools` to `Invariants`, `Public Churning MCP`, `public_mcp/server.py`, `pooled_connection`, `_build_server`, `paged_document`, `report_tool`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `create_app()` (e.g. with `Layout` and `health_check()`) actually correct?**
  _`create_app()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `public-mcp` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `digest.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07211538461538461 - nodes in this community are weakly interconnected._
- **Why does `create_app()` connect `create_app` to `digest.py`, `CognitoOAuthProvider`, `PostgresAuthStore`, `public_mcp/server.py`, `auth.py`, `pooled_connection`, `_build_server`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `_build_server()` (e.g. with `Invariants` and `Recipes`) actually correct?**
  _`_build_server()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_oauth.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05432595573440644 - nodes in this community are weakly interconnected._