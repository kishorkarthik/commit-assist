import json
from types import SimpleNamespace as NS

import pytest

from commit_assist import loop

GOOD = json.dumps(
    {
        "type": "fix",
        "scope": None,
        "subject": "handle empty diff",
        "body": None,
        "breaking": False,
        "split": {"recommended": False, "reason": None, "groups": []},
    }
)


def reply(content=None, tool_calls=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=tool_calls))])


def tool_call(name, args="{}"):
    return NS(id="c1", function=NS(name=name, arguments=args))


class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kwargs):
        self.calls += 1
        return self.replies.pop(0)


@pytest.fixture(autouse=True)
def stub_tools(monkeypatch):
    monkeypatch.setattr(loop, "run_tool", lambda name, args: "stub output")


def test_tool_call_then_proposal():
    client = FakeClient([reply(tool_calls=[tool_call("get_staged_diff")]), reply(GOOD)])
    assert loop.propose(client, "m").header() == "fix: handle empty diff"
    assert client.calls == 2


def test_invalid_reply_is_retried():
    client = FakeClient([reply("not json"), reply(GOOD)])
    assert loop.propose(client, "m").type == "fix"


def test_gives_up_after_max_retries():
    client = FakeClient([reply("nope")] * 3)
    with pytest.raises(loop.HarnessError):
        loop.propose(client, "m", max_retries=2)


def test_turn_limit_stops_runaway_tool_calls():
    client = FakeClient([reply(tool_calls=[tool_call("get_recent_log")])] * 3)
    with pytest.raises(loop.HarnessError):
        loop.propose(client, "m", max_turns=3)

def test_log_records_events_in_order():
    events = []
    client = FakeClient([
        reply(tool_calls=[tool_call("get_staged_diff")]),
        reply("nope"),
        reply(GOOD),
    ])
    loop.propose(client, "m", log=lambda event, **data: events.append(event))
    assert events == ["start", "assistant", "tool_result",
                      "assistant", "rejected", "assistant", "proposal"]
