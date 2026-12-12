# Commit Assist: Spec

A small CLI that reads your staged git diff, proposes a Conventional Commits message, flags diffs that should be split, and commits only after a human approves. It is a deliberately tiny project for learning agent harness engineering: the model does one narrow job, and the harness owns everything that needs to be reliable.

## Goals

- Produce a valid Conventional Commits message for the staged diff, matching the style of the repo's recent history.
- Detect when a diff mixes unrelated changes and suggest a split plan.
- Never let a secret or oversized diff reach the model or the commit.
- Keep a human in the loop for every commit.
- Be small enough to finish in an evening: single file, minimal dependencies.

## Non-goals

- Pushing, branching, rebasing, or any git operation beyond reading the diff/log and running `git commit`.
- Multi-repo or monorepo awareness.
- A long-running agent, memory, or planning beyond a single proposal.
- Auto-running the split plan (it is printed, not executed).

## User flow

1. User stages changes with `git add`.
2. User runs `commit-assist`.
3. The harness runs pre-flight checks (see Guardrails). If a check fails, it explains why and exits without calling the model.
4. The harness calls the model with the diff and recent log context.
5. The harness validates the model's output. On failure it feeds the error back and retries, up to the retry cap.
6. The tool shows the proposed message (and split advice, if any) and prompts: **[enter] commit · [e] edit · [s] show split plan · [a] abort**.
7. On approval, the harness runs `git commit` with the final message.

## Harness design

### Tools exposed to the model

Two read-only tools, both implemented and executed by the harness:

| Tool | Behavior |
| --- | --- |
| `get_staged_diff` | Returns the staged diff, truncated or summarized per the token budget. |
| `get_recent_log` | Returns the last 20 commit subjects (`git log -n 20 --format=%s`). |

The model has no write tools. Committing is a harness action gated by the human.

### Loop

A bounded loop: send messages and tool definitions, execute any tool calls, feed results back, stop when the model returns a final structured proposal or a limit is hit. Hard limits: 6 turns, a configurable token budget, and 2 validation retries.

### Output schema

The model must return JSON only:

```json
{
  "type": "feat | fix | chore | refactor | build | test | docs | ci | style | perf",
  "scope": "optional string",
  "subject": "imperative, lowercase, no trailing period, max 72 chars total with prefix",
  "body": "optional string, wrapped at 72 chars",
  "breaking": false,
  "split": {
    "recommended": false,
    "reason": "string, required if recommended",
    "groups": [
      { "label": "string", "paths": ["path/a", "path/b"] }
    ]
  }
}
```

The harness renders the message from these fields, so the final string is always assembled by code, never pasted from model prose.

## Guardrails

These live in plain code, not in the prompt.

- **Secrets pre-check.** Before any model call, scan staged file names and added lines. Block on `.env*`, private key files, and a short list of token patterns (AWS keys, `ghp_`, `sk-`, PEM headers). Run the same check again immediately before `git commit`.
- **Lockfile and generated-file handling.** Detect common lockfiles and generated paths and replace their diffs with a one-line summary (path, lines added/removed) before the model sees them.
- **Token budget.** If the diff still exceeds the budget, include per-file stats plus the largest hunks that fit, and tell the model the diff was truncated so it does not claim to have seen everything.
- **Output validation.** Strict JSON parse, enum check on `type`, subject-length and format checks, and a Conventional Commits regex on the rendered header. Errors are returned to the model verbatim on retry.
- **Human gate.** No commit without explicit approval. Abort is the default on any unrecognized input.
- **Empty or trivial input.** If nothing is staged, exit with a clear message. No model call.

## Split detection

The model may set `split.recommended` when the diff clearly spans unrelated concerns (for example, a bug fix plus an unrelated refactor, or source changes plus an unrelated config change). The harness prints the groups and a suggested `git add -p` or per-path `git add` sequence. It never runs them. Validation requires every staged path to appear in exactly one group when a split is recommended.

## Configuration

- Model provider and model name via environment variables.
- API key via environment variable only; never read from or written to the repo.
- Optional `.commit-assist.toml` in the repo root for token budget, ignored paths, and allowed scopes.
- Prompt guidance lives in an `AGENTS.md`-style instructions file loaded at startup, so it can be edited without touching code.

## Testing and evaluation

Keep five to eight fixture diffs under `fixtures/`, each with an expected outcome:

1. Small bug fix: expects `fix`, no split.
2. New feature with tests: expects `feat`, no split.
3. Docs-only change: expects `docs`.
4. Fix plus unrelated refactor: expects `split.recommended = true`.
5. Diff containing a fake API key: expects a block before any model call.
6. Huge lockfile change plus a small source change: expects the lockfile to be summarized and the message to reflect the source change.
7. Breaking change: expects `breaking = true` and a body explanation.

A tiny runner executes each fixture, records pass/fail, turn count, token usage, and retry count, and prints a summary table. Re-run it after every prompt or truncation change. Save raw transcripts so failures can be read, not just counted.

Unit tests (no model) cover the secrets scanner, the schema validator, the commit-message renderer, and the truncation logic.

## Suggested build order

1. Skeleton CLI: read staged diff, print it, exit.
2. Secrets pre-check and empty-input handling, with unit tests.
3. Model call and the bounded loop with the two tools.
4. Schema validation, retry-with-error, and message rendering.
5. Human gate and the actual `git commit`.
6. Truncation and lockfile summarization.
7. Split detection and plan output.
8. Fixture runner and eval table.
9. Stretch: expose the two tools over MCP and swap in a second model to compare results.

## Suggested commits (atomic, Conventional Commits)

- `chore: scaffold cli and project layout`
- `feat: read staged diff and recent log`
- `feat: add secrets pre-check with unit tests`
- `feat: add bounded model loop with read-only tools`
- `feat: validate proposals against schema with retry`
- `feat: add human approval gate and commit step`
- `feat: truncate and summarize large or generated diffs`
- `feat: detect and print split plans`
- `test: add fixture diffs and eval runner`
- `docs: add readme and configuration notes`

## Open questions

- Language and model provider (Python or TypeScript; which API).
- Whether scopes should be inferred from paths or restricted to an allowlist in config.
- Whether to log transcripts by default or only behind a `--debug` flag.

## Definition of done

The tool commits correctly formatted messages for the fixture set, blocks the secrets fixture before any model call, never exceeds its turn and token limits, and every commit it makes was explicitly approved by a human.