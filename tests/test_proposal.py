import json

import pytest
from commit_assist.proposal import ProposalError, parse_proposal


def make(**over):
    base = {
        "type": "fix",
        "scope": None,
        "subject": "handle empty diff",
        "body": None,
        "breaking": False,
        "split": {"recommended": False, "reason": None, "groups": []},
    }
    return json.dumps({**base, **over})


def test_renders_header():
    assert parse_proposal(make(scope="git")).render() == "fix(git): handle empty diff"


def test_accepts_code_fences():
    assert parse_proposal("```json\n" + make() + "\n```").type == "fix"


def test_rejects_unknown_type():
    with pytest.raises(ProposalError, match="type"):
        parse_proposal(make(type="feature"))


def test_rejects_long_header():
    with pytest.raises(ProposalError, match="72"):
        parse_proposal(make(subject="x" * 80))


def test_split_requires_groups():
    with pytest.raises(ProposalError, match="split"):
        parse_proposal(
            make(split={"recommended": True, "reason": "mixed", "groups": []})
        )
