import argparse

from openai import OpenAI

from . import git
from .config import load_config
from .guard import scan_added_lines, scan_paths
from .loop import HarnessError, propose
from .transcript import Transcript


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="commit-assist",
                                     description="Propose a Conventional Commits message for staged changes.")
    parser.add_argument("--debug", action="store_true",
                        help="write a transcript of the model conversation")
    args = parser.parse_args(argv)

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
    
    transcript = Transcript() if args.debug else None

    try:
        proposal = propose(client, cfg.model, log=transcript)
    except HarnessError as err:
        print(f"Could not get a valid proposal: {err}")
        return 3
    
    finally:
        if transcript:
            print(f"Transcript written to {transcript.path}")
    print(proposal.render())
    return 0