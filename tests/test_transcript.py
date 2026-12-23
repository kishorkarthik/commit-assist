import json

from commit_assist.transcript import Transcript


def test_writes_one_json_object_per_line(tmp_path):
    t = Transcript(tmp_path)
    t("start", model="m")
    t("proposal", header="fix: x")
    lines = t.path.read_text().splitlines()
    assert [json.loads(l)["event"] for l in lines] == ["start", "proposal"]

def test_creates_missing_directory(tmp_path):
    t = Transcript(tmp_path / "nested" / "dir")
    t("start")
    assert t.path.exists()