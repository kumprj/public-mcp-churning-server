# Status: feat/oauth-login (2026-11-29)

## Done and live on the desktop
- OAuth sign-in through Cognito (Google and email), pool and Google IdP from `infra/cognito.yaml`.
- Pre-signup Lambda links Google to an existing verified email account.
- Claude's published identity (CIMD) tested end to end in Claude.
- Hardening: per-IP rate limits, per-account tool quotas, storage caps, sign-up kill switch
  (`scripts/user-access.sh signups close`), per-user disable, least-privilege `public_mcp` DB role.
- Existing secret-link portfolio linked to the owner's Google sign-in.
- Public sign-up page: https://kumprj.github.io/public-mcp-churning-server/ (Claude-only wording).

## In this commit, not yet deployed
- Redirect allowlist adds Perplexity (`www.` and `enterprise.perplexity.ai/rest/connections/oauth_callback`)
  and Gemini's per-user callbacks (`https://oauth-redirect.googleusercontent.com/r/user_bound_custom-mcp-*`;
  a trailing `*` matches only letters, digits, `_` and `-`). Tests added (118 passing).
- `site/index.html` reworded for any AI agent, with a per-app table (Claude, ChatGPT, Gemini, Perplexity,
  coding/desktop tools) and three steps instead of four.

## Next steps
1. On the desktop: `git pull`, restart the server (picks up the new redirect allowlist).
2. Then publish the page:
   `git subtree split --prefix site -b tmp && git push -f origin tmp:gh-pages && git branch -D tmp`
3. Test sign-in from ChatGPT, Gemini, and Perplexity; only Claude has been verified. Gemini has had
   reports of failing on `$defs`/`$ref` in tool schemas; check if tools don't load.
4. Phone IP check on cellular: open `https://robbie-desktop.tailc8bd7b.ts.net/register`.
   "Method Not Allowed" = good; "rate_limited" = all visitors share one bucket (needs a fix).
5. Open the PR for `feat/oauth-login` (don't merge until CI passes).
6. Cleanup: delete `~/Downloads/client_secret_…json` on the Mac and `.env.bak-*` on the desktop.
7. Muse isn't covered by sign-in (it expects a secret on a credentials page); secret links still work.
