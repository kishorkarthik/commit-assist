from openai import OpenAI

from . import git
from .config import load_config
from .guard import scan_added_lines, scan_paths
from .loop import HarnessError, propose


def main() -> int:
    paths = git.staged_paths()
    if not paths:
        print("Nothing staged.")
        return 1
    blocked = scan_paths(paths)
    leaks = scan_added_lines(git.staged_diff())
    if blocked or leaks:
        print("Blocked: staged changes look like they contain secrets. Nothing was sent to the model.")
        for p in blocked:
            print(f"  file: {p}")
        if leaks:
            print(f"  {len(leaks)} added line(s) match a token pattern")  # never print the line itself
        return 2

    cfg = load_config()
    client = OpenAI(base_url=cfg.base_url, api_key=cfg.api_key)
    try:
        proposal = propose(client, cfg.model)
    except HarnessError as err:
        print(f"Could not get a valid proposal: {err}")
        return 3
    print(proposal.render())
    return 0