# AGENTS.md

Instructions for AI coding agents working in this repository. Human contributors will find the product spec in `docs/spec.md`; read it before making design decisions.

## Project

`commit-assist` is a small CLI that reads the staged git diff, asks a model for a Conventional Commits message, validates the reply, and commits only after a human approves. It is also a learning project for agent harness engineering, so clarity and small, understandable pieces matter more than features.

The guiding principle: **the model proposes, the harness guarantees.** Anything that must be reliable (secrets blocking, schema validation, limits, approval) lives in plain, tested code, never only in a prompt.

## Layout

```
src/commit_assist/
  git.py        read-only git helpers (staged diff, staged paths, recent subjects)
  guard.py      deterministic secrets checks (paths and added lines)
  proposal.py   parse, validate, and render the model's JSON proposal
  tools.py      tool definitions and dispatch exposed to the model
  loop.py       bounded model loop with validation retry
  config.py     provider presets and environment-based configuration
  cli.py        entry point and human approval gate
tests/          pytest; no test may require network access or a real model
docs/spec.md    product spec and build order
```

## Commands

```bash
uv sync                # install dependencies
uv run pytest          # run the test suite
uv run commit-assist   # run the CLI against the currently staged changes
```

Run the CLI against a throwaway repo (for example under `/tmp`), never against a repo with private code while using a free-tier provider.

## Architecture rules

- The model gets read-only tools only (`get_staged_diff`, `get_recent_log`). It never writes, stages, or commits. Committing is a harness action behind a human approval.
- Run the secrets guard before any model call and again immediately before `git commit`. Never print or log matched secret values; report counts and file names only.
- Every loop is bounded: a maximum number of turns, a maximum number of validation retries, and a token budget on diff content. Raise a clear error when a limit is hit.
- Validate every model reply in code. Validation errors are written to be read by the model so a retry can fix them.
- Keep tool schemas plain JSON Schema. Enforce constraints (ranges, lengths) in code, because compatibility layers on different providers are picky about schema keywords.
- Tools return error strings to the model for bad input instead of raising. The harness stays alive when the model improvises.
- Talk to providers through the OpenAI-compatible chat and tool-calling format only, with the base URL and model name taken from configuration. Do not add provider-specific SDKs or branches.
- Prefer established open standards over custom formats. Use MCP for tool integration if tools are ever exposed outside this process. Keep platform-specific configuration in adapters.
- Before adding a dependency or an abstraction, check whether the standard library or an existing standard already covers the need. This project stays small on purpose.

## Configuration and secrets

- Provider and model come from environment variables (`COMMIT_ASSIST_PROVIDER`, `COMMIT_ASSIST_MODEL`) and keys from `GEMINI_API_KEY` or the provider's equivalent. Never read keys from files in the repo.
- Never commit secrets, `.env` files, API keys, access tokens, private keys, or local scratch artifacts. Transcript logs belong in the git-ignored `transcripts/` directory.
- When adding a new ignorable artifact, update `.gitignore` in the same change.

## Testing

- Write the test first when the behavior is deterministic (guard, validation, rendering, truncation).
- Test the model loop with a scripted fake client. Tests must be fast, offline, and independent of any real model or API key.
- Evaluation fixtures live under `fixtures/`. Re-run the eval runner after any change to prompts, tool descriptions, or truncation logic, and note the effect in the commit message or PR description.
- Run `uv run pytest` before every commit. Do not commit with failing tests.

## Git workflow

- Commits follow Conventional Commits: `feat`, `fix`, `chore`, `refactor`, `build`, `test`, `docs`, `ci`, `style`, `perf`.
- Prefer atomic commits: one logical change each, with its tests. Keep unrelated changes separate, and do not bundle a whole feature into one commit when it divides into understandable units.
- Inspect the staged diff (`git diff --staged`) before committing.
- Destructive git operations (`reset --hard`, `clean`, `restore` that discards changes, force pushes) require explicit authorization from the user.
- Enter the project directory with `cd` rather than using `git -C`. After an unexpected command failure, check the working directory with `pwd` before retrying.
- Work happens under `~/projects`.

## Style

- Python 3.11 or newer, type hints on public functions, standard library first.
- Small modules with one responsibility. Prefer plain functions and dataclasses over class hierarchies.
- Comments explain why, not what. Error messages say what happened and what to do next.

## Definition of done

A change is done when its tests pass, the secrets guard still blocks the fake-key fixture before any model call, no limit (turns, retries, tokens) has been loosened without a stated reason, and any commit the tool makes was explicitly approved by a human.