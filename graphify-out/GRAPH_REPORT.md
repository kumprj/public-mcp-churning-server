# Graph Report - public-mcp-churning-server  (2026-12-20)

## Corpus Check
- 53 files · ~46,248 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .lock 1)

## Summary
- 1180 nodes · 1918 edges · 80 communities (57 shown, 23 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 205 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `430d00ae`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- digest.py
- test_oauth.py
- ConnectionPool
- Parameters
- test_server.py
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
- _build_server
- .__call__
- main
- RecordingConn
- guard
- Properties
- test_digest.py
- Properties
- Properties
- create_app
- Properties
- FakeDbConn
- authorize
- test_balances.py
- test_balances.py
- _db.sh
- test_digest_tools_reuse_pooled_connections
- test_send_digests_reuses_write_connection_and_purges_expired_once
- Resources
- metrics.py
- Properties
- Properties
- test_backend_contract.py
- MemoryStore
- _FakeSMTP
- test_digest_mcp_tools_owner_isolation_and_privacy
- test_send_digests_per_recipient_dedupe_and_error_isolation
- test_unsubscribe_endpoint_get_post_and_errors
- Statement
- eval_tools.py
- user-access.sh
- HttpRateLimits
- sign_in
- .__call__
- pull_request_template.md
- 07 Data, migrations, and database access
- AuthStore
- test_collect_pool_uses_document_assessments_and_promotional_offers
- create-db-role.sh
- link-portfolio.sh
- CLAUDE.md
- ._client_from_document
- .handle_callback
- public-mcp
- 01 System overview
- 03 OAuth sign-in
- specs/README.md
- PasswordPolicy
- fixture
- test_every_public_tool_sanitizes_database_errors
- test_add_card_takes_the_owner_advisory_lock_first
- test_add_card_reuses_pooled_connection
- 08 Operations
- Schema
- test_card_cap
- test_ready_reports_database_state_and_caches_the_check
- test_planning_tools_pass_today_as_the_reference_date
- test_add_card_saves_catalog_names_when_the_backend_offers_them
- test_main_binds_loopback_without_access_log_or_proxy_headers

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 33 edges
2. `CognitoOAuthProvider` - 24 edges
3. `_build_server()` - 24 edges
4. `Tools` - 21 edges
5. `send_digests()` - 20 edges
6. `register()` - 19 edges
7. `rpc()` - 19 edges
8. `FakeDbConn` - 18 edges
9. `planning_tools()` - 16 edges
10. `RecordingConn` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Public research tools` --references--> `search_data_points()`  [INFERRED]
  docs/specs/04-tools.md → tests/test_limits.py
- `Eligibility and opt-in` --references--> `set_digest_subscription()`  [INFERRED]
  docs/specs/06-digest.md → src/public_mcp/server.py
- `Open questions` --references--> `send_digests()`  [INFERRED]
  docs/specs/06-digest.md → src/public_mcp/digest.py
- `Data quality` --references--> `report_outdated()`  [INFERRED]
  README.md → src/public_mcp/server.py
- `Entry points` --references--> `main()`  [INFERRED]
  docs/specs/01-system-overview.md → src/public_mcp/digest.py

## Import Cycles
- None detected.

## Communities (80 total, 23 thin omitted)

### Community 0 - "digest.py"
Cohesion: 0.06
Nodes (41): main(), _tool_map(), build_for_owner(), _build_message(), _chatter(), collect_pool(), _database_backend(), _digest_backend() (+33 more)

### Community 1 - "test_oauth.py"
Cohesion: 0.10
Nodes (14): _authorize_params(), register(), test_authorize_rejects_other_resources(), test_cancelled_login_returns_access_denied(), test_client_count_publishing_survives_storage_errors(), test_first_login_after_account_link_retries_once(), test_lifespan_publishes_client_count_and_closes_resources(), test_refused_authorization_is_logged() (+6 more)

### Community 2 - "ConnectionPool"
Cohesion: 0.15
Nodes (8): _close_quietly(), commit_if_supported(), ConnectionPool, get_pool(), _is_usable(), pool_size_from_env(), _Pooled, closed()

### Community 3 - "Parameters"
Cohesion: 0.04
Nodes (47): AllowedPattern, Default, Description, Type, Description, Value, AWSTemplateFormatVersion, AllowedPattern (+39 more)

### Community 4 - "test_server.py"
Cohesion: 0.17
Nodes (15): rpc(), test_assistant_guidance_and_private_labels(), test_delete_portfolio_card(), test_get_portfolio_database_failure_is_sanitized(), test_links_and_tools(), test_mcp_2_0_discovery_metadata_and_output_schemas(), test_mcp_endpoints_are_stateless_json(), test_public_tools_database_error_sanitization() (+7 more)

### Community 6 - "build-and-test"
Cohesion: 0.07
Nodes (33): name, needs, runs-on, steps, timeout-minutes, jobs, build-and-test, lint (+25 more)

### Community 7 - "conftest.py"
Cohesion: 0.10
Nodes (12): 06 Daily digest, Content, Eligibility and opt-in, Open questions, Sending, Unsubscribe, fresh_db_pools(), isolated_backend() (+4 more)

### Community 8 - "Properties"
Cohesion: 0.12
Nodes (16): RecoveryMechanisms, AllowAdminCreateUserOnly, PreSignUp, AccountRecoverySetting, AdminCreateUserConfig, AutoVerifiedAttributes, DeletionProtection, LambdaConfig (+8 more)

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
Cohesion: 0.11
Nodes (11): CardDeleteResult, CardMutationResult, DigestSubscriptionResult, DigestSubscriptionUpdateResult, _float(), PointProgramsResult, PortfolioResult, ReportResult (+3 more)

### Community 15 - "auth.py"
Cohesion: 0.10
Nodes (5): allowed_redirect_uris(), client_metadata_hosts(), CognitoSettings, _id_token_claims(), _UpstreamError

### Community 16 - "graphify-sync.yml"
Cohesion: 0.10
Nodes (20): runs-on, steps, timeout-minutes, concurrency, group, jobs, build-and-commit, name (+12 more)

### Community 17 - "ToolLimits"
Cohesion: 0.06
Nodes (14): 05 Limits and tool telemetry, HTTP limits, Open questions, Rate limiter, Telemetry and alerting, Tool quotas and research cap, metadata_routes(), _int_env() (+6 more)

### Community 18 - "test_add_card_saves_bonus_msr_and_notes"
Cohesion: 0.17
Nodes (3): add_card_tool(), test_add_card_owner_and_retry(), test_add_card_saves_bonus_msr_and_notes()

### Community 19 - "test_limits.py"
Cohesion: 0.07
Nodes (17): call(), Clock, limited_app(), test_bucket_allows_capacity_then_waits_and_refills(), test_bucket_memory_is_bounded(), test_client_ip(), test_daily_quota(), test_error_spike_alert_triggers_once_per_new_error_above_threshold() (+9 more)

### Community 20 - "_build_server"
Cohesion: 0.06
Nodes (66): Invariants, Recipes, Tokens, 04 Tools, Error handling, Open questions, Planning tools, Points balances (+58 more)

### Community 21 - ".__call__"
Cohesion: 0.12
Nodes (4): Storage and diagnostics, AuthorizeRejectionLog, AuthStorageError, _public_url()

### Community 22 - "main"
Cohesion: 0.33
Nodes (3): Entry points, main(), migrate_main()

### Community 23 - "RecordingConn"
Cohesion: 0.10
Nodes (5): _migration_names(), RecordingConn, test_auth_store_sweeps_stale_records_only_when_logins_or_clients_start(), test_migrate_applies_pending_files_in_order_under_a_lock(), test_migrate_creates_the_schema_only_when_missing()

### Community 24 - "guard"
Cohesion: 0.17
Nodes (11): permissions, runs-on, steps, jobs, guard, name, on, pull_request (+3 more)

### Community 25 - "Properties"
Cohesion: 0.14
Nodes (14): ZipFile, Variables, Properties, Type, Code, Description, Environment, Handler (+6 more)

### Community 26 - "test_digest.py"
Cohesion: 0.27
Nodes (5): _sample_pool(), test_build_for_owner_personalizes_or_stays_generic(), test_polish_nll_ongoing_compact_promo_offers_preheader_and_word_trim(), test_render_generic_vs_personalized_and_html_escaping(), _ts()

### Community 27 - "Properties"
Cohesion: 0.18
Nodes (11): Properties, AllowedOAuthFlows, AllowedOAuthFlowsUserPoolClient, AllowedOAuthScopes, CallbackURLs, ClientName, EnableTokenRevocation, ExplicitAuthFlows (+3 more)

### Community 28 - "Properties"
Cohesion: 0.22
Nodes (9): Properties, ClientId, Domain, ManagedLoginVersion, UseCognitoProvidedValues, UserPoolId, UserPoolDomain, Properties (+1 more)

### Community 29 - "create_app"
Cohesion: 0.14
Nodes (8): create_app(), _research_backend(), test_entry_points_load_dotenv_from_the_working_directory(), test_health_endpoint(), test_planning_tool_errors_are_sanitized(), test_portfolio_isolation(), call(), test_ready_is_503_without_leaking_database_errors()

### Community 30 - "Properties"
Cohesion: 0.15
Nodes (13): email, email_verified, Condition, Properties, Type, AttributeMapping, ProviderDetails, ProviderName (+5 more)

### Community 31 - "FakeDbConn"
Cohesion: 0.10
Nodes (15): FakeDbConn, test_connection_pool_bounds_concurrency_and_times_out(), factory(), test_connection_pool_closes_connections_idle_too_long(), factory(), test_connection_pool_recycles_expired_and_closed_connections(), factory(), test_connection_pool_reuses_and_commits() (+7 more)

### Community 32 - "authorize"
Cohesion: 0.19
Nodes (13): authorize(), cimd(), test_antigravity_published_identity_is_allowed(), test_authorize_refuses_past_the_pending_ceiling(), test_bad_metadata_documents_are_rejected(), test_disallowed_redirects_are_dropped_from_documents(), test_loopback_redirects_match_any_port(), test_metadata_documents_only_fetched_from_allowed_urls() (+5 more)

### Community 33 - "test_balances.py"
Cohesion: 0.09
Nodes (12): call_tool(), rpc(), test_balance_tools_are_link_scoped_and_replace_totals(), test_balance_validation_reason_reaches_the_model(), test_card_validation_reason_reaches_the_model(), test_database_failure_is_sanitized(), test_update_card_validation_reason_reaches_the_model(), test_run_cases_blocks_writes_by_default_and_scrubs_errors() (+4 more)

### Community 34 - "test_balances.py"
Cohesion: 0.14
Nodes (8): register_starter_prompts(), make_prompt(), client(), rpc(), test_every_tool_named_in_guidance_is_registered(), test_prompt_discovery(), test_prompt_retrieval(), test_unknown_prompt()

### Community 35 - "_db.sh"
Cohesion: 0.31
Nodes (5): fail(), pick(), require_db(), _db.sh script, sql()

### Community 39 - "Resources"
Cohesion: 0.29
Nodes (7): Type, Type, Resources, AppClient, ManagedLoginStyle, UserPool, Type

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
Cohesion: 0.22
Nodes (4): _parse_personal_tables(), test_insights_signatures_match_planning_tools(), test_personal_tables_list_is_non_empty_and_unique(), test_public_mcp_db_role_least_privilege()

### Community 44 - "MemoryStore"
Cohesion: 0.20
Nodes (6): MemoryStore, test_access_tokens_are_cached_briefly_and_evicted_on_revoke(), get(), test_metadata_cache_is_bounded(), test_registered_clients_expire_when_idle_and_slide_on_use(), test_registration_publishes_current_client_count()

### Community 49 - "Statement"
Cohesion: 0.18
Nodes (12): Statement, Version, Statement, Properties, Type, AssumeRolePolicyDocument, ManagedPolicyArns, PreSignUpRole (+4 more)

### Community 50 - "eval_tools.py"
Cohesion: 0.33
Nodes (6): EvalCase, EvalResult, ModelTurn, run_cases(), score_run(), summary()

### Community 51 - "user-access.sh"
Cohesion: 0.67
Nodes (5): cognito(), have_aws(), user-access.sh script, usage(), valid_email()

### Community 52 - "HttpRateLimits"
Cohesion: 0.29
Nodes (4): 02 HTTP surface, Requirements, Routes, HttpRateLimits

### Community 53 - "sign_in"
Cohesion: 0.29
Nodes (11): call_portfolio(), exchange(), id_token(), sign_in(), test_callback_rejects_bad_id_tokens(), test_codes_are_single_use_and_refresh_rotates(), test_disabled_users_cannot_sign_in(), test_metadata_and_unauthenticated_requests() (+3 more)

### Community 55 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): After merge, Summary, Testing

### Community 56 - "07 Data, migrations, and database access"
Cohesion: 0.20
Nodes (8): 07 Data, migrations, and database access, Connection pools (`db_pool.py`), Database role (`scripts/create-db-role.sh`), Migrations, Ownership, `public_mcp_auth` schema, close_all_pools(), lifespan()

### Community 62 - "._client_from_document"
Cohesion: 0.22
Nodes (4): _cache_seconds(), is_allowed_redirect(), _metadata_url_ok(), _PublishedClient

### Community 65 - "01 System overview"
Cohesion: 0.25
Nodes (7): 01 System overview, Actors, Configuration, Purpose, Scope, System requirements, Trust boundaries

### Community 66 - "03 OAuth sign-in"
Cohesion: 0.25
Nodes (7): 03 OAuth sign-in, Authorization and login, Client ID Metadata Documents, Client registration, Constants, Metadata, Open questions

### Community 67 - "specs/README.md"
Cohesion: 0.33
Nodes (3): Conventions, Keeping specs current, Specifications

### Community 68 - "PasswordPolicy"
Cohesion: 0.29
Nodes (7): MinimumLength, RequireLowercase, RequireNumbers, RequireSymbols, RequireUppercase, PasswordPolicy, Policies

### Community 69 - "fixture"
Cohesion: 0.29
Nodes (4): cognito_tokens(), portfolio_owners(), published(), store()

### Community 70 - "test_every_public_tool_sanitizes_database_errors"
Cohesion: 0.33
Nodes (5): test_every_public_tool_sanitizes_database_errors(), failing(), failing_document(), test_invalid_secrets(), test_planning_tools_bind_each_link_to_its_owner()

### Community 73 - "08 Operations"
Cohesion: 0.33
Nodes (5): 08 Operations, Admin scripts, Alerting, CI/CD, Cognito stack (`infra/cognito.yaml`, stack `churning-mcp-auth`, `us-east-1`)

### Community 74 - "Schema"
Cohesion: 0.40
Nodes (5): Schema, AttributeDataType, Mutable, Name, Required

## Knowledge Gaps
- **1 isolated node(s):** `public-mcp`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 523 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **23 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_app()` connect `create_app` to `digest.py`, `test_server.py`, `CognitoOAuthProvider`, `PostgresAuthStore`, `public_mcp/server.py`, `auth.py`, `ToolLimits`, `_build_server`, `main`, `test_backend_contract.py`, `07 Data, migrations, and database access`, `test_every_public_tool_sanitizes_database_errors`, `test_ready_reports_database_state_and_caches_the_check`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `create_app()` (e.g. with `Layout` and `health_check()`) actually correct?**
  _`create_app()` has 22 INFERRED edges - model-reasoned connections that need verification._
- **What connects `public-mcp` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `digest.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06164383561643835 - nodes in this community are weakly interconnected._
- **Why does `CognitoOAuthProvider` connect `CognitoOAuthProvider` to `auth.py`, `ToolLimits`, `create_app`, `._client_from_document`, `.handle_callback`, `03 OAuth sign-in`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `_build_server()` (e.g. with `Invariants` and `Recipes`) actually correct?**
  _`_build_server()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_oauth.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09852216748768473 - nodes in this community are weakly interconnected._