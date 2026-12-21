import subprocess


def _git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return result.stdout


def staged_diff() -> str:
    return _git("diff", "--staged")


def recent_subjects(n: int = 20) -> list[str]:
    try:
        return _git("log", f"-n{n}", "--pretty=format:%s").splitlines()
    except subprocess.CalledProcessError:  # brand-new repo, no commits yet
        return []


def staged_paths() -> list[str]:
    return _git("diff", "--staged", "--name-only").splitlines()
