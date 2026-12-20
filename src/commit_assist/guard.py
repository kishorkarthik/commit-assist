import re
from pathlib import PurePath

BLOCKED_NAMES = re.compile(r"(^|/)(\.env(\..*)?|id_rsa|id_ed25519|.*\.pem)$")
TOKEN_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def scan_paths(paths: list[str]) -> list[str]:
    return [p for p in paths if BLOCKED_NAMES.search(PurePath(p).as_posix())]


def scan_added_lines(diff: str) -> list[str]:
    added = [
        l[1:]
        for l in diff.splitlines()
        if l.startswith("+") and not l.startswith("+++")
    ]
    return [l for l in added if any(p.search(l) for p in TOKEN_PATTERNS)]
