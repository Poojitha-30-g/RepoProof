"""Small helpers for accepting GitHub usernames and repository URLs."""
import re
from urllib.parse import urlparse

GITHUB_NAME = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")

def parse_repository_input(value):
    """Return (owner, repo) for a repo URL, or (username, None) for a profile."""
    value = (value or "").strip()
    if not value:
        raise ValueError("Enter a GitHub username or repository URL.")
    if "://" in value or value.startswith("www."):
        parsed = urlparse(value if "://" in value else "https://" + value)
        if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
            raise ValueError("Please enter a URL from github.com.")
        parts = [part for part in parsed.path.strip("/").split("/") if part]
        if len(parts) < 2:
            if len(parts) == 1 and GITHUB_NAME.fullmatch(parts[0]):
                return parts[0], None
            raise ValueError("Use a GitHub profile URL or a repository URL.")
        owner, repo = parts[0], parts[1]
        if repo.endswith(".git"):
            repo = repo[:-4]
        if not GITHUB_NAME.fullmatch(owner) or not repo or repo in {"settings", "orgs", "features"}:
            raise ValueError("That GitHub URL does not look like a profile or repository.")
        return owner, repo
    if "/" in value:
        parts=value.strip("/").split("/")
        if len(parts)==2 and all(parts): return parse_repository_input("https://github.com/"+value)
        raise ValueError("Enter one username or an owner/repository pair.")
    if not GITHUB_NAME.fullmatch(value):
        raise ValueError("That username does not look valid. Use letters, numbers or hyphens.")
    return value, None
