import subprocess
from commit_assist.git import staged_diff


def test_staged_diff_contains_added_line(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q"], check=True)
    (tmp_path / "a.txt").write_text("hello\n")
    subprocess.run(["git", "add", "a.txt"], check=True)
    assert "+hello" in staged_diff()
