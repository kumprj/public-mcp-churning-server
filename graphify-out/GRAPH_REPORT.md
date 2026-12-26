# Graph Report - public-mcp-churning-server  (2026-12-26)

## Corpus Check
- 59 files · ~50,928 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .lock 1)

## Summary
- 1273 nodes · 2120 edges · 98 communities (69 shown, 29 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 204 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `cc21e0c9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- digest.py
- register
- test_balances.py
- Parameters
- create_app
- CognitoOAuthProvider
- build-and-test
- db_pool.py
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
- pooled_connection
- test_limits.py
- Tools
- .__call__
- _build_server
- RecordingConn
- guard
- Properties
- test_digest.py
- Properties
- Properties
- pytest
- Properties
- FakeDbConn
- authorize
- eval_tools.py
- add_portfolio_card
- _db.sh
- test_digest_tools_reuse_pooled_connections
- test_send_digests_reuses_write_connection_and_purges_expired_once
- Resources
- _safe_tool_error
- Properties
- Properties
- conftest.py
- MemoryStore
- _FakeSMTP
- test_digest_mcp_tools_owner_isolation_and_privacy
- test_send_digests_per_recipient_dedupe_and_error_isolation
- test_unsubscribe_endpoint_get_post_and_errors
- Statement
- create_app
- user-access.sh
- test_every_public_tool_sanitizes_database_errors
- sign_in
- metrics.py
- pull_request_template.md
- specs/README.md
- AuthStore
- test_collect_pool_uses_document_assessments_and_promotional_offers
- create-db-role.sh
- link-portfolio.sh
- CLAUDE.md
- ._client_from_document
- public-mcp
- authorize
- ConnectionPool
- Starter prompts
- _send_with
- fixture
- test_send_digests_reports_mail_server_failures_without_a_traceback
- test_add_card_takes_the_owner_advisory_lock_first
- test_db_pool.py
- inquiry_tools
- 07 Data, migrations, and database access
- test_inquiries.py
- test_eval_llm_tools.py
- test_add_card_reuses_pooled_connection
- _spike_harness
- add_card_tool
- HttpRateLimits
- .__call__
- 01 System overview
- PasswordPolicy
- public_mcp
- main
- 06 Daily digest
- 08 Operations
- Schema
- test_usage_log_reports_deltas_without_identifiers
- test_ready_reports_database_state_and_caches_the_check
- test_card_cap
- _safe_tool_error
- test_portfolio_isolation
- test_only_heavy_public_tools_take_a_research_slot
- test_server_logs_usage_periodically_and_on_shutdown
- test_wrapped_tools_keep_their_signature

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 38 edges
2. `CognitoOAuthProvider` - 26 edges
3. `_build_server()` - 25 edges
4. `send_digests()` - 21 edges
5. `register()` - 21 edges
6. `planning_tools()` - 20 edges
7. `rpc()` - 19 edges
8. `FakeDbConn` - 18 edges
9. `ConnectionPool` - 16 edges
10. `ToolLimits` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Planning tools` --references--> `find_transfer_routes()`  [INFERRED]
  docs/specs/04-tools.md → src/public_mcp/server.py
- `Data quality` --references--> `report_outdated()`  [INFERRED]
  README.md → src/public_mcp/server.py
- `Reports and digest` --references--> `get_digest_subscription()`  [INFERRED]
  docs/specs/04-tools.md → src/public_mcp/server.py
- `Eligibility and opt-in` --references--> `set_digest_subscription()`  [INFERRED]
  docs/specs/06-digest.md → src/public_mcp/server.py
- `Layout` --references--> `assistant_instructions()`  [INFERRED]
  AGENTS.md → src/public_mcp/server.py

## Import Cycles
- None detected.

## Communities (98 total, 29 thin omitted)

### Community 0 - "digest.py"
Cohesion: 0.07
Nodes (40): build_for_owner(), _build_message(), _chatter(), collect_pool(), _database_backend(), _digest_backend(), DigestData, DigestPool (+32 more)

### Community 1 - "register"
Cohesion: 0.17
Nodes (12): _authorize_params(), register(), test_authorize_rejects_other_resources(), test_cancelled_login_returns_access_denied(), test_first_login_after_account_link_retries_once(), test_refused_authorization_is_logged(), test_refused_redirect_is_logged_without_query(), test_registration_allows_loopback() (+4 more)

### Community 2 - "test_balances.py"
Cohesion: 0.20
Nodes (9): call_tool(), rpc(), test_balance_tools_are_link_scoped_and_replace_totals(), test_balance_validation_reason_reaches_the_model(), test_card_validation_reason_reaches_the_model(), test_database_failure_is_sanitized(), test_update_card_validation_reason_reaches_the_model(), test_tool_quota_is_per_owner() (+1 more)

### Community 3 - "Parameters"
Cohesion: 0.04
Nodes (47): AllowedPattern, Default, Description, Type, Description, Value, AWSTemplateFormatVersion, AllowedPattern (+39 more)

### Community 4 - "create_app"
Cohesion: 0.14
Nodes (15): rpc(), test_assistant_guidance_and_private_labels(), test_delete_portfolio_card(), test_get_portfolio_database_failure_is_sanitized(), test_links_and_tools(), test_main_binds_loopback_without_access_log_or_proxy_headers(), test_mcp_2_0_discovery_metadata_and_output_schemas(), test_mcp_endpoints_are_stateless_json() (+7 more)

### Community 6 - "build-and-test"
Cohesion: 0.07
Nodes (33): name, needs, runs-on, steps, timeout-minutes, jobs, build-and-test, lint (+25 more)

### Community 7 - "db_pool.py"
Cohesion: 0.16
Nodes (3): commit_if_supported(), get_pool(), pool_size_from_env()

### Community 8 - "Properties"
Cohesion: 0.12
Nodes (16): RecoveryMechanisms, AllowAdminCreateUserOnly, PreSignUp, AccountRecoverySetting, AdminCreateUserConfig, AutoVerifiedAttributes, DeletionProtection, LambdaConfig (+8 more)

### Community 9 - "test_presignup.py"
Cohesion: 0.07
Nodes (29): main(), _tool_map(), committed_graph_message(), local_graph_message(), main(), message(), pending_docs(), render() (+21 more)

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
Cohesion: 0.08
Nodes (23): 1. Get the connector URL, 2. Connect your app, 3. Check it works, 4. Try a first command, 5. Add your cards (optional), 6. Add your hard inquiries (optional), Access and data isolation, Contributing and CI (+15 more)

### Community 14 - "public_mcp/server.py"
Cohesion: 0.16
Nodes (11): CardDeleteResult, CardMutationResult, DigestSubscriptionResult, DigestSubscriptionUpdateResult, InquiriesResult, InquiryDeleteResult, PointProgramsResult, PortfolioResult (+3 more)

### Community 15 - "auth.py"
Cohesion: 0.08
Nodes (6): allowed_redirect_uris(), client_metadata_hosts(), CognitoSettings, _id_token_claims(), _page(), _UpstreamError

### Community 16 - "graphify-sync.yml"
Cohesion: 0.10
Nodes (20): runs-on, steps, timeout-minutes, concurrency, group, jobs, build-and-commit, name (+12 more)

### Community 17 - "ToolLimits"
Cohesion: 0.06
Nodes (14): 05 Limits and tool telemetry, HTTP limits, Open questions, Rate limiter, Telemetry and alerting, Tool quotas and research cap, metadata_routes(), _int_env() (+6 more)

### Community 18 - "pooled_connection"
Cohesion: 0.24
Nodes (12): LLM evals (`eval_tools.py`, `scripts/evaluate_llm_tools.py`), Daily digest emails for subscribers, Running it publicly, pooled_connection(), add_portfolio_card(), ready_check(), _database_backend(), _database_ready() (+4 more)

### Community 19 - "test_limits.py"
Cohesion: 0.12
Nodes (9): Clock, limited_app(), test_bucket_allows_capacity_then_waits_and_refills(), test_bucket_memory_is_bounded(), test_client_ip(), test_daily_quota(), test_general_limit_and_unlimited_health(), test_register_is_limited_overall_across_ips() (+1 more)

### Community 20 - "Tools"
Cohesion: 0.25
Nodes (16): Tools, _insights_backend(), planning_tools(), check_chase_5_24(), evaluate_card_application_rules(), evaluate_card_renewal(), find_transfer_routes(), get_active_offers() (+8 more)

### Community 21 - ".__call__"
Cohesion: 0.08
Nodes (11): 03 OAuth sign-in, Authorization and login, Client ID Metadata Documents, Client registration, Constants, Metadata, Open questions, Storage and diagnostics (+3 more)

### Community 22 - "_build_server"
Cohesion: 0.14
Nodes (13): Invariants, Recipes, Tokens, Registration invariants, signed_in_owner(), assistant_instructions(), _build_server(), add() (+5 more)

### Community 23 - "RecordingConn"
Cohesion: 0.10
Nodes (5): _migration_names(), RecordingConn, test_auth_store_sweeps_stale_records_only_when_logins_or_clients_start(), test_migrate_applies_pending_files_in_order_under_a_lock(), test_migrate_creates_the_schema_only_when_missing()

### Community 24 - "guard"
Cohesion: 0.17
Nodes (11): permissions, runs-on, steps, jobs, guard, name, on, pull_request (+3 more)

### Community 25 - "Properties"
Cohesion: 0.17
Nodes (12): ZipFile, Variables, Properties, Code, Description, Environment, Handler, MemorySize (+4 more)

### Community 26 - "test_digest.py"
Cohesion: 0.22
Nodes (6): _sample_pool(), test_build_for_owner_personalizes_or_stays_generic(), test_digest_cli_publishes_failures_and_exits_nonzero(), test_polish_nll_ongoing_compact_promo_offers_preheader_and_word_trim(), test_render_generic_vs_personalized_and_html_escaping(), _ts()

### Community 27 - "Properties"
Cohesion: 0.18
Nodes (11): Properties, AllowedOAuthFlows, AllowedOAuthFlowsUserPoolClient, AllowedOAuthScopes, CallbackURLs, ClientName, EnableTokenRevocation, ExplicitAuthFlows (+3 more)

### Community 28 - "Properties"
Cohesion: 0.18
Nodes (11): Properties, Type, ClientId, Domain, ManagedLoginVersion, UseCognitoProvidedValues, UserPoolId, ManagedLoginStyle (+3 more)

### Community 29 - "pytest"
Cohesion: 0.23
Nodes (5): _parse_personal_tables(), test_insights_signatures_match_planning_tools(), test_personal_tables_list_is_non_empty_and_unique(), test_public_mcp_db_role_least_privilege(), test_connection_pool_rollback_and_discard_on_operational_error()

### Community 30 - "Properties"
Cohesion: 0.15
Nodes (13): email, email_verified, Condition, Properties, Type, AttributeMapping, ProviderDetails, ProviderName (+5 more)

### Community 31 - "FakeDbConn"
Cohesion: 0.14
Nodes (4): FakeDbConn, factory(), test_get_pool_is_stable_for_bound_methods(), connect()

### Community 32 - "authorize"
Cohesion: 0.12
Nodes (8): test_bad_metadata_documents_are_rejected(), test_client_count_publishing_survives_storage_errors(), test_lifespan_publishes_client_count_and_closes_resources(), test_metadata_documents_only_fetched_from_allowed_urls(), test_partial_or_invalid_cognito_config_fails_fast(), test_redirect_wildcards_need_a_path(), test_registration_allows_other_chat_apps(), test_registration_rejects_unlisted_redirects()

### Community 33 - "eval_tools.py"
Cohesion: 0.10
Nodes (14): EvalCase, EvalResult, ModelTurn, run_cases(), score_run(), summary(), register_starter_prompts(), make_prompt() (+6 more)

### Community 34 - "add_portfolio_card"
Cohesion: 0.19
Nodes (10): Portfolio tools, _cards_backend(), _catalog_names(), delete_card_tool(), delete_portfolio_card(), _float(), update_portfolio_card(), _validate_annual_fee() (+2 more)

### Community 35 - "_db.sh"
Cohesion: 0.31
Nodes (5): fail(), pick(), require_db(), _db.sh script, sql()

### Community 39 - "Resources"
Cohesion: 0.29
Nodes (7): Type, Type, Resources, AppClient, PreSignUpFunction, UserPool, Type

### Community 40 - "_safe_tool_error"
Cohesion: 0.20
Nodes (9): 04 Tools, Error handling, Planning tools, Public research tools, Reports and digest, paged_document(), get_document(), test_get_document_pages_long_bodies() (+1 more)

### Community 41 - "Properties"
Cohesion: 0.29
Nodes (7): Version, Properties, Type, PolicyDocument, PolicyName, Roles, PreSignUpPoolAccess

### Community 42 - "Properties"
Cohesion: 0.29
Nodes (7): Properties, Type, Action, FunctionName, Principal, SourceArn, PreSignUpInvoke

### Community 43 - "conftest.py"
Cohesion: 0.16
Nodes (5): fresh_db_pools(), isolated_backend(), research_tool(), tool(), unavailable()

### Community 44 - "MemoryStore"
Cohesion: 0.20
Nodes (6): MemoryStore, test_access_tokens_are_cached_briefly_and_evicted_on_revoke(), get(), test_metadata_cache_is_bounded(), test_registered_clients_expire_when_idle_and_slide_on_use(), test_registration_publishes_current_client_count()

### Community 49 - "Statement"
Cohesion: 0.18
Nodes (12): Statement, Version, Statement, Properties, Type, AssumeRolePolicyDocument, ManagedPolicyArns, PreSignUpRole (+4 more)

### Community 50 - "create_app"
Cohesion: 0.17
Nodes (7): create_app(), lifespan(), log_usage_periodically(), test_entry_points_load_dotenv_from_the_working_directory(), test_health_endpoint(), test_planning_tool_errors_are_sanitized(), test_ready_is_503_without_leaking_database_errors()

### Community 51 - "user-access.sh"
Cohesion: 0.67
Nodes (5): cognito(), have_aws(), user-access.sh script, usage(), valid_email()

### Community 52 - "test_every_public_tool_sanitizes_database_errors"
Cohesion: 0.33
Nodes (5): test_every_public_tool_sanitizes_database_errors(), failing(), failing_document(), test_invalid_secrets(), test_planning_tools_bind_each_link_to_its_owner()

### Community 53 - "sign_in"
Cohesion: 0.29
Nodes (11): call_portfolio(), exchange(), id_token(), sign_in(), test_callback_rejects_bad_id_tokens(), test_codes_are_single_use_and_refresh_rotates(), test_disabled_users_cannot_sign_in(), test_metadata_and_unauthenticated_requests() (+3 more)

### Community 54 - "metrics.py"
Cohesion: 0.24
Nodes (4): publish_digest_failures(), publish_registered_clients(), publish_tool_errors(), _put_count()

### Community 55 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): After merge, Summary, Testing

### Community 56 - "specs/README.md"
Cohesion: 0.20
Nodes (5): 02 HTTP surface, Routes, Conventions, Keeping specs current, Specifications

### Community 62 - "._client_from_document"
Cohesion: 0.22
Nodes (4): _cache_seconds(), is_allowed_redirect(), _metadata_url_ok(), _PublishedClient

### Community 65 - "authorize"
Cohesion: 0.24
Nodes (9): authorize(), cimd(), test_antigravity_published_identity_is_allowed(), test_authorize_refuses_past_the_pending_ceiling(), test_ceiling_counts_are_cached_and_follow_local_writes(), test_consumed_logins_free_their_pending_slot(), test_disallowed_redirects_are_dropped_from_documents(), test_loopback_redirects_match_any_port() (+1 more)

### Community 66 - "ConnectionPool"
Cohesion: 0.27
Nodes (5): _close_quietly(), ConnectionPool, _is_usable(), _Pooled, closed()

### Community 67 - "Starter prompts"
Cohesion: 0.19
Nodes (14): Points balances, 09 Assistant guidance, Server instructions, Starter prompts, balance_tools(), get_point_balances(), list_point_programs(), set_point_balance() (+6 more)

### Community 69 - "fixture"
Cohesion: 0.29
Nodes (4): cognito_tokens(), portfolio_owners(), published(), store()

### Community 72 - "test_db_pool.py"
Cohesion: 0.18
Nodes (10): test_connection_pool_bounds_concurrency_and_times_out(), factory(), test_connection_pool_closes_connections_idle_too_long(), factory(), test_connection_pool_recycles_expired_and_closed_connections(), factory(), test_connection_pool_reuses_and_commits(), factory() (+2 more)

### Community 73 - "inquiry_tools"
Cohesion: 0.53
Nodes (6): Hard inquiries, _inquiries_backend(), inquiry_tools(), delete_inquiry(), get_inquiries(), record_inquiries()

### Community 74 - "07 Data, migrations, and database access"
Cohesion: 0.22
Nodes (7): 07 Data, migrations, and database access, Connection pools (`db_pool.py`), Database role (`scripts/create-db-role.sh`), Migrations, Ownership, `public_mcp_auth` schema, close_all_pools()

### Community 75 - "test_inquiries.py"
Cohesion: 0.18
Nodes (10): boom(), call(), rpc(), run(), test_bad_input_never_reaches_the_backend(), test_errors_are_sanitized(), test_inquiries_are_scoped_to_each_connection(), record() (+2 more)

### Community 76 - "test_eval_llm_tools.py"
Cohesion: 0.25
Nodes (3): test_run_cases_blocks_writes_by_default_and_scrubs_errors(), executor(), test_run_cases_executes_multi_turn_tool_loop_and_summarizes()

### Community 78 - "_spike_harness"
Cohesion: 0.31
Nodes (5): call(), _spike_harness(), test_error_spike_after_long_healthy_run_still_alerts(), test_error_spike_alerts_once_per_window(), test_error_spike_samples_are_bounded()

### Community 79 - "add_card_tool"
Cohesion: 0.17
Nodes (3): add_card_tool(), test_add_card_owner_and_retry(), test_add_card_saves_bonus_msr_and_notes()

### Community 82 - "01 System overview"
Cohesion: 0.29
Nodes (7): 01 System overview, Actors, Configuration, Purpose, Scope, System requirements, Trust boundaries

### Community 83 - "PasswordPolicy"
Cohesion: 0.29
Nodes (7): MinimumLength, RequireLowercase, RequireNumbers, RequireSymbols, RequireUppercase, PasswordPolicy, Policies

### Community 85 - "main"
Cohesion: 0.33
Nodes (3): Entry points, main(), migrate_main()

### Community 86 - "06 Daily digest"
Cohesion: 0.33
Nodes (6): 06 Daily digest, Content, Eligibility and opt-in, Sending, Unsubscribe, portfolio_lines()

### Community 87 - "08 Operations"
Cohesion: 0.33
Nodes (5): 08 Operations, Admin scripts, Alerting, CI/CD, Cognito stack (`infra/cognito.yaml`, stack `churning-mcp-auth`, `us-east-1`)

### Community 88 - "Schema"
Cohesion: 0.40
Nodes (5): Schema, AttributeDataType, Mutable, Name, Required

### Community 89 - "test_usage_log_reports_deltas_without_identifiers"
Cohesion: 0.40
Nodes (3): test_telemetry_counts_calls_empty_errors_and_rate_limits(), search_data_points(), test_usage_log_reports_deltas_without_identifiers()

### Community 93 - "test_portfolio_isolation"
Cohesion: 0.50
Nodes (3): _research_backend(), test_portfolio_isolation(), call()

## Knowledge Gaps
- **1 isolated node(s):** `public-mcp`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 563 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_app()` connect `create_app` to `digest.py`, `create_app`, `CognitoOAuthProvider`, `PostgresAuthStore`, `public_mcp/server.py`, `auth.py`, `ToolLimits`, `pooled_connection`, `_build_server`, `pytest`, `test_every_public_tool_sanitizes_database_errors`, `main`, `test_ready_reports_database_state_and_caches_the_check`, `test_portfolio_isolation`?**
  _High betweenness centrality (0.037) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `create_app()` (e.g. with `Layout` and `health_check()`) actually correct?**
  _`create_app()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `public-mcp` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `digest.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06965174129353234 - nodes in this community are weakly interconnected._
- **Why does `Tools` connect `Tools` to `Public Churning MCP`, `pooled_connection`, `add_portfolio_card`, `_safe_tool_error`, `Starter prompts`, `inquiry_tools`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `_build_server()` (e.g. with `Invariants` and `Recipes`) actually correct?**
  _`_build_server()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `Parameters` be split into smaller, more focused modules?**
  _Cohesion score 0.041666666666666664 - nodes in this community are weakly interconnected._