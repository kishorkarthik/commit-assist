import json
import time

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

def _noop(event: str, **data) -> None:
    pass

def propose(client, model: str, max_turns: int = MAX_TURNS,
            max_retries: int = MAX_RETRIES, log=None) -> Proposal:
    log = log or _noop
    log("start", model=model)
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "Propose a commit message for the currently staged changes."},
    ]
    retries = 0
    for turn in range(1, max_turns + 1):
        started = time.perf_counter()
        resp = client.chat.completions.create(model=model, messages=messages, tools=TOOL_DEFS)
        seconds = round(time.perf_counter() - started, 2)
        msg = resp.choices[0].message
        calls = [{"name": c.function.name, "arguments": c.function.arguments}
                 for c in (msg.tool_calls or [])]
        log("assistant", turn=turn, seconds=seconds, content=msg.content, tool_calls=calls)

        entry = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            entry["tool_calls"] = [
                {"id": c.id, "type": "function",
                 "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in msg.tool_calls
            ]
        messages.append(entry)

        if msg.tool_calls:
            for call in msg.tool_calls:
                result = _execute(call)
                log("tool_result", name=call.function.name, chars=len(result), preview=result[:300])
                messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
            continue

        try:
            proposal = parse_proposal(msg.content or "")
        except ProposalError as err:
            retries += 1
            log("rejected", error=str(err), retries=retries)
            if retries > max_retries:
                log("gave_up", reason="retry_limit")
                raise HarnessError(f"No valid proposal after {max_retries} retries. Last error: {err}")
            messages.append({"role": "user",
                             "content": f"Your reply was rejected: {err}\nReply again with ONLY the corrected JSON object."})
            continue
        log("proposal", header=proposal.header(), retries=retries)
        return proposal

    log("gave_up", reason="turn_limit")
    raise HarnessError(f"No proposal within {max_turns} turns.")