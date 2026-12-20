# Graph Report - public-mcp-churning-server  (2026-12-20)

## Corpus Check
- 54 files · ~47,446 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .lock 1)

## Summary
- 1211 nodes · 1992 edges · 74 communities (54 shown, 20 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 184 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `661a10a5`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- preview_digest
- register
- pooled_connection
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
- limits.py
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
- _database_backend
- Properties
- FakeDbConn
- authorize
- test_balances.py
- add_portfolio_card
- _db.sh
- test_digest_tools_reuse_pooled_connections
- test_send_digests_reuses_write_connection_and_purges_expired_once
- digest.py
- Resources
- 04 Tools
- Properties
- Properties
- send_digests
- MemoryStore
- _FakeSMTP
- test_digest_mcp_tools_owner_isolation_and_privacy
- test_send_digests_per_recipient_dedupe_and_error_isolation
- test_unsubscribe_endpoint_get_post_and_errors
- Statement
- eval_tools.py
- user-access.sh
- render_digest_html
- sign_in
- Any
- pull_request_template.md
- specs/README.md
- AuthStore
- test_collect_pool_uses_document_assessments_and_promotional_offers
- create-db-role.sh
- link-portfolio.sh
- CLAUDE.md
- ._client_from_document
- public-mcp
- evaluate_llm_tools.py
- 03 OAuth sign-in
- handle_unsubscribe
- _send_with
- fixture
- test_send_digests_reports_mail_server_failures_without_a_traceback
- test_add_card_takes_the_owner_advisory_lock_first
- Properties
- test_client_count_publishing_survives_storage_errors

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 37 edges
2. `_build_server()` - 24 edges
3. `CognitoOAuthProvider` - 24 edges
4. `Tools` - 22 edges
5. `send_digests()` - 21 edges
6. `rpc()` - 19 edges
7. `register()` - 19 edges
8. `FakeDbConn` - 18 edges
9. `planning_tools()` - 17 edges
10. `ConnectionPool` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Planning tools` --references--> `find_transfer_routes()`  [INFERRED]
  docs/specs/04-tools.md → src/public_mcp/server.py
- `Data quality` --references--> `report_outdated()`  [INFERRED]
  README.md → src/public_mcp/server.py
- `Reports and digest` --references--> `get_digest_subscription()`  [INFERRED]
  docs/specs/04-tools.md → src/public_mcp/server.py
- `Eligibility and opt-in` --references--> `set_digest_subscription()`  [INFERRED]
  docs/specs/06-digest.md → src/public_mcp/server.py
- `Entry points` --references--> `main()`  [INFERRED]
  docs/specs/01-system-overview.md → src/public_mcp/digest.py

## Import Cycles
- None detected.

## Communities (74 total, 20 thin omitted)

### Community 0 - "preview_digest"
Cohesion: 0.18
Nodes (8): build_for_owner(), collect_pool(), _digest_backend(), DigestPool, _load_cards_by_owner(), _load_sent_by_owner(), preview_digest(), _reddit_backend()

### Community 1 - "register"
Cohesion: 0.17
Nodes (12): _authorize_params(), register(), test_authorize_rejects_other_resources(), test_cancelled_login_returns_access_denied(), test_first_login_after_account_link_retries_once(), test_refused_authorization_is_logged(), test_refused_redirect_is_logged_without_query(), test_registration_allows_loopback() (+4 more)

### Community 2 - "pooled_connection"
Cohesion: 0.29
Nodes (3): get_pool(), pool_size_from_env(), pooled_connection()

### Community 3 - "Parameters"
Cohesion: 0.04
Nodes (47): AllowedPattern, Default, Description, Type, Description, Value, AWSTemplateFormatVersion, AllowedPattern (+39 more)

### Community 4 - "create_app"
Cohesion: 0.07
Nodes (32): _cards_backend(), _catalog_names(), create_app(), _research_backend(), rpc(), test_add_card_saves_catalog_names_when_the_backend_offers_them(), test_assistant_guidance_and_private_labels(), test_delete_portfolio_card() (+24 more)

### Community 6 - "build-and-test"
Cohesion: 0.07
Nodes (33): name, needs, runs-on, steps, timeout-minutes, jobs, build-and-test, lint (+25 more)

### Community 7 - "conftest.py"
Cohesion: 0.06
Nodes (16): 06 Daily digest, Content, Eligibility and opt-in, Sending, Unsubscribe, fresh_db_pools(), isolated_backend(), portfolio_lines() (+8 more)

### Community 8 - "Properties"
Cohesion: 0.07
Nodes (28): RecoveryMechanisms, AllowAdminCreateUserOnly, PreSignUp, MinimumLength, RequireLowercase, RequireNumbers, RequireSymbols, RequireUppercase (+20 more)

### Community 9 - "test_presignup.py"
Cohesion: 0.14
Nodes (19): attr(), event(), FakeCognito, lambda_source(), run(), run(), test_closed_signups_allow_admin_created_users(), test_closed_signups_refuse_new_google_accounts() (+11 more)

### Community 10 - "PostgresAuthStore"
Cohesion: 0.22
Nodes (3): Layout, migrate(), PostgresAuthStore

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
Cohesion: 0.09
Nodes (14): Entry points, register_starter_prompts(), make_prompt(), CardDeleteResult, CardMutationResult, DigestSubscriptionResult, DigestSubscriptionUpdateResult, main() (+6 more)

### Community 15 - "auth.py"
Cohesion: 0.07
Nodes (7): allowed_redirect_uris(), client_metadata_hosts(), CognitoSettings, _id_token_claims(), metadata_routes(), _page(), _UpstreamError

### Community 16 - "graphify-sync.yml"
Cohesion: 0.10
Nodes (20): runs-on, steps, timeout-minutes, concurrency, group, jobs, build-and-commit, name (+12 more)

### Community 17 - "limits.py"
Cohesion: 0.05
Nodes (15): Requirements, Rate limiter, client_ip(), HttpRateLimits, _int_env(), _is_empty_result(), RateLimiter, _too_many_requests() (+7 more)

### Community 18 - "test_add_card_saves_bonus_msr_and_notes"
Cohesion: 0.11
Nodes (4): add_card_tool(), test_add_card_owner_and_retry(), test_add_card_reuses_pooled_connection(), test_add_card_saves_bonus_msr_and_notes()

### Community 19 - "test_limits.py"
Cohesion: 0.06
Nodes (19): call(), Clock, limited_app(), _spike_harness(), test_bucket_allows_capacity_then_waits_and_refills(), test_bucket_memory_is_bounded(), test_card_cap(), test_client_ip() (+11 more)

### Community 20 - "Tools"
Cohesion: 0.21
Nodes (21): Points balances, Starter prompts, Tools, balance_tools(), get_point_balances(), list_point_programs(), set_point_balance(), _balances_backend() (+13 more)

### Community 22 - "_build_server"
Cohesion: 0.09
Nodes (18): Commands, Conventions, Invariants, Recipes, What this is, Tokens, Registration invariants, signed_in_owner() (+10 more)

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

### Community 29 - "_database_backend"
Cohesion: 0.21
Nodes (11): Daily digest emails for subscribers, Running it publicly, _auth_store(), ready_check(), _database_backend(), _database_ready(), digest_tools(), _digest_personalization() (+3 more)

### Community 30 - "Properties"
Cohesion: 0.15
Nodes (13): email, email_verified, Condition, Properties, Type, AttributeMapping, ProviderDetails, ProviderName (+5 more)

### Community 31 - "FakeDbConn"
Cohesion: 0.06
Nodes (24): _close_quietly(), ConnectionPool, _is_usable(), _Pooled, _parse_personal_tables(), test_insights_signatures_match_planning_tools(), test_personal_tables_list_is_non_empty_and_unique(), test_public_mcp_db_role_least_privilege() (+16 more)

### Community 32 - "authorize"
Cohesion: 0.13
Nodes (14): authorize(), cimd(), test_antigravity_published_identity_is_allowed(), test_authorize_refuses_past_the_pending_ceiling(), test_bad_metadata_documents_are_rejected(), test_disallowed_redirects_are_dropped_from_documents(), test_lifespan_publishes_client_count_and_closes_resources(), test_loopback_redirects_match_any_port() (+6 more)

### Community 33 - "test_balances.py"
Cohesion: 0.10
Nodes (14): call_tool(), rpc(), test_balance_tools_are_link_scoped_and_replace_totals(), test_balance_validation_reason_reaches_the_model(), test_card_validation_reason_reaches_the_model(), test_database_failure_is_sanitized(), test_update_card_validation_reason_reaches_the_model(), client() (+6 more)

### Community 34 - "add_portfolio_card"
Cohesion: 0.19
Nodes (13): Portfolio tools, 09 Assistant guidance, LLM evals (`eval_tools.py`, `scripts/evaluate_llm_tools.py`), Server instructions, add_portfolio_card(), delete_card_tool(), delete_portfolio_card(), _float() (+5 more)

### Community 35 - "_db.sh"
Cohesion: 0.31
Nodes (5): fail(), pick(), require_db(), _db.sh script, sql()

### Community 39 - "Resources"
Cohesion: 0.29
Nodes (7): Type, Type, Resources, AppClient, PreSignUpFunction, UserPool, Type

### Community 40 - "04 Tools"
Cohesion: 0.15
Nodes (12): 04 Tools, Error handling, Open questions, Planning tools, Public research tools, Reports and digest, paged_document(), get_document() (+4 more)

### Community 41 - "Properties"
Cohesion: 0.29
Nodes (7): Version, Properties, Type, PolicyDocument, PolicyName, Roles, PreSignUpPoolAccess

### Community 42 - "Properties"
Cohesion: 0.29
Nodes (7): Properties, Type, Action, FunctionName, Principal, SourceArn, PreSignUpInvoke

### Community 43 - "send_digests"
Cohesion: 0.21
Nodes (8): _build_message(), _database_backend(), _issue_unsubscribe_token(), _record_sent(), _revoke_unsubscribe_token(), send_digests(), SmtpSettings, _write_conn()

### Community 44 - "MemoryStore"
Cohesion: 0.20
Nodes (6): MemoryStore, test_access_tokens_are_cached_briefly_and_evicted_on_revoke(), get(), test_metadata_cache_is_bounded(), test_registered_clients_expire_when_idle_and_slide_on_use(), test_registration_publishes_current_client_count()

### Community 49 - "Statement"
Cohesion: 0.40
Nodes (6): Statement, Statement, Action, Effect, Principal, Resource

### Community 50 - "eval_tools.py"
Cohesion: 0.38
Nodes (6): EvalCase, EvalResult, ModelTurn, run_cases(), score_run(), summary()

### Community 51 - "user-access.sh"
Cohesion: 0.67
Nodes (5): cognito(), have_aws(), user-access.sh script, usage(), valid_email()

### Community 52 - "render_digest_html"
Cohesion: 0.24
Nodes (9): DigestData, _h(), _preheader(), _promo_offer_text(), render_digest(), render_digest_html(), rows(), _rules_backend() (+1 more)

### Community 53 - "sign_in"
Cohesion: 0.29
Nodes (11): call_portfolio(), exchange(), id_token(), sign_in(), test_callback_rejects_bad_id_tokens(), test_codes_are_single_use_and_refresh_rotates(), test_disabled_users_cannot_sign_in(), test_metadata_and_unauthenticated_requests() (+3 more)

### Community 54 - "Any"
Cohesion: 0.29
Nodes (9): _chatter(), _item(), _outcome_tag(), _prune_sent_urls(), _purge_expired_unsubscribe_tokens(), numbered(), _score(), _snippet() (+1 more)

### Community 55 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): After merge, Summary, Testing

### Community 56 - "specs/README.md"
Cohesion: 0.05
Nodes (30): 01 System overview, Actors, Configuration, Purpose, Scope, System requirements, Trust boundaries, 02 HTTP surface (+22 more)

### Community 62 - "._client_from_document"
Cohesion: 0.22
Nodes (4): _cache_seconds(), is_allowed_redirect(), _metadata_url_ok(), _PublishedClient

### Community 65 - "evaluate_llm_tools.py"
Cohesion: 0.28
Nodes (3): main(), _tool_map(), main()

### Community 66 - "03 OAuth sign-in"
Cohesion: 0.18
Nodes (9): 03 OAuth sign-in, Authorization and login, Client ID Metadata Documents, Client registration, Constants, Metadata, Open questions, Storage and diagnostics (+1 more)

### Community 67 - "handle_unsubscribe"
Cohesion: 0.22
Nodes (4): handle_unsubscribe(), _page(), unsubscribe_route(), _valid_token()

### Community 69 - "fixture"
Cohesion: 0.29
Nodes (4): cognito_tokens(), portfolio_owners(), published(), store()

### Community 72 - "Properties"
Cohesion: 0.33
Nodes (6): Version, Properties, Type, AssumeRolePolicyDocument, ManagedPolicyArns, PreSignUpRole

## Knowledge Gaps
- **1 isolated node(s):** `public-mcp`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 543 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **20 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_app()` connect `create_app` to `CognitoOAuthProvider`, `PostgresAuthStore`, `public_mcp/server.py`, `auth.py`, `_build_server`, `_database_backend`, `FakeDbConn`, `specs/README.md`, `handle_unsubscribe`?**
  _High betweenness centrality (0.045) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `create_app()` (e.g. with `Layout` and `health_check()`) actually correct?**
  _`create_app()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **What connects `public-mcp` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Parameters` be split into smaller, more focused modules?**
  _Cohesion score 0.041666666666666664 - nodes in this community are weakly interconnected._
- **Why does `CognitoOAuthProvider` connect `CognitoOAuthProvider` to `create_app`, `auth.py`, `_build_server`, `._client_from_document`, `.handle_callback`, `03 OAuth sign-in`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `_build_server()` (e.g. with `Invariants` and `Recipes`) actually correct?**
  _`_build_server()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `create_app` be split into smaller, more focused modules?**
  _Cohesion score 0.07127882599580712 - nodes in this community are weakly interconnected._