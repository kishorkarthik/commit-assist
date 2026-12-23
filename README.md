# commit-assist

A small CLI that reads your staged git diff and asks a model to propose a [Conventional Commits](https://www.conventionalcommits.org/) message. It is also a learning project for agent harness engineering: the model proposes, and plain tested code guarantees the parts that matter (secrets blocking, output validation, limits).

## Status

Early. The CLI currently **prints a proposed message and exits**. It does not yet ask for approval or run `git commit`. Planned work is in [`docs/spec.md`](docs/spec.md).

## How it works

1. Reads the staged paths and diff.
2. Blocks the run, before any model call, if a staged file name or added line looks like a secret.
3. Runs a bounded loop (max 6 turns) where the model can call two read-only tools, `get_staged_diff` and `get_recent_log`.
4. Validates the model's JSON reply against a strict schema. If it is rejected, the error is sent back to the model for up to 2 retries.
5. Prints the rendered commit message.

## Setup

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
```

## Configuration

All configuration is through environment variables. Nothing is read from files in the repo.

| Variable | Purpose |
| --- | --- |
| `COMMIT_ASSIST_PROVIDER` | `gemini` (default) or `local` |
| `COMMIT_ASSIST_MODEL` | Model name, required |
| `COMMIT_ASSIST_BASE_URL` | Optional override of the provider's base URL |
| `GEMINI_API_KEY` | Required when the provider is `gemini` |

The tool talks to providers through the OpenAI-compatible chat and tool-calling format, so any endpoint that speaks it should work.

**Google AI Studio**

```bash
export COMMIT_ASSIST_PROVIDER=gemini
export GEMINI_API_KEY=...   # set in your shell profile, never in the repo
export COMMIT_ASSIST_MODEL=<model name from the AI Studio model list>
```

**Local model through Ollama**

```bash
export COMMIT_ASSIST_PROVIDER=local
export COMMIT_ASSIST_MODEL=<name from `ollama list`>
```

The model must support tool calling. Check with `ollama show <model>`.

If Ollama runs on the Windows side of WSL, `localhost` will not reach it. Point the tool at the Windows host instead:

```bash
export COMMIT_ASSIST_BASE_URL=http://<windows-host-ip>:11434/v1
```

The first request after a model has been idle can take tens of seconds while it loads. Later requests are much faster.

## Debugging
`commit-assist --debug` writes a JSON Lines transcript to `~/.local/state/commit-assist/transcripts/`, one event per line (start, assistant, tool_result, rejected, proposal, gave_up), and transcripts contain excerpts of your diffs, so treat them as private.

## Usage

Stage some changes, then run it from inside the repo:

```bash
git add <files>
uv run --project ~/projects/commit-assist commit-assist
```

Try it on a throwaway repo first, especially with a free-tier hosted model, since your diff is sent to the provider.

Exit codes:

| Code | Meaning |
| --- | --- |
| 0 | A valid proposal was printed |
| 1 | Nothing is staged |
| 2 | Blocked by the secrets check (nothing was sent to the model) |
| 3 | No valid proposal within the retry or turn limits |
| 4 | The model server could not be reached, timed out, or returned an error |

## Project layout

```
src/commit_assist/
  git.py        read-only git helpers
  guard.py      secrets checks on staged paths and added lines
  proposal.py   parse, validate, and render the model's JSON proposal
  tools.py      tool definitions exposed to the model
  loop.py       bounded model loop with validation retry
  config.py     provider presets and environment configuration
  cli.py        entry point
tests/          pytest suite; runs offline with a scripted fake client
docs/spec.md    product spec and build order
AGENTS.md       instructions for AI coding agents working in this repo
```

## Known limitations

- No approval gate or actual commit yet.
- Large diffs are not truncated or summarized yet, so a very large diff can exceed a model's context.
- The model sometimes picks a poor scope or type, especially smaller local models. An evaluation set is planned to measure this.