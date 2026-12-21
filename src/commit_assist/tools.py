from . import git

TOOL_DEFS = [
    {
        "type": "function",
        "function": {
            "name": "get_staged_diff",
            "description": "Return the staged git diff for the repository.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_log",
            "description": "Return the subjects of the most recent commits, newest first, to match the repo's style.",
            "parameters": {
                "type": "object",
                "properties": {
                    "n": {
                        "type": "integer",
                        "description": "How many commits, 1 to 50. Default 20.",
                    }
                },
            },
        },
    },
]


def run_tool(name: str, args: dict) -> str:
    if name == "get_staged_diff":
        return git.staged_diff()
    if name == "get_recent_log":
        n = min(max(int(args.get("n", 20)), 1), 50)  # clamp in code, not in the schema
        return "\n".join(git.recent_subjects(n)) or "(no commits yet)"
    return f"Error: unknown tool {name!r}."
