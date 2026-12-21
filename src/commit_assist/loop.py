import json

from .proposal import Proposal, ProposalError, parse_proposal
from .tools import TOOL_DEFS, run_tool

MAX_TURNS = 6
MAX_RETRIES = 2

SYSTEM = """You write git commit messages in Conventional Commits format.
Call get_staged_diff to inspect the change and get_recent_log to match this repo's style.
When ready, reply with ONLY a JSON object: no prose, no code fences.
{"type": one of feat|fix|chore|refactor|build|test|docs|ci|style|perf,
 "scope": string or null, "subject": string, "body": string or null, "breaking": boolean,
 "split": {"recommended": boolean, "reason": string or null,
           "groups": [{"label": string, "paths": [string]}]}}
Subject: imperative mood, lowercase, no trailing period. The full header
"type(scope): subject" must be at most 72 characters.
Set split.recommended only if the diff clearly mixes unrelated concerns."""


class HarnessError(RuntimeError):
    pass


def _execute(call) -> str:
    try:
        args = json.loads(call.function.arguments or "{}")
    except json.JSONDecodeError:
        return "Error: tool arguments were not valid JSON."
    return run_tool(call.function.name, args)


def propose(
    client, model: str, max_turns: int = MAX_TURNS, max_retries: int = MAX_RETRIES
) -> Proposal:
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": "Propose a commit message for the currently staged changes.",
        },
    ]
    retries = 0
    for _ in range(max_turns):
        resp = client.chat.completions.create(
            model=model, messages=messages, tools=TOOL_DEFS
        )
        msg = resp.choices[0].message
        entry = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            entry["tool_calls"] = [
                {
                    "id": c.id,
                    "type": "function",
                    "function": {
                        "name": c.function.name,
                        "arguments": c.function.arguments,
                    },
                }
                for c in msg.tool_calls
            ]
        messages.append(entry)

        if msg.tool_calls:
            for call in msg.tool_calls:
                messages.append(
                    {"role": "tool", "tool_call_id": call.id, "content": _execute(call)}
                )
            continue

        try:
            return parse_proposal(msg.content or "")
        except ProposalError as err:
            retries += 1
            if retries > max_retries:
                raise HarnessError(
                    f"No valid proposal after {max_retries} retries. Last error: {err}"
                )
            messages.append(
                {
                    "role": "user",
                    "content": f"Your reply was rejected: {err}\nReply again with ONLY the corrected JSON object.",
                }
            )
    raise HarnessError(f"No proposal within {max_turns} turns.")
