from commit_assist.guard import scan_added_lines, scan_paths


def test_block_env_files():
    assert scan_paths([".env", "src/app.py"]) == [".env"]


def test_blocks_token_in_added_lines():
    diff = "+++ b/x.py\n+KEY = 'ghp_" + "a" * 36 + "'\n"
    assert scan_added_lines(diff)


def test_ignores_removed_lines():
    assert not scan_added_lines("KEY = 'ghp_" + "a" * 36 + "'\n")
