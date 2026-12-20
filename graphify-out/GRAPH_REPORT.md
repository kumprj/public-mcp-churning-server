# Graph Report - public-mcp-churning-server  (2026-12-20)

## Corpus Check
- 54 files · ~48,280 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .lock 1)

## Summary
- 1231 nodes · 2029 edges · 94 communities (65 shown, 29 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 185 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a11508ab`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- digest.py
- register
- _cards_backend
- Parameters
- client
- CognitoOAuthProvider
- build-and-test
- test_balances.py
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
- _build_server
- RecordingConn
- guard
- Properties
- test_digest.py
- Properties
- Properties
- set_digest_subscription
- Properties
- FakeDbConn
- authorize
- test_onboarding.py
- add_portfolio_card
- _db.sh
- test_digest_tools_reuse_pooled_connections
- test_send_digests_reuses_write_connection_and_purges_expired_once
- limits.py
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
- eval_tools.py
- user-access.sh
- test_every_public_tool_sanitizes_database_errors
- sign_in
- metrics.py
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
- authorize
- 03 OAuth sign-in
- 04 Tools
- _send_with
- fixture
- test_send_digests_reports_mail_server_failures_without_a_traceback
- test_add_card_takes_the_owner_advisory_lock_first
- Properties
- RateLimiter
- specs/README.md
- HttpRateLimits
- .__call__
- test_add_card_reuses_pooled_connection
- 05 Limits and tool telemetry
- 06 Daily digest
- 08 Operations
- metadata_routes
- create_app
- test_eval_llm_tools.py
- _spike_harness
- public_mcp
- test_update_portfolio_card_database_error_sanitization
- test_usage_log_reports_deltas_without_identifiers
- test_card_cap
- test_ready_reports_database_state_and_caches_the_check
- test_only_heavy_public_tools_take_a_research_slot
- test_server_logs_usage_periodically_and_on_shutdown
- test_wrapped_tools_keep_their_signature
- test_main_binds_loopback_without_access_log_or_proxy_headers

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 38 edges
2. `CognitoOAuthProvider` - 26 edges
3. `_build_server()` - 24 edges
4. `send_digests()` - 21 edges
5. `register()` - 21 edges
6. `Tools` - 21 edges
7. `rpc()` - 19 edges
8. `FakeDbConn` - 18 edges
9. `planning_tools()` - 17 edges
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
- `Starter prompts` --references--> `list_point_programs()`  [INFERRED]
  docs/specs/09-assistant-guidance.md → src/public_mcp/server.py

## Import Cycles
- None detected.

## Communities (94 total, 29 thin omitted)

### Community 0 - "digest.py"
Cohesion: 0.06
Nodes (43): main(), _tool_map(), commit_if_supported(), build_for_owner(), _build_message(), _chatter(), collect_pool(), _database_backend() (+35 more)

### Community 1 - "register"
Cohesion: 0.17
Nodes (12): _authorize_params(), register(), test_authorize_rejects_other_resources(), test_cancelled_login_returns_access_denied(), test_first_login_after_account_link_retries_once(), test_refused_authorization_is_logged(), test_refused_redirect_is_logged_without_query(), test_registration_allows_loopback() (+4 more)

### Community 2 - "_cards_backend"
Cohesion: 0.29
Nodes (4): _cards_backend(), _catalog_names(), test_add_card_saves_catalog_names_when_the_backend_offers_them(), test_list_results_carry_count_only()

### Community 3 - "Parameters"
Cohesion: 0.04
Nodes (47): AllowedPattern, Default, Description, Type, Description, Value, AWSTemplateFormatVersion, AllowedPattern (+39 more)

### Community 4 - "client"
Cohesion: 0.18
Nodes (14): _research_backend(), rpc(), test_assistant_guidance_and_private_labels(), test_delete_portfolio_card(), test_get_portfolio_database_failure_is_sanitized(), test_links_and_tools(), test_mcp_2_0_discovery_metadata_and_output_schemas(), test_mcp_endpoints_are_stateless_json() (+6 more)

### Community 6 - "build-and-test"
Cohesion: 0.07
Nodes (33): name, needs, runs-on, steps, timeout-minutes, jobs, build-and-test, lint (+25 more)

### Community 7 - "test_balances.py"
Cohesion: 0.18
Nodes (9): call_tool(), rpc(), test_balance_tools_are_link_scoped_and_replace_totals(), test_balance_validation_reason_reaches_the_model(), test_card_validation_reason_reaches_the_model(), test_database_failure_is_sanitized(), test_update_card_validation_reason_reaches_the_model(), test_tool_quota_is_per_owner() (+1 more)

### Community 8 - "Properties"
Cohesion: 0.07
Nodes (28): RecoveryMechanisms, AllowAdminCreateUserOnly, PreSignUp, MinimumLength, RequireLowercase, RequireNumbers, RequireSymbols, RequireUppercase (+20 more)

### Community 9 - "test_presignup.py"
Cohesion: 0.13
Nodes (19): attr(), event(), FakeCognito, lambda_source(), run(), run(), test_closed_signups_allow_admin_created_users(), test_closed_signups_refuse_new_google_accounts() (+11 more)

### Community 10 - "PostgresAuthStore"
Cohesion: 0.08
Nodes (15): Commands, Conventions, Layout, What this is, 01 System overview, Actors, Configuration, Entry points (+7 more)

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
Cohesion: 0.14
Nodes (9): CardDeleteResult, CardMutationResult, DigestSubscriptionResult, DigestSubscriptionUpdateResult, main(), PointProgramsResult, PortfolioResult, ReportResult (+1 more)

### Community 15 - "auth.py"
Cohesion: 0.09
Nodes (5): allowed_redirect_uris(), client_metadata_hosts(), CognitoSettings, _id_token_claims(), _UpstreamError

### Community 16 - "graphify-sync.yml"
Cohesion: 0.10
Nodes (20): runs-on, steps, timeout-minutes, concurrency, group, jobs, build-and-commit, name (+12 more)

### Community 17 - "ToolLimits"
Cohesion: 0.14
Nodes (4): _is_empty_result(), ToolCounters, ToolLimits, limited()

### Community 18 - "test_add_card_saves_bonus_msr_and_notes"
Cohesion: 0.12
Nodes (8): add_card_tool(), _auth_store(), ready_check(), _database_backend(), _database_ready(), test_add_card_owner_and_retry(), test_add_card_saves_bonus_msr_and_notes(), test_ready_is_503_without_leaking_database_errors()

### Community 19 - "test_limits.py"
Cohesion: 0.12
Nodes (9): Clock, limited_app(), test_bucket_allows_capacity_then_waits_and_refills(), test_bucket_memory_is_bounded(), test_client_ip(), test_daily_quota(), test_general_limit_and_unlimited_health(), test_register_is_limited_overall_across_ips() (+1 more)

### Community 20 - "Tools"
Cohesion: 0.29
Nodes (15): Starter prompts, Tools, _insights_backend(), planning_tools(), check_chase_5_24(), evaluate_card_application_rules(), evaluate_card_renewal(), find_transfer_routes() (+7 more)

### Community 21 - ".__call__"
Cohesion: 0.12
Nodes (4): Storage and diagnostics, AuthorizeRejectionLog, AuthStorageError, _public_url()

### Community 22 - "_build_server"
Cohesion: 0.11
Nodes (15): Invariants, Recipes, Tokens, Registration invariants, signed_in_owner(), assistant_instructions(), _build_server(), add() (+7 more)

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

### Community 29 - "set_digest_subscription"
Cohesion: 0.47
Nodes (6): Daily digest emails for subscribers, Running it publicly, digest_tools(), _digest_personalization(), get_digest_subscription(), set_digest_subscription()

### Community 30 - "Properties"
Cohesion: 0.15
Nodes (13): email, email_verified, Condition, Properties, Type, AttributeMapping, ProviderDetails, ProviderName (+5 more)

### Community 31 - "FakeDbConn"
Cohesion: 0.05
Nodes (27): _close_quietly(), ConnectionPool, get_pool(), _is_usable(), pool_size_from_env(), _Pooled, pooled_connection(), _parse_personal_tables() (+19 more)

### Community 32 - "authorize"
Cohesion: 0.12
Nodes (8): test_bad_metadata_documents_are_rejected(), test_client_count_publishing_survives_storage_errors(), test_lifespan_publishes_client_count_and_closes_resources(), test_metadata_documents_only_fetched_from_allowed_urls(), test_partial_or_invalid_cognito_config_fails_fast(), test_redirect_wildcards_need_a_path(), test_registration_allows_other_chat_apps(), test_registration_rejects_unlisted_redirects()

### Community 33 - "test_onboarding.py"
Cohesion: 0.14
Nodes (8): register_starter_prompts(), make_prompt(), client(), rpc(), test_every_tool_named_in_guidance_is_registered(), test_prompt_discovery(), test_prompt_retrieval(), test_unknown_prompt()

### Community 34 - "add_portfolio_card"
Cohesion: 0.20
Nodes (14): Portfolio tools, 09 Assistant guidance, LLM evals (`eval_tools.py`, `scripts/evaluate_llm_tools.py`), Server instructions, add_portfolio_card(), set_point_balance(), delete_card_tool(), delete_portfolio_card() (+6 more)

### Community 35 - "_db.sh"
Cohesion: 0.31
Nodes (5): fail(), pick(), require_db(), _db.sh script, sql()

### Community 39 - "Resources"
Cohesion: 0.29
Nodes (7): Type, Type, Resources, AppClient, PreSignUpFunction, UserPool, Type

### Community 40 - "_safe_tool_error"
Cohesion: 0.20
Nodes (6): Public research tools, paged_document(), get_document(), _safe_tool_error(), test_get_document_pages_long_bodies(), search_card_offers()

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
Cohesion: 0.40
Nodes (6): Statement, Statement, Action, Effect, Principal, Resource

### Community 50 - "eval_tools.py"
Cohesion: 0.26
Nodes (6): EvalCase, EvalResult, ModelTurn, run_cases(), score_run(), summary()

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

### Community 56 - "07 Data, migrations, and database access"
Cohesion: 0.22
Nodes (7): 07 Data, migrations, and database access, Connection pools (`db_pool.py`), Database role (`scripts/create-db-role.sh`), Migrations, Ownership, `public_mcp_auth` schema, close_all_pools()

### Community 62 - "._client_from_document"
Cohesion: 0.24
Nodes (4): _cache_seconds(), is_allowed_redirect(), _metadata_url_ok(), _PublishedClient

### Community 65 - "authorize"
Cohesion: 0.24
Nodes (9): authorize(), cimd(), test_antigravity_published_identity_is_allowed(), test_authorize_refuses_past_the_pending_ceiling(), test_ceiling_counts_are_cached_and_follow_local_writes(), test_consumed_logins_free_their_pending_slot(), test_disallowed_redirects_are_dropped_from_documents(), test_loopback_redirects_match_any_port() (+1 more)

### Community 66 - "03 OAuth sign-in"
Cohesion: 0.25
Nodes (7): 03 OAuth sign-in, Authorization and login, Client ID Metadata Documents, Client registration, Constants, Metadata, Open questions

### Community 67 - "04 Tools"
Cohesion: 0.24
Nodes (9): 04 Tools, Error handling, Planning tools, Points balances, Reports and digest, balance_tools(), get_point_balances(), list_point_programs() (+1 more)

### Community 69 - "fixture"
Cohesion: 0.29
Nodes (4): cognito_tokens(), portfolio_owners(), published(), store()

### Community 72 - "Properties"
Cohesion: 0.33
Nodes (6): Version, Properties, Type, AssumeRolePolicyDocument, ManagedPolicyArns, PreSignUpRole

### Community 74 - "specs/README.md"
Cohesion: 0.33
Nodes (3): Conventions, Keeping specs current, Specifications

### Community 75 - "HttpRateLimits"
Cohesion: 0.29
Nodes (4): 02 HTTP surface, Requirements, Routes, HttpRateLimits

### Community 78 - "05 Limits and tool telemetry"
Cohesion: 0.33
Nodes (5): 05 Limits and tool telemetry, HTTP limits, Open questions, Telemetry and alerting, Tool quotas and research cap

### Community 79 - "06 Daily digest"
Cohesion: 0.33
Nodes (6): 06 Daily digest, Content, Eligibility and opt-in, Sending, Unsubscribe, portfolio_lines()

### Community 80 - "08 Operations"
Cohesion: 0.33
Nodes (5): 08 Operations, Admin scripts, Alerting, CI/CD, Cognito stack (`infra/cognito.yaml`, stack `churning-mcp-auth`, `us-east-1`)

### Community 82 - "create_app"
Cohesion: 0.20
Nodes (6): create_app(), lifespan(), log_usage_periodically(), test_entry_points_load_dotenv_from_the_working_directory(), test_health_endpoint(), test_planning_tool_errors_are_sanitized()

### Community 83 - "test_eval_llm_tools.py"
Cohesion: 0.25
Nodes (3): test_run_cases_blocks_writes_by_default_and_scrubs_errors(), executor(), test_run_cases_executes_multi_turn_tool_loop_and_summarizes()

### Community 84 - "_spike_harness"
Cohesion: 0.31
Nodes (5): call(), _spike_harness(), test_error_spike_after_long_healthy_run_still_alerts(), test_error_spike_alerts_once_per_window(), test_error_spike_samples_are_bounded()

### Community 86 - "test_update_portfolio_card_database_error_sanitization"
Cohesion: 0.33
Nodes (4): test_update_portfolio_card_database_error_sanitization(), test_update_portfolio_card_owner_sanitization(), test_update_portfolio_card_success_and_opened_on(), mock_update()

### Community 87 - "test_usage_log_reports_deltas_without_identifiers"
Cohesion: 0.40
Nodes (3): test_telemetry_counts_calls_empty_errors_and_rate_limits(), search_data_points(), test_usage_log_reports_deltas_without_identifiers()

## Knowledge Gaps
- **1 isolated node(s):** `public-mcp`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 553 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_app()` connect `create_app` to `digest.py`, `client`, `CognitoOAuthProvider`, `PostgresAuthStore`, `public_mcp/server.py`, `auth.py`, `test_add_card_saves_bonus_msr_and_notes`, `_build_server`, `FakeDbConn`, `test_every_public_tool_sanitizes_database_errors`, `test_update_portfolio_card_database_error_sanitization`, `test_ready_reports_database_state_and_caches_the_check`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `create_app()` (e.g. with `Layout` and `health_check()`) actually correct?**
  _`create_app()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `public-mcp` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `digest.py` be split into smaller, more focused modules?**
  _Cohesion score 0.056943056943056944 - nodes in this community are weakly interconnected._
- **Why does `CognitoOAuthProvider` connect `CognitoOAuthProvider` to `auth.py`, `_build_server`, `._client_from_document`, `.handle_callback`, `03 OAuth sign-in`, `create_app`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `_build_server()` (e.g. with `Invariants` and `Recipes`) actually correct?**
  _`_build_server()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `Parameters` be split into smaller, more focused modules?**
  _Cohesion score 0.041666666666666664 - nodes in this community are weakly interconnected._