## Summary

<!-- 2-5 one-line bullets of what changed and why; no prose paragraphs. -->

- 

## Testing

<!-- Checks run and their results. -->

- 

## After merge

<!-- site/ deploys automatically via GitHub Pages; the server does not. Tick one. -->

- [ ] On the server: `git pull`, `uv sync --extra backend` if dependencies changed, `uv run --no-sync public-mcp-migrate` if migrations changed, then restart `public-mcp`.
- [ ] No server update needed.
