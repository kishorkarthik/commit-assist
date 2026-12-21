import json
import re
from dataclasses import dataclass, field

TYPES = {
    "feat",
    "fix",
    "chore",
    "refactor",
    "build",
    "test",
    "docs",
    "ci",
    "style",
    "perf",
}


class ProposalError(ValueError):
    """Raised with a message written to be read by the model."""


@dataclass
class Proposal:
    type: str
    subject: str
    scope: str | None = None
    body: str | None = None
    breaking: bool = False
    split_recommended: bool = False
    split_reason: str | None = None
    split_groups: list[dict] = field(default_factory=list)

    def header(self) -> str:
        scope = f"({self.scope})" if self.scope else ""
        bang = "!" if self.breaking else ""
        return f"{self.type}{scope}{bang}: {self.subject}"

    def render(self) -> str:
        return self.header() + (f"\n\n{self.body.strip()}" if self.body else "")


def parse_proposal(text: str) -> Proposal:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as err:
        raise ProposalError(f"Reply was not valid JSON ({err}).")
    if not isinstance(data, dict):
        raise ProposalError("Top-level JSON must be an object.")
    if data.get("type") not in TYPES:
        raise ProposalError(
            f"'type' must be one of {sorted(TYPES)}, got {data.get('type')!r}."
        )
    subject = data.get("subject")
    if not isinstance(subject, str) or not subject.strip():
        raise ProposalError("'subject' must be a non-empty string.")
    if subject.endswith("."):
        raise ProposalError("'subject' must not end with a period.")
    scope = data.get("scope") or None
    if scope is not None and not re.fullmatch(r"[a-z0-9._/-]+", scope):
        raise ProposalError("'scope' must be lowercase letters, digits, or . _ / -")

    split = data.get("split") or {}
    recommended = bool(split.get("recommended", False))
    groups = split.get("groups") or []
    if recommended and (not split.get("reason") or not groups):
        raise ProposalError(
            "When split.recommended is true, 'split' needs a reason and at least one group."
        )

    p = Proposal(
        type=data["type"],
        subject=subject.strip(),
        scope=scope,
        body=data.get("body") or None,
        breaking=bool(data.get("breaking", False)),
        split_recommended=recommended,
        split_reason=split.get("reason"),
        split_groups=groups,
    )
    if len(p.header()) > 72:
        raise ProposalError(
            f"Header is {len(p.header())} characters; the limit is 72: {p.header()!r}"
        )
    return p
